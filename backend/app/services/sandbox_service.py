"""Sandboxed code execution for testing migrated code.

Runs user-generated code in isolated subprocesses with timeout and resource
constraints. Used by the code-migration pipeline (Step 4) to execute
auto-generated tests against migrated source files.
"""

import asyncio
import logging
import os
import platform
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from app.config import settings

logger = logging.getLogger("codeintelis.sandbox")


@dataclass
class ExecutionResult:
    """Outcome of a sandboxed code execution."""

    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool
    execution_time_ms: float


_LANGUAGE_RUNNERS: dict[str, tuple[str, str]] = {
    "Python": ("python {file}", ".py"),
    "JavaScript": ("node {file}", ".js"),
    "TypeScript": ("npx ts-node {file}", ".ts"),
    "Go": ("go run {file}", ".go"),
    "Java": ("java {file}", ".java"),
    "Rust": ("rustc {file} -o {out} && {out}", ".rs"),
    "C#": ("dotnet-script {file}", ".csx"),
}


class SandboxExecutor:
    """Execute code in an isolated subprocess with resource limits.

    Supports two modes (controlled by ``settings.SANDBOX_MODE``):
    - ``subprocess`` (default): direct ``asyncio.create_subprocess_shell``
    - ``docker`` / ``external``: placeholder for future container-based execution
    """

    def __init__(
        self,
        timeout_seconds: Optional[int] = None,
        max_memory_mb: Optional[int] = None,
    ) -> None:
        self._timeout = timeout_seconds or settings.SANDBOX_TIMEOUT_SECONDS
        self._max_memory_mb = max_memory_mb or settings.SANDBOX_MAX_MEMORY_MB


    async def execute(
        self,
        code: str,
        language: str,
        *,
        timeout: Optional[int] = None,
        env: Optional[dict[str, str]] = None,
    ) -> ExecutionResult:
        """Execute a single code snippet and return its output.

        Args:
            code: Source code to execute.
            language: Programming language (must be a key in ``_LANGUAGE_RUNNERS``).
            timeout: Per-execution timeout override (seconds).
            env: Extra environment variables passed to the subprocess.

        Returns:
            An ``ExecutionResult`` with captured stdout/stderr.
        """
        runner = _LANGUAGE_RUNNERS.get(language)
        if runner is None:
            return ExecutionResult(
                stdout="",
                stderr=f"Unsupported language: {language}. "
                       f"Supported: {', '.join(_LANGUAGE_RUNNERS)}",
                exit_code=1,
                timed_out=False,
                execution_time_ms=0.0,
            )

        cmd_template, ext = runner
        effective_timeout = timeout or self._timeout
        tmp_dir: Optional[str] = None

        try:
            tmp_dir = tempfile.mkdtemp(prefix="codeintelis_sandbox_")
            source_path = os.path.join(tmp_dir, f"main{ext}")
            out_path = os.path.join(tmp_dir, "main_out")

            with open(source_path, "w", encoding="utf-8") as f:
                f.write(code)

            cmd = cmd_template.format(
                file=source_path,
                out=out_path,
            )

            return await self._run_subprocess(
                cmd,
                cwd=tmp_dir,
                timeout=effective_timeout,
                env=env,
            )

        except Exception as exc:
            logger.exception(f"Sandbox execution error ({language}): {exc}")
            return ExecutionResult(
                stdout="",
                stderr=f"Sandbox execution error: {exc}",
                exit_code=1,
                timed_out=False,
                execution_time_ms=0.0,
            )
        finally:
            self._cleanup(tmp_dir)

    async def execute_test_file(
        self,
        test_code: str,
        source_code: str,
        language: str,
        *,
        timeout: Optional[int] = None,
        env: Optional[dict[str, str]] = None,
    ) -> ExecutionResult:
        """Write both source and test files, then run the test file.

        This is the main entry point used by the code-migration pipeline to
        validate that auto-generated tests pass against the migrated source.

        Args:
            test_code: Test source code.
            source_code: Migrated source code (dependency of the tests).
            language: Target programming language.
            timeout: Per-execution timeout override (seconds).
            env: Extra environment variables.

        Returns:
            An ``ExecutionResult`` from running the test file.
        """
        runner = _LANGUAGE_RUNNERS.get(language)
        if runner is None:
            return ExecutionResult(
                stdout="",
                stderr=f"Unsupported language: {language}. "
                       f"Supported: {', '.join(_LANGUAGE_RUNNERS)}",
                exit_code=1,
                timed_out=False,
                execution_time_ms=0.0,
            )

        cmd_template, ext = runner
        effective_timeout = timeout or self._timeout
        tmp_dir: Optional[str] = None

        try:
            tmp_dir = tempfile.mkdtemp(prefix="codeintelis_sandbox_")
            source_path = os.path.join(tmp_dir, f"source{ext}")
            test_path = os.path.join(tmp_dir, f"test_source{ext}")
            out_path = os.path.join(tmp_dir, "test_out")

            with open(source_path, "w", encoding="utf-8") as f:
                f.write(source_code)

            with open(test_path, "w", encoding="utf-8") as f:
                f.write(test_code)

            cmd = cmd_template.format(
                file=test_path,
                out=out_path,
            )

            return await self._run_subprocess(
                cmd,
                cwd=tmp_dir,
                timeout=effective_timeout,
                env=env,
            )

        except Exception as exc:
            logger.exception(f"Sandbox test execution error ({language}): {exc}")
            return ExecutionResult(
                stdout="",
                stderr=f"Sandbox test execution error: {exc}",
                exit_code=1,
                timed_out=False,
                execution_time_ms=0.0,
            )
        finally:
            self._cleanup(tmp_dir)


    async def _run_subprocess(
        self,
        cmd: str,
        *,
        cwd: str,
        timeout: int,
        env: Optional[dict[str, str]] = None,
    ) -> ExecutionResult:
        """Run *cmd* as a subprocess with timeout enforcement."""
        run_env = os.environ.copy()
        if env:
            run_env.update(env)

        if platform.system() != "Windows":
            mem_kb = self._max_memory_mb * 1024
            cmd = f"ulimit -v {mem_kb} 2>/dev/null; {cmd}"

        start = time.perf_counter()
        timed_out = False

        try:
            proc = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
                env=run_env,
            )

            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                timed_out = True
                proc.kill()
                await proc.wait()
                stdout_bytes = b""
                stderr_bytes = f"Execution timed out after {timeout}s".encode()

            elapsed_ms = (time.perf_counter() - start) * 1000

            return ExecutionResult(
                stdout=stdout_bytes.decode("utf-8", errors="replace")[:50_000],
                stderr=stderr_bytes.decode("utf-8", errors="replace")[:50_000],
                exit_code=proc.returncode if proc.returncode is not None else 1,
                timed_out=timed_out,
                execution_time_ms=round(elapsed_ms, 2),
            )

        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ExecutionResult(
                stdout="",
                stderr=f"Subprocess creation failed: {exc}",
                exit_code=1,
                timed_out=False,
                execution_time_ms=round(elapsed_ms, 2),
            )

    @staticmethod
    def _cleanup(tmp_dir: Optional[str]) -> None:
        """Remove the temporary directory and all its contents."""
        if tmp_dir is None:
            return
        try:
            import shutil
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception as exc:
            logger.warning(f"Failed to clean up sandbox temp dir {tmp_dir}: {exc}")
