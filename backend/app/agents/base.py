"""Shared agent configuration and factory helpers.

All agents are created through this module to ensure consistent
model configuration, guardrails, and observability.

NOTE: output_type is intentionally NOT passed to Agent(). Many models
(OpenRouter free tier, non-OpenAI providers) don't support structured
outputs via response_format=json_schema. Instead, agents return raw text
and the orchestrator parses JSON manually — works with any model.
"""

from __future__ import annotations

import logging
from typing import Any, Type

from agents import Agent, ModelSettings
from pydantic import BaseModel

from app.ai.prompts import _JSON_PREAMBLE
from app.config import settings
from app.providers.factory import get_model

logger = logging.getLogger("codeintelis.agents")


def create_agent(
    *,
    name: str,
    instructions: str,
    output_type: Type[BaseModel] | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    tools: list[Any] | None = None,
    handoffs: list[Any] | None = None,
    provider: str | None = None,
) -> Agent:
    """Create an agent with standardized configuration.

    Args:
        name: Human-readable agent name for tracing.
        instructions: System prompt / persona for the agent.
        output_type: Kept for reference but NOT passed to Agent (model-compat).
        temperature: Override default temperature.
        max_tokens: Override default max_tokens.
        tools: Optional list of function tools the agent can call.
        handoffs: Optional list of agents this agent can hand off to.
        provider: Optional provider override ("anthropic", "openai", or None for default).
    """
    name_lower = name.lower()
    if "report" not in name_lower and "generator" not in name_lower:
        instructions = instructions + "\n\n" + _JSON_PREAMBLE

    model = get_model(provider)

    model_settings = ModelSettings(
        temperature=temperature if temperature is not None else settings.AI_TEMPERATURE,
        max_tokens=max_tokens if max_tokens is not None else settings.AI_MAX_TOKENS,
    )

    kwargs: dict[str, Any] = {
        "name": name,
        "instructions": instructions,
        "model": model,
        "model_settings": model_settings,
    }


    if tools:
        kwargs["tools"] = tools

    if handoffs:
        kwargs["handoffs"] = handoffs

    agent = Agent(**kwargs)
    logger.debug(f"Created agent: {name} (provider={provider or 'default'})")
    return agent
