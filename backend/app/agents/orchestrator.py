"""Agent Orchestrator — central coordination layer for all AI agent workflows.

Replaces: app.ai.orchestrator.AIOrchestrator
Preserves the same public method signatures so services can migrate incrementally.

Features:
- Multi-agent workflow coordination
- Concurrency control via asyncio.Semaphore
- Circuit breaker for LLM provider failures
- Retry with fallback strategies
- Input/output guardrails with quality scoring
- Inter-stage validation
- Manual JSON parsing (works with any model, not just OpenAI)
- Structured logging with timing metrics for observability
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from agents import Runner

from app.agents.file_analyzer import create_file_analyzer, format_file_analysis_input
from app.agents.architecture_agent import create_architecture_agent, format_architecture_input
from app.agents.risk_assessor import create_risk_assessor, format_risk_assessment_input
from app.agents.code_explainer import create_code_explainer, format_code_explanation_input
from app.agents.migration_planner import (
    create_arch_classifier,
    format_classification_input,
    create_lift_shift_planner,
    format_lift_shift_input,
    create_backend_microservices_planner,
    format_backend_microservices_input,
    create_frontend_microfrontend_planner,
    format_frontend_microfrontend_input,
    create_mvc_split_planner,
    format_mvc_split_input,
    create_microservices_planner,
    format_microservices_input,
)
from app.agents.report_generator import (
    create_report_generator,
    format_analysis_report_input,
    format_migration_report_input,
)
from app.config import settings
from app.guardrails.cost_tracker import CostTracker
from app.guardrails.validators import (
    validate_agent_input,
    validate_agent_output,
    validate_agent_output_strict,
    validate_file_content,
    estimate_token_count,
)
from app.utils.chunker import CodeChunker
from app.utils.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError

logger = logging.getLogger("codeintelis.orchestrator")



class AgentMetrics:
    """Collects timing and quality metrics for agent calls within a session."""

    def __init__(self) -> None:
        self._calls: list[dict] = []

    def record(
        self,
        agent_name: str,
        elapsed_ms: float,
        success: bool,
        input_tokens: int = 0,
        output_tokens: int = 0,
        confidence: float = 0.0,
        retries: int = 0,
    ) -> None:
        self._calls.append({
            "agent_name": agent_name,
            "elapsed_ms": round(elapsed_ms, 1),
            "success": success,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "confidence": confidence,
            "retries": retries,
        })

    def summary(self) -> dict:
        if not self._calls:
            return {"total_calls": 0}
        total_elapsed = sum(c["elapsed_ms"] for c in self._calls)
        successes = sum(1 for c in self._calls if c["success"])
        confidences = [c["confidence"] for c in self._calls if c["confidence"] > 0]
        return {
            "total_calls": len(self._calls),
            "total_elapsed_ms": round(total_elapsed, 1),
            "success_rate": round(successes / len(self._calls), 3),
            "avg_confidence": round(sum(confidences) / len(confidences), 3) if confidences else 0.0,
            "total_input_tokens": sum(c["input_tokens"] for c in self._calls),
            "total_output_tokens": sum(c["output_tokens"] for c in self._calls),
        }


class AgentOrchestrator:
    """Multi-agent orchestration layer for code analysis and migration planning.

    Drop-in replacement for the legacy AIOrchestrator. All public methods
    maintain backward-compatible return types (dicts/lists).
    """

    def __init__(self) -> None:
        self.chunker = CodeChunker()
        self._semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_AGENTS)
        self._circuit_breaker = CircuitBreaker(
            failure_threshold=15, recovery_timeout=30.0
        )
        self._metrics = AgentMetrics()
        self._cost_tracker = CostTracker()

    def get_metrics(self) -> dict:
        """Return aggregated metrics for all agent calls in this session."""
        return self._metrics.summary()

    def get_cost_summary(self) -> dict:
        """Return cost tracking summary for this session."""
        return self._cost_tracker.summary()

    def log_pipeline_summary(self, pipeline_name: str = "pipeline") -> None:
        """Log structured summary of cost and metrics for this session."""
        cost = self._cost_tracker.summary()
        metrics = self._metrics.summary()
        logger.info(
            f"{pipeline_name}_complete",
            extra={
                "total_calls": cost.get("total_calls", 0),
                "estimated_cost_usd": cost.get("estimated_cost_usd", 0),
                "total_input_tokens": cost.get("total_input_tokens", 0),
                "total_output_tokens": cost.get("total_output_tokens", 0),
                "success_rate": metrics.get("success_rate", 0),
                "cache_hit_ratio": cost.get("cache_hit_ratio", 0),
                "model": "claude-sonnet",
            },
        )


    async def _run_agent(
        self,
        agent,
        user_input: str,
        *,
        check_injection: bool = False,
        retries: int | None = None,
    ) -> Any:
        """Run an agent with input validation, circuit breaker, retries, and output normalization."""
        max_retries = retries if retries is not None else settings.AGENT_MAX_RETRIES
        sanitized_input = validate_agent_input(
            user_input, check_injection=check_injection
        )

        input_tokens = estimate_token_count(sanitized_input)

        from app.utils.cache import result_cache
        cache_key: str | None = None
        if settings.ENABLE_RESULT_CACHE:
            cache_key = result_cache.compute_key(agent.name, sanitized_input)
            cached = result_cache.get(cache_key)
            if cached is not None:
                self._cost_tracker.record_cache_hit(agent.name)
                logger.debug(f"Cache hit for agent '{agent.name}'")
                return cached

        last_error: Exception | None = None
        attempts_used = 0

        for attempt in range(1, max_retries + 1):
            attempts_used = attempt
            if not self._cost_tracker.check_budget():
                raise RuntimeError(
                    f"AI budget exceeded: ${self._cost_tracker.estimated_cost_usd:.4f}"
                )
            start_time = time.perf_counter()
            try:
                async with self._semaphore:
                    async with asyncio.timeout(settings.AI_REQUEST_TIMEOUT):
                        result = await self._circuit_breaker.call(
                            Runner.run(agent, input=sanitized_input)
                        )

                elapsed_ms = (time.perf_counter() - start_time) * 1000
                output_text = str(result.final_output)
                output_tokens = estimate_token_count(output_text)

                self._cost_tracker.record_call(
                    agent_name=agent.name,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    elapsed_ms=elapsed_ms,
                    success=True,
                )

                logger.info(
                    "agent_completed",
                    extra={
                        "agent_name": agent.name,
                        "attempt": attempt,
                        "elapsed_ms": round(elapsed_ms, 1),
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                    },
                )
                self._metrics.record(
                    agent.name, elapsed_ms, success=True,
                    input_tokens=input_tokens, output_tokens=output_tokens,
                    retries=attempt - 1,
                )
                if settings.ENABLE_RESULT_CACHE:
                    result_cache.set(cache_key, result.final_output)
                return result.final_output

            except Exception as e:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                last_error = e
                if isinstance(e, CircuitBreakerOpenError):
                    backoff = min(self._circuit_breaker.recovery_timeout, 30)
                elif isinstance(e, asyncio.TimeoutError):
                    last_error = TimeoutError(
                        f"Agent '{agent.name}' timed out after {settings.AI_REQUEST_TIMEOUT}s"
                    )
                    backoff = min(2 ** attempt, 30)
                else:
                    err_str = str(e).lower()
                    if "authentication" in err_str or "401" in err_str or "403" in err_str:
                        logger.error(f"Agent '{agent.name}' auth error (non-retryable): {e}")
                        raise
                    if "context" in err_str and "token" in err_str:
                        logger.error(f"Agent '{agent.name}' context overflow (non-retryable): {e}")
                        raise
                    backoff = min(2 ** attempt, 30)

                logger.warning(
                    f"Agent '{agent.name}' failed (attempt {attempt}/{max_retries}): {last_error}"
                )
                self._cost_tracker.record_call(
                    agent_name=agent.name, input_tokens=input_tokens,
                    elapsed_ms=elapsed_ms, success=False,
                )
                if attempt < max_retries:
                    await asyncio.sleep(backoff)

        self._metrics.record(
            agent.name, 0.0, success=False,
            input_tokens=input_tokens, retries=attempts_used,
        )
        logger.error(f"Agent '{agent.name}' exhausted all retries: {last_error}")
        raise last_error  # type: ignore[misc]

    @staticmethod
    def _safe_json_parse(text: str) -> Any:
        """Parse JSON from raw LLM text, handling markdown fences and surrounding text."""
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)
        if text.endswith("```"):
            text = text[:-3].strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            start = text.find(start_char)
            if start == -1:
                continue
            depth = 0
            end = -1
            in_string = False
            escape_next = False
            for i in range(start, len(text)):
                ch = text[i]
                if escape_next:
                    escape_next = False
                    continue
                if ch == '\\' and in_string:
                    escape_next = True
                    continue
                if ch == '"' and not escape_next:
                    in_string = not in_string
                    continue
                if in_string:
                    continue
                if ch == start_char:
                    depth += 1
                elif ch == end_char:
                    depth -= 1
                    if depth == 0:
                        end = i
                        break
            if end > start:
                candidate = text[start:end + 1]
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    pass
        logger.error(f"JSON parse error: no valid JSON found.\nRaw (first 500): {text[:500]}")
        return None

    def _output_to_dict(self, output: Any, agent_name: str = "") -> dict:
        """Convert raw agent output (string/Pydantic/dict) to dict with quality scoring."""
        if isinstance(output, str):
            parsed = self._safe_json_parse(output)
            if isinstance(parsed, dict):
                result = parsed
            elif isinstance(parsed, list):
                result = {"items": parsed}
            else:
                logger.warning(
                    f"Agent '{agent_name}' returned unparseable output "
                    f"(len={len(output)}). Last 100 chars: ...{output[-100:]}"
                )
                result = {"content": output}
        else:
            result = validate_agent_output(output)

        confidence = self._compute_confidence_score(result)
        result["_confidence_score"] = confidence

        self._metrics.record(
            agent_name or "unknown", 0.0, success=True, confidence=confidence,
        )

        return result

    def _compute_confidence_score(self, output: dict) -> float:
        """Compute a quality/confidence score for an agent output."""
        if not isinstance(output, dict):
            return 0.0

        score = 1.0

        if "content" in output and len(output) <= 2:
            score *= 0.4

        if "error" in output:
            score *= 0.2

        meaningful_fields = sum(
            1 for k, v in output.items()
            if not k.startswith("_") and v and v != [] and v != {}
        )
        if meaningful_fields < 3:
            score *= 0.6
        elif meaningful_fields < 5:
            score *= 0.8

        return round(score, 3)


    _VALID_LAYERS = {"controller", "service", "repository", "utility", "config", "model", "middleware", "test", "unknown"}
    _VALID_ARCH_PATTERNS = {"monolith", "layered", "modular_monolith", "microservices", "serverless", "unknown"}
    _VALID_CLASSIFICATIONS = {"backend_only", "frontend_only", "mvc"}

    _STAGE_REQUIRED_FIELDS: dict[str, list[str]] = {
        "file_analysis": ["summary"],
        "architecture": ["architecture_pattern", "layers"],
        "classification": ["classification"],
        "lift_shift": ["overview"],
        "microservices": ["overview"],
        "backend_microservices": ["overview"],
        "frontend_microfrontend": ["overview"],
        "mvc_split": ["overview"],
    }

    def _validate_stage_output(self, stage: str, output: dict) -> tuple[bool, str]:
        """Validate output quality at pipeline stage boundaries.

        Returns (is_valid, reason). On failure, output is still usable but degraded.
        """
        if "error" in output:
            return False, f"Stage '{stage}' returned an error"

        required = self._STAGE_REQUIRED_FIELDS.get(stage, [])
        for field in required:
            if not output.get(field):
                return False, f"Missing {field}"

        if stage == "file_analysis":
            if output.get("layer", "unknown") not in self._VALID_LAYERS:
                return False, f"Invalid layer: {output.get('layer')}"
        elif stage == "classification":
            if output.get("classification") not in self._VALID_CLASSIFICATIONS:
                return False, f"Invalid classification: {output.get('classification')}"
        elif stage == "risk_assessment":
            if not isinstance(output, list) and not output.get("risks"):
                return False, "Empty risk assessment"

        return True, ""


    async def analyze_file(self, file_path: str, content: str, language: str) -> dict:
        """Analyze a single file using the File Analyzer agent."""
        content = validate_file_content(content, file_path)

        chunks = self.chunker.chunk_file(content, language)
        if len(chunks) == 1:
            return await self._analyze_single_chunk(file_path, content, language)

        results = []
        for i, chunk in enumerate(chunks):
            chunk_path = f"{file_path} (chunk {i + 1}/{len(chunks)})"
            result = await self._analyze_single_chunk(chunk_path, chunk, language)
            if result:
                results.append(result)
        return self._merge_chunk_results(file_path, language, results)

    async def _analyze_single_chunk(
        self, file_path: str, content: str, language: str
    ) -> dict:
        """Analyze a single code chunk via the File Analyzer agent."""
        agent = create_file_analyzer()
        user_input = format_file_analysis_input(file_path, content, language)

        try:
            output = await self._run_agent(agent, user_input, check_injection=False)
            result = self._output_to_dict(output, agent_name="File Analyzer")

            is_valid, reason = self._validate_stage_output("file_analysis", result)
            if not is_valid:
                logger.warning(f"File analysis validation: {reason} for {file_path}")
                result["_quality_warning"] = reason

            return result
        except Exception as e:
            logger.error(f"File analysis failed for {file_path}: {e}")
            return {"file_name": file_path, "summary": f"Analysis error: {e}", "error": True}

    def _merge_chunk_results(
        self, file_path: str, language: str, results: list[dict]
    ) -> dict:
        """Merge results from multiple chunks of the same file."""
        merged: dict[str, Any] = {
            "file_name": file_path,
            "summary": "",
            "language": language,
            "functions": [],
            "classes": [],
            "dependencies": {"internal": [], "external": []},
            "external_integrations": [],
            "layer": "unknown",
            "risks": [],
        }

        summaries: list[str] = []
        for r in results:
            if not r:
                continue
            summaries.append(r.get("summary", ""))
            merged["functions"].extend(r.get("functions") or [])
            merged["classes"].extend(r.get("classes") or [])
            deps = r.get("dependencies") or {}
            merged["dependencies"]["internal"].extend(deps.get("internal") or [])
            merged["dependencies"]["external"].extend(deps.get("external") or [])
            merged["external_integrations"].extend(r.get("external_integrations") or [])
            merged["risks"].extend(r.get("risks") or [])
            if r.get("layer") and r["layer"] != "unknown":
                merged["layer"] = r["layer"]

        merged["summary"] = " | ".join(filter(None, summaries))
        merged["dependencies"]["internal"] = list(set(merged["dependencies"]["internal"]))
        merged["dependencies"]["external"] = list(set(merged["dependencies"]["external"]))
        merged["external_integrations"] = list(set(merged["external_integrations"]))
        return merged

    async def analyze_files_parallel(self, files: list[dict[str, str]]) -> list[dict]:
        """Analyze multiple files in parallel with concurrency control."""
        tasks = [
            self.analyze_file(f["path"], f["content"], f["language"])
            for f in files
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        parsed: list[dict] = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Analysis error for {files[i]['path']}: {result}")
                parsed.append({
                    "file_name": files[i]["path"],
                    "summary": f"Error: {result}",
                    "error": True,
                })
            else:
                parsed.append(result)
        return parsed


    async def extract_architecture(
        self,
        file_analyses: list[dict],
        project_metadata: dict,
        dependency_graph: dict,
    ) -> dict:
        """Extract high-level architecture from file analyses."""
        agent = create_architecture_agent()
        user_input = format_architecture_input(
            file_analyses, project_metadata, dependency_graph
        )

        try:
            output = await self._run_agent(agent, user_input)
            result = self._output_to_dict(output, agent_name="Architecture Extractor")

            is_valid, reason = self._validate_stage_output("architecture", result)
            if not is_valid:
                logger.warning(f"Architecture validation: {reason}")
                result["_quality_warning"] = reason

            return result
        except Exception as e:
            logger.error(f"Architecture extraction failed: {e}")
            return {"error": "Architecture extraction failed"}


    async def assess_risks(
        self,
        architecture_summary: dict,
        project_metadata: dict,
    ) -> list[dict]:
        """Assess migration risks based on architecture."""
        agent = create_risk_assessor()
        user_input = format_risk_assessment_input(architecture_summary, project_metadata)

        try:
            output = await self._run_agent(agent, user_input)
            if isinstance(output, str):
                parsed = self._safe_json_parse(output)
                if isinstance(parsed, list):
                    return parsed
                if isinstance(parsed, dict):
                    return parsed.get("risks", [])
                return []
            result = self._output_to_dict(output, agent_name="Risk Assessor")
            return result.get("risks", result.get("items", []))
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            return []


    async def _run_plan_stage(
        self,
        stage_name: str,
        agent,
        user_input: str,
        agent_display_name: str,
    ) -> dict:
        """Generic plan generation: run agent, parse, validate."""
        try:
            output = await self._run_agent(agent, user_input)
            result = self._output_to_dict(output, agent_name=agent_display_name)
            is_valid, reason = self._validate_stage_output(stage_name, result)
            if not is_valid:
                logger.warning(f"{stage_name} validation: {reason}")
                result["_quality_warning"] = reason
            return result
        except Exception as e:
            logger.error(f"{agent_display_name} failed: {e}")
            return {"error": f"{agent_display_name} failed"}

    async def classify_architecture(
        self,
        architecture_summary: dict,
        project_metadata: dict,
    ) -> dict:
        """Classify the app as backend_only, frontend_only, or mvc."""
        agent = create_arch_classifier()
        user_input = format_classification_input(architecture_summary, project_metadata)
        return await self._run_plan_stage("classification", agent, user_input, "Architecture Classifier")

    async def generate_lift_shift_plan(
        self,
        architecture_summary: dict,
        project_metadata: dict,
        risks: list[dict],
    ) -> dict:
        """Generate a Lift & Shift migration plan."""
        agent = create_lift_shift_planner()
        user_input = format_lift_shift_input(architecture_summary, project_metadata, risks)
        return await self._run_plan_stage("lift_shift", agent, user_input, "Lift & Shift Planner")

    async def generate_microservices_plan(
        self,
        architecture_summary: dict,
        project_metadata: dict,
    ) -> dict:
        """Generate a general Microservices decomposition plan."""
        agent = create_microservices_planner()
        user_input = format_microservices_input(architecture_summary, project_metadata)
        return await self._run_plan_stage("microservices", agent, user_input, "Microservices Planner")

    async def generate_backend_microservices_plan(
        self,
        architecture_summary: dict,
        project_metadata: dict,
        classification: dict,
    ) -> dict:
        """Generate microservices plan for a backend-only app."""
        agent = create_backend_microservices_planner()
        user_input = format_backend_microservices_input(
            architecture_summary, project_metadata, classification
        )
        return await self._run_plan_stage("backend_microservices", agent, user_input, "Backend Microservices Planner")

    async def generate_frontend_microfrontend_plan(
        self,
        architecture_summary: dict,
        project_metadata: dict,
        classification: dict,
    ) -> dict:
        """Generate micro-frontend plan for a frontend-only app."""
        agent = create_frontend_microfrontend_planner()
        user_input = format_frontend_microfrontend_input(
            architecture_summary, project_metadata, classification
        )
        return await self._run_plan_stage("frontend_microfrontend", agent, user_input, "Frontend Micro-Frontend Planner")

    async def generate_mvc_split_plan(
        self,
        architecture_summary: dict,
        project_metadata: dict,
        classification: dict,
    ) -> dict:
        """Generate frontend+backend separation plan for an MVC monolith."""
        agent = create_mvc_split_planner()
        user_input = format_mvc_split_input(
            architecture_summary, project_metadata, classification
        )
        return await self._run_plan_stage("mvc_split", agent, user_input, "MVC Split Planner")


    async def explain_code_entity(
        self,
        file_path: str,
        code: str,
        entity_type: str,
        entity_name: str,
    ) -> dict:
        """Extract and explain a specific function/class line-by-line."""
        agent = create_code_explainer()
        user_input = format_code_explanation_input(file_path, code, entity_type, entity_name)

        try:
            output = await self._run_agent(agent, user_input, check_injection=False)
            return self._output_to_dict(output, agent_name="Code Explainer")
        except Exception as e:
            logger.error(f"Code explanation failed for {entity_name}: {e}")
            return {"error": "Explanation generation failed"}


    async def generate_analysis_report_markdown(
        self,
        project_name: str,
        file_count: int,
        languages: dict,
        frameworks: dict,
        entry_points: list,
        architecture_summary: dict,
        risk_assessment: list,
        file_analyses_summary: str,
        dependency_graph: dict,
    ) -> str:
        """Generate a comprehensive analysis report in Markdown."""
        agent = create_report_generator()
        user_input = format_analysis_report_input(
            project_name, file_count, languages, frameworks,
            entry_points, architecture_summary, risk_assessment,
            file_analyses_summary, dependency_graph,
        )

        try:
            output = await self._run_agent(agent, user_input)
            return self._strip_markdown_fences(str(output))
        except Exception as e:
            logger.error(f"Analysis report generation failed: {e}")
            return f"# Report Generation Failed\n\nError: {e}"

    async def generate_migration_report_markdown(
        self,
        project_name: str,
        strategy_type: str,
        architecture_summary: dict,
        migration_data: dict,
        risk_assessment: list,
        timeline_data: dict,
    ) -> str:
        """Generate a comprehensive migration report in Markdown."""
        agent = create_report_generator()
        user_input = format_migration_report_input(
            project_name, strategy_type, architecture_summary,
            migration_data, risk_assessment, timeline_data,
        )

        try:
            output = await self._run_agent(agent, user_input)
            return self._strip_markdown_fences(str(output))
        except Exception as e:
            logger.error(f"Migration report generation failed: {e}")
            return f"# Report Generation Failed\n\nError: {e}"

    @staticmethod
    def _strip_markdown_fences(text: str) -> str:
        """Strip markdown code fences if the LLM wraps its output."""
        report = text.strip()
        if report.startswith("```markdown"):
            report = report[len("```markdown"):].strip()
        if report.startswith("```"):
            report = report[3:].strip()
        if report.endswith("```"):
            report = report[:-3].strip()
        return report


    async def understand_source_code(
        self,
        files: list[dict],
        source_language: str,
        target_language: str,
    ) -> dict:
        """Step 1: Analyze source code for migration — structure, types, patterns."""
        from app.agents.code_understanding_agent import (
            create_code_understanding_agent,
            format_code_understanding_input,
        )

        agent = create_code_understanding_agent()
        user_input = format_code_understanding_input(files, source_language, target_language)

        try:
            output = await self._run_agent(agent, user_input)
            return self._output_to_dict(output, agent_name="Code Understanding Agent")
        except Exception as e:
            logger.error(f"Source code understanding failed: {e}")
            return {"error": f"Code understanding failed: {e}"}

    async def migrate_code(
        self,
        source_analysis: dict,
        files: list[dict],
        source_language: str,
        target_language: str,
    ) -> dict:
        """Step 2: Convert code to target language."""
        from app.agents.code_migration_agent import (
            create_code_migration_agent,
            format_code_migration_input,
        )

        agent = create_code_migration_agent()
        user_input = format_code_migration_input(
            source_analysis, files, source_language, target_language
        )

        try:
            output = await self._run_agent(agent, user_input)
            return self._output_to_dict(output, agent_name="Code Migration Agent")
        except Exception as e:
            logger.error(f"Code migration failed: {e}")
            return {"error": f"Code migration failed: {e}"}

    async def validate_migration(
        self,
        source_files: list[dict],
        migrated_files: list[dict],
        source_analysis: dict,
    ) -> dict:
        """Step 3: Validate migrated code against original."""
        from app.agents.code_validation_agent import (
            create_code_validation_agent,
            format_code_validation_input,
        )

        agent = create_code_validation_agent()
        user_input = format_code_validation_input(
            source_files, migrated_files, source_analysis
        )

        try:
            output = await self._run_agent(agent, user_input)
            return self._output_to_dict(output, agent_name="Code Validation Agent")
        except Exception as e:
            logger.error(f"Migration validation failed: {e}")
            return {"error": f"Migration validation failed: {e}"}

    async def generate_migration_tests(
        self,
        migrated_files: list[dict],
        validation_report: dict,
        target_language: str,
    ) -> dict:
        """Step 4: Generate tests for migrated code."""
        from app.agents.code_test_agent import (
            create_code_test_agent,
            format_code_test_input,
        )

        agent = create_code_test_agent()
        user_input = format_code_test_input(
            migrated_files, validation_report, target_language
        )

        try:
            output = await self._run_agent(agent, user_input)
            return self._output_to_dict(output, agent_name="Code Test Agent")
        except Exception as e:
            logger.error(f"Test generation failed: {e}")
            return {"error": f"Test generation failed: {e}"}

    async def package_migration(
        self,
        migrated_files: list[dict],
        test_report: dict,
        target_language: str,
        project_name: str,
    ) -> dict:
        """Step 5: Package migrated code for delivery."""
        from app.agents.code_packaging_agent import (
            create_code_packaging_agent,
            format_code_packaging_input,
        )

        agent = create_code_packaging_agent()
        user_input = format_code_packaging_input(
            migrated_files, test_report, target_language, project_name
        )

        try:
            output = await self._run_agent(agent, user_input)
            return self._output_to_dict(output, agent_name="Code Packaging Agent")
        except Exception as e:
            logger.error(f"Code packaging failed: {e}")
            return {"error": f"Code packaging failed: {e}"}


    def build_dependency_graph(self, file_analyses: list[dict]) -> dict:
        """Build a dependency graph from file analysis results."""
        nodes: list[dict] = []
        edges: list[dict] = []
        file_names = {fa["file_name"] for fa in file_analyses if "file_name" in fa}

        suffix_index: dict[str, str] = {}
        for fname in file_names:
            parts = fname.replace("\\", "/").split("/")
            for i in range(len(parts)):
                suffix = "/".join(parts[i:])
                suffix_index.setdefault(suffix, fname)

        ext_node_ids: set[str] = set()

        for fa in file_analyses:
            fname = fa.get("file_name", "")
            nodes.append({
                "id": fname,
                "label": fname.split("/")[-1] if "/" in fname else fname,
                "layer": fa.get("layer", "unknown"),
                "language": fa.get("language", ""),
            })

            deps = fa.get("dependencies", {})
            for dep in deps.get("internal", []):
                target = suffix_index.get(dep)
                if target:
                    edges.append({"source": fname, "target": target, "type": "internal"})

            for dep in deps.get("external", []):
                ext_id = f"ext:{dep}"
                if ext_id not in ext_node_ids:
                    ext_node_ids.add(ext_id)
                    nodes.append({
                        "id": ext_id, "label": dep,
                        "layer": "external", "language": "",
                    })
                edges.append({"source": fname, "target": ext_id, "type": "external"})

        return {"nodes": nodes, "edges": edges}
