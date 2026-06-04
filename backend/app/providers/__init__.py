"""LLM provider abstraction layer.

Uses Anthropic Claude as the sole LLM provider.
"""

from app.providers.factory import get_model, initialize_provider

__all__ = ["get_model", "initialize_provider"]
