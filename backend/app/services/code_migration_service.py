"""Code Migration Service — orchestrates the 5-step code-to-code migration pipeline.

Pipeline steps:
  1. Understand source code  → source_analysis
  2. Migrate code            → migrated_files
  3. Validate migration      → validation_report  (retry step 2 once on critical fail)
  4. Generate & run tests    → test_report
  5. Package migration       → package_manifest + ZIP upload → final_output_url

Follows the same background-task pattern as ``MigrationService``.
"""

import io
import json
import logging
import time
import zipfile

from sqlalchemy import select

from app.agents.orchestrator import AgentOrchestrator
from app.core.storage import blob_storage
from app.db.session import background_session_factory
from app.models.code_migration import CodeMigrationReport, CodeMigrationStatus
from app.models.project import Project, ProjectStatus
from app.models.file_analysis import FileAnalysis
from app.services.sandbox_service import SandboxExecutor

logger = logging.getLogger("codeintelis.services")


class CodeMigrationService:
    """Generates language-to-language code migrations via a 5-step AI pipeline."""

    @staticmethod
    async def run_code_migration(
        project_id: str,
        source_language: str,
        target_language: str,
    ) -> None:
        """Run the full code migration pipeline as a background task.

        Args:
            project_id: The project whose source files will be migrated.
            source_language: Detected/specified source language.
            target_language: Desired target language.
        """
        async with background_session_factory() as db:
            report: CodeMigrationReport | None = None
            project: Project | None = None
            step_timings: dict[str, float] = {}

            try:
                result = await db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = result.scalar_one_or_none()
                if not project:
                    logger.error(f"Project {project_id} not found")
                    return

                logger.info(
                    f"Starting code migration ({source_language} → {target_language}) "
                    f"for project '{project.name}'"
                )

                report = CodeMigrationReport(
                    project_id=project_id,
                    source_language=source_language,
                    target_language=target_language,
                    status=CodeMigrationStatus.PENDING,
                    current_step=0,
                )
                db.add(report)
                await db.flush()

                fa_result = await db.execute(
                    select(FileAnalysis).where(
                        FileAnalysis.project_id == project_id
                    )
                )
                file_analyses = fa_result.scalars().all()

                source_files: list[dict] = []
                for fa in file_analyses:
                    source_files.append({
                        "path": fa.file_path,
                        "language": fa.language or source_language,
                        "content": fa.raw_llm_response or "",
                        "summary": fa.summary or "",
                        "functions": fa.functions or [],
                        "classes": fa.classes or [],
                        "dependencies": fa.dependencies or {},
                    })

                if not source_files:
                    logger.warning(
                        f"No file analyses found for project {project_id}; "
                        "aborting code migration"
                    )
                    report.status = CodeMigrationStatus.FAILED
                    report.error_details = "No analysed source files found for this project."
                    await db.commit()
                    return

                orchestrator = AgentOrchestrator()

                step_start = time.perf_counter()
                report.status = CodeMigrationStatus.UNDERSTANDING
                report.current_step = 1
                await db.commit()

                source_analysis = await orchestrator.understand_source_code(
                    files=source_files,
                    source_language=source_language,
                    target_language=target_language,
                )

                if source_analysis.get("error"):
                    raise RuntimeError(
                        f"Step 1 (understanding) failed: {source_analysis['error']}"
                    )

                report.source_analysis = source_analysis
                step_timings["step_1_understanding_ms"] = round(
                    (time.perf_counter() - step_start) * 1000, 1
                )
                report.step_timings = step_timings
                await db.commit()
                logger.info(f"Code migration step 1 complete for {project_id}")

                step_start = time.perf_counter()
                report.status = CodeMigrationStatus.MIGRATING
                report.current_step = 2
                await db.commit()

                migration_result = await orchestrator.migrate_code(
                    source_analysis=source_analysis,
                    files=source_files,
                    source_language=source_language,
                    target_language=target_language,
                )

                if migration_result.get("error"):
                    raise RuntimeError(
                        f"Step 2 (migration) failed: {migration_result['error']}"
                    )

                migrated_files: list = migration_result.get(
                    "files", migration_result.get("migrated_files", [])
                )
                report.migrated_files = migrated_files
                step_timings["step_2_migration_ms"] = round(
                    (time.perf_counter() - step_start) * 1000, 1
                )
                report.step_timings = step_timings
                await db.commit()
                logger.info(f"Code migration step 2 complete for {project_id}")

                step_start = time.perf_counter()
                report.status = CodeMigrationStatus.VALIDATING
                report.current_step = 3
                await db.commit()

                validation = await orchestrator.validate_migration(
                    source_files=source_files,
                    migrated_files=migrated_files,
                    source_analysis=source_analysis,
                )

                critical_issues = [
                    issue
                    for issue in (validation.get("correctness") or validation.get("issues") or [])
                    if isinstance(issue, dict)
                    and issue.get("severity", "").lower() == "critical"
                ]

                if critical_issues:
                    logger.warning(
                        f"Validation found {len(critical_issues)} critical issue(s) — "
                        f"retrying step 2 for {project_id}"
                    )
                    retry_result = await orchestrator.migrate_code(
                        source_analysis=source_analysis,
                        files=source_files,
                        source_language=source_language,
                        target_language=target_language,
                    )
                    if not retry_result.get("error"):
                        migrated_files = retry_result.get(
                            "files", retry_result.get("migrated_files", migrated_files)
                        )
                        report.migrated_files = migrated_files

                        validation = await orchestrator.validate_migration(
                            source_files=source_files,
                            migrated_files=migrated_files,
                            source_analysis=source_analysis,
                        )

                report.validation_report = validation
                step_timings["step_3_validation_ms"] = round(
                    (time.perf_counter() - step_start) * 1000, 1
                )
                report.step_timings = step_timings
                await db.commit()
                logger.info(f"Code migration step 3 complete for {project_id}")

                step_start = time.perf_counter()
                report.status = CodeMigrationStatus.TESTING
                report.current_step = 4
                await db.commit()

                test_result = await orchestrator.generate_migration_tests(
                    migrated_files=migrated_files,
                    validation_report=validation,
                    target_language=target_language,
                )

                sandbox = SandboxExecutor()
                sandbox_results: list[dict] = []

                test_files: list[dict] = test_result.get(
                    "test_files", test_result.get("tests", [])
                )
                for tf in test_files:
                    if not isinstance(tf, dict):
                        continue
                    test_code = tf.get("code", tf.get("content", ""))
                    target_file = tf.get("target_file", "")

                    source_code = ""
                    for mf in migrated_files:
                        mf_path = mf.get("file_path", mf.get("path", "")) if isinstance(mf, dict) else ""
                        if isinstance(mf, dict) and (mf_path == target_file or mf.get("path") == target_file):
                            source_code = mf.get("code", mf.get("content", ""))
                            break

                    if test_code:
                        exec_result = await sandbox.execute_test_file(
                            test_code=test_code,
                            source_code=source_code,
                            language=target_language,
                        )
                        sandbox_results.append({
                            "test_file": tf.get("path", tf.get("name", "unknown")),
                            "target_file": target_file,
                            "exit_code": exec_result.exit_code,
                            "timed_out": exec_result.timed_out,
                            "stdout": exec_result.stdout[:5000],
                            "stderr": exec_result.stderr[:5000],
                            "execution_time_ms": exec_result.execution_time_ms,
                            "passed": exec_result.exit_code == 0,
                        })

                test_report: dict = {
                    "generated_tests": test_result,
                    "sandbox_results": sandbox_results,
                    "total_tests": len(sandbox_results),
                    "passed": sum(1 for r in sandbox_results if r.get("passed")),
                    "failed": sum(1 for r in sandbox_results if not r.get("passed")),
                }

                report.test_report = test_report
                step_timings["step_4_testing_ms"] = round(
                    (time.perf_counter() - step_start) * 1000, 1
                )
                report.step_timings = step_timings
                await db.commit()
                logger.info(f"Code migration step 4 complete for {project_id}")

                step_start = time.perf_counter()
                report.status = CodeMigrationStatus.PACKAGING
                report.current_step = 5
                await db.commit()

                package_result = await orchestrator.package_migration(
                    migrated_files=migrated_files,
                    test_report=test_report,
                    target_language=target_language,
                    project_name=project.name,
                )

                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                    for mf in migrated_files:
                        if isinstance(mf, dict):
                            file_path = mf.get("file_path", mf.get("path", mf.get("name", "unknown")))
                            content = mf.get("code", mf.get("content", ""))
                            zf.writestr(file_path, content)

                    for tf in test_files:
                        if isinstance(tf, dict):
                            file_path = tf.get("file_path", tf.get("path", tf.get("name", "unknown")))
                            content = tf.get("code", tf.get("content", ""))
                            if not file_path.startswith("tests/"):
                                file_path = f"tests/{file_path}"
                            zf.writestr(file_path, content)

                    zf.writestr(
                        "migration_manifest.json",
                        json.dumps(package_result, indent=2, default=str),
                    )

                zip_bytes = zip_buffer.getvalue()

                blob_name = (
                    f"code-migrations/{project_id}/"
                    f"{source_language.lower()}_to_{target_language.lower()}.zip"
                )
                output_url = await blob_storage.upload(
                    blob_name=blob_name,
                    data=zip_bytes,
                    content_type="application/zip",
                )

                report.package_manifest = package_result
                report.final_output_url = output_url
                step_timings["step_5_packaging_ms"] = round(
                    (time.perf_counter() - step_start) * 1000, 1
                )
                report.step_timings = step_timings
                await db.commit()
                logger.info(f"Code migration step 5 complete for {project_id}")

                report.status = CodeMigrationStatus.COMPLETED
                report.current_step = 5
                await db.commit()
                logger.info(
                    f"Code migration ({source_language} → {target_language}) "
                    f"completed for project {project_id}"
                )

            except Exception as e:
                logger.exception(
                    f"Code migration failed for project {project_id}: {e}"
                )
                try:
                    if report is not None:
                        report.status = CodeMigrationStatus.FAILED
                        report.error_details = str(e)[:2000]
                        report.step_timings = step_timings
                    await db.commit()
                except Exception:
                    pass
