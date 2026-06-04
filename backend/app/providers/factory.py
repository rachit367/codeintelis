"""Provider factory — creates the LLM client and model based on env config.

Locked to Anthropic Claude (Claude Sonnet) as the sole LLM provider.
The provider parameter in get_model() is kept for forward compatibility
but always returns the Anthropic model.

Config:
  AI_API_KEY or ANTHROPIC_API_KEY  → Anthropic API key
  AI_MODEL                         → Model name (e.g. claude-sonnet-4-20250514)
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agents import Model

logger = logging.getLogger("codeintelis.providers")

_model: "Model | None" = None
_anthropic_client: object | None = None


def initialize_provider() -> None:
    """Initialize the Anthropic LLM provider. Call once at app startup."""
    global _model, _anthropic_client

    from app.config import settings

    provider = settings.AI_PROVIDER.lower()
    if provider != "anthropic":
        logger.warning(
            f"AI_PROVIDER={provider} is not supported. "
            "Only 'anthropic' is supported. Falling back to Anthropic."
        )

    logger.info(f"Initializing AI provider: anthropic (model={settings.AI_MODEL})")

    import anthropic
    from app.providers.anthropic_model import AnthropicChatModel

    api_key = settings.AI_API_KEY or settings.ANTHROPIC_API_KEY
    if not api_key:
        raise RuntimeError(
            "Anthropic API key not configured. "
            "Set AI_API_KEY or ANTHROPIC_API_KEY in .env"
        )

    _anthropic_client = anthropic.AsyncAnthropic(
        api_key=api_key,
        timeout=settings.AI_REQUEST_TIMEOUT,
    )
    _model = AnthropicChatModel(
        model=settings.AI_MODEL,
        anthropic_client=_anthropic_client,
    )

    logger.info(f"Anthropic provider initialized: {settings.AI_MODEL}")


def get_model(provider: str | None = None) -> "Model":
    """Get the configured LLM model.

    Args:
        provider: Kept for forward compatibility. Always returns
                  the Anthropic model regardless of value.

    Raises RuntimeError if the model is not initialized.
    """
    if provider and provider != "anthropic":
        logger.debug(f"get_model(provider={provider!r}) — ignoring, returning Anthropic model")

    if _model is None:
        raise RuntimeError(
            "AI provider not initialized. Call initialize_provider() first."
        )
    return _model


async def shutdown_provider() -> None:
    """Clean up provider resources."""
    global _model, _anthropic_client
    if _anthropic_client:
        if hasattr(_anthropic_client, "close"):
            await _anthropic_client.close()
        _anthropic_client = None
    _model = None
    logger.info("AI provider shut down")
