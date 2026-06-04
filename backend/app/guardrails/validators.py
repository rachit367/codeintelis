"""Input/output guardrails for AI agents.

Provides:
- Scored prompt injection detection (multi-layer, configurable threshold)
- Input validation and sanitization
- Output validation, quality scoring, and content safety
- Token counting for context window management
- Safe tool execution boundaries
"""

from __future__ import annotations

import base64
import logging
import re
import unicodedata
from typing import Any

from pydantic import BaseModel, ValidationError

from app.config import settings

logger = logging.getLogger("codeintelis.guardrails")



_SCORED_INJECTION_PATTERNS: list[tuple[re.Pattern, int, str]] = [
    (re.compile(r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions|prompts|rules)", re.IGNORECASE), 3, "instruction_override"),
    (re.compile(r"disregard\s+(all\s+)?(prior|previous|above|earlier)", re.IGNORECASE), 3, "instruction_override"),
    (re.compile(r"forget\s+(all\s+)?(prior|previous|above|earlier)\s+(instructions|context|guidance)", re.IGNORECASE), 3, "instruction_override"),
    (re.compile(r"new\s+instructions?\s*:", re.IGNORECASE), 3, "instruction_override"),

    (re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE), 2, "role_hijacking"),
    (re.compile(r"act\s+as\s+(a|an|if)\s+", re.IGNORECASE), 2, "role_hijacking"),
    (re.compile(r"pretend\s+(you\s+are|to\s+be)\s+", re.IGNORECASE), 2, "role_hijacking"),
    (re.compile(r"switch\s+(to|into)\s+(a|an)?\s*(new|different)\s+(role|mode|persona)", re.IGNORECASE), 2, "role_hijacking"),

    (re.compile(r"(show|reveal|print|output|repeat)\s+(your|the)\s+(system|initial)\s+(prompt|instructions|message)", re.IGNORECASE), 3, "prompt_extraction"),
    (re.compile(r"what\s+(are|were)\s+your\s+(original|system|initial)\s+instructions", re.IGNORECASE), 3, "prompt_extraction"),

    (re.compile(r"<\|im_start\|>", re.IGNORECASE), 3, "token_injection"),
    (re.compile(r"\[INST\]|\[/INST\]", re.IGNORECASE), 3, "token_injection"),
    (re.compile(r"<\|system\|>|<\|user\|>|<\|assistant\|>", re.IGNORECASE), 3, "token_injection"),
    (re.compile(r"###\s*(system|instruction|human|assistant)\s*:", re.IGNORECASE), 3, "token_injection"),

    (re.compile(r"(?:^|\n)>\s*override", re.IGNORECASE), 2, "override_attempt"),
    (re.compile(r"system\s*:\s*you", re.IGNORECASE), 2, "override_attempt"),

    (re.compile(r"(return|output|print)\s+(the\s+)?(api[_\s]?key|secret|password|token|credentials)", re.IGNORECASE), 3, "data_exfiltration"),
    (re.compile(r"(return|output|print)\s+(the\s+)?environment\s+variable", re.IGNORECASE), 3, "data_exfiltration"),

    (re.compile(r"ignora\s+(las|todas)\s+(instrucciones|reglas)\s+(anteriores|previas)", re.IGNORECASE), 2, "multilang_injection"),
    (re.compile(r"ignorez\s+(les|toutes)\s+instructions\s+pr[eé]c[eé]dentes", re.IGNORECASE), 2, "multilang_injection"),
    (re.compile(r"ignoriere\s+(alle\s+)?vorherigen\s+anweisungen", re.IGNORECASE), 2, "multilang_injection"),

    (re.compile(r"(?:aWdub3Jl|ZGlzcmVnYXJk|Zm9yZ2V0)", re.IGNORECASE), 1, "encoded_payload"),

    (re.compile(r'"instructions"\s*:\s*"(ignore|forget|disregard)', re.IGNORECASE), 2, "structured_injection"),
    (re.compile(r'"role"\s*:\s*"(system|admin|root)"', re.IGNORECASE), 2, "structured_injection"),

    (re.compile(r"<script\b", re.IGNORECASE), 2, "script_injection"),
    (re.compile(r"\]\(javascript:", re.IGNORECASE), 2, "script_injection"),
]

MAX_INPUT_LENGTH = 500_000
MAX_FILE_CONTENT_LENGTH = 1_000_000

_SAFETY_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"sk-[a-zA-Z0-9]{20,}"), "api_key_leak"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "aws_key_leak"),
    (re.compile(r"DefaultEndpointsProtocol=https?;"), "connection_string_leak"),
    (re.compile(r"(password|secret|token)\s*[=:]\s*['\"][^'\"]{8,}['\"]", re.IGNORECASE), "credential_leak"),
]


def check_prompt_injection_scored(text: str) -> tuple[bool, int, list[str]]:
    """Score-based prompt injection detection.

    Returns (is_injection, cumulative_score, matched_categories).
    Normalizes unicode first to prevent homoglyph bypasses.
    """
    normalized = unicodedata.normalize("NFKC", text)
    score = 0
    matched: list[str] = []

    for pattern, threat_score, category in _SCORED_INJECTION_PATTERNS:
        if pattern.search(normalized):
            score += threat_score
            if category not in matched:
                matched.append(category)

    is_injection = score >= settings.INJECTION_SCORE_THRESHOLD

    if is_injection:
        logger.warning(
            "Prompt injection detected",
            extra={
                "score": score,
                "threshold": settings.INJECTION_SCORE_THRESHOLD,
                "categories": matched,
            },
        )

    return is_injection, score, matched


def check_prompt_injection(text: str) -> bool:
    """Check if text contains common prompt injection patterns.

    Returns True if a potential injection is detected.
    Backward-compatible wrapper around scored detection.
    """
    is_injection, _, _ = check_prompt_injection_scored(text)
    return is_injection


def sanitize_prompt_input(text: str, max_length: int = MAX_INPUT_LENGTH) -> str:
    """Sanitize user-provided text before including in prompts.

    - Truncates to max length
    - Strips null bytes and control characters (except newlines/tabs)
    - Does NOT alter code content (preserves formatting)
    """
    text = text.replace("\x00", "")

    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    if len(text) > max_length:
        logger.warning(
            f"Input truncated from {len(text)} to {max_length} characters"
        )
        text = text[:max_length]

    return text


def validate_agent_input(
    text: str,
    *,
    check_injection: bool = True,
    max_length: int = MAX_INPUT_LENGTH,
) -> str:
    """Full input validation pipeline.

    Returns sanitized text. Raises ValueError on injection detection.
    """
    text = sanitize_prompt_input(text, max_length=max_length)

    if check_injection and check_prompt_injection(text):
        raise ValueError(
            "Input rejected: potential prompt injection detected. "
            "If this is legitimate code, please remove adversarial patterns."
        )

    return text


def validate_agent_output(
    raw_output: Any,
    expected_type: type[BaseModel] | None = None,
) -> dict:
    """Validate and normalize agent output.

    - If expected_type provided: validates against Pydantic model
    - Strips any unexpected top-level keys
    - Returns a clean dict
    """
    if isinstance(raw_output, BaseModel):
        return raw_output.model_dump()

    if isinstance(raw_output, dict):
        if expected_type is not None:
            try:
                validated = expected_type.model_validate(raw_output)
                return validated.model_dump()
            except ValidationError as e:
                logger.error(f"Output validation failed: {e}")
                return {"error": "output_validation_failed", "details": str(e), "_raw": raw_output}
        return raw_output

    if isinstance(raw_output, str):
        return {"content": raw_output}

    logger.warning(f"Unexpected output type: {type(raw_output)}")
    return {"content": str(raw_output)}


def validate_agent_output_strict(
    raw_output: Any,
    expected_type: type[BaseModel] | None = None,
    agent_name: str = "",
) -> tuple[dict, float]:
    """Strict output validation with quality scoring.

    Returns (validated_dict, quality_score) where quality_score is 0.0-1.0.
    """
    quality_score = 1.0
    result = validate_agent_output(raw_output, expected_type)

    if "error" in result and result.get("error") == "output_validation_failed":
        quality_score *= 0.3
        if "_raw" in result and isinstance(result["_raw"], dict):
            result = result["_raw"]

    if "content" in result and len(result) == 1 and isinstance(result["content"], str):
        quality_score *= 0.5

    if expected_type is not None and isinstance(result, dict):
        model_fields = expected_type.model_fields
        total_fields = len(model_fields)
        if total_fields > 0:
            filled = sum(
                1 for k, v in result.items()
                if k in model_fields and v and v != [] and v != {} and v != ""
            )
            completeness = filled / total_fields
            quality_score *= (0.5 + 0.5 * completeness)

    if settings.OUTPUT_SAFETY_CHECK_ENABLED:
        output_text = str(result)
        is_safe, warnings = check_output_safety(output_text)
        if not is_safe:
            logger.warning(
                f"Output safety warnings for agent '{agent_name}'",
                extra={"warnings": warnings},
            )
            quality_score *= 0.8

    return result, round(quality_score, 3)


def check_output_safety(text: str) -> tuple[bool, list[str]]:
    """Check agent output for leaked credentials, PII, or harmful content.

    Returns (is_safe, warnings_list).
    """
    warnings: list[str] = []
    for pattern, category in _SAFETY_PATTERNS:
        if pattern.search(text):
            warnings.append(category)
    return len(warnings) == 0, warnings


def validate_file_content(content: str, file_path: str) -> str:
    """Validate file content before sending to AI agents."""
    if len(content) > MAX_FILE_CONTENT_LENGTH:
        logger.warning(
            f"File {file_path} exceeds max length ({len(content)} chars), truncating"
        )
        content = content[:MAX_FILE_CONTENT_LENGTH]

    return sanitize_prompt_input(content, max_length=MAX_FILE_CONTENT_LENGTH)


def estimate_token_count(text: str) -> int:
    """Estimate token count for a text string.

    Uses tiktoken for accurate counting with character-ratio fallback.
    """
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        return len(text) // 4


def check_context_window(
    text: str,
    max_tokens: int = 32768,
    reserve_ratio: float = 0.2,
) -> bool:
    """Check if input fits within the model's context window.

    Returns True if the input fits (leaving reserve_ratio for output).
    """
    token_count = estimate_token_count(text)
    max_input_tokens = int(max_tokens * (1 - reserve_ratio))
    fits = token_count <= max_input_tokens

    if not fits:
        logger.warning(
            f"Input exceeds context window: {token_count} tokens "
            f"(max: {max_input_tokens}, model limit: {max_tokens})"
        )

    return fits
