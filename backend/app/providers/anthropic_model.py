"""Anthropic Claude model that implements the OpenAI Agents SDK Model interface.

Plugs directly into the Agents SDK runner via the same Model ABC that
OpenAIChatCompletionsModel uses. No shims — native Anthropic API calls
with proper message/response conversion.

Usage:
    from app.providers.anthropic_model import AnthropicChatModel
    model = AnthropicChatModel(model="claude-sonnet-4-20250514", anthropic_client=client)
    agent = Agent(name="...", model=model, ...)
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

import anthropic
from agents import (
    AgentOutputSchemaBase,
    Handoff,
    Model,
    ModelResponse,
    ModelSettings,
    ModelTracing,
    Tool,
    Usage,
)
from agents.models.openai_chatcompletions import Converter

from agents.items import TResponseInputItem, TResponseOutputItem
from agents.models.interface import ResponsePromptParam

from openai.types.chat import ChatCompletionMessage
from openai.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
    Function,
)

logger = logging.getLogger("codeintelis.providers.anthropic")


class AnthropicChatModel(Model):
    """Agents SDK Model backed by Anthropic's native Messages API.

    Converts between the SDK's internal format and Anthropic's format:
    - Input: SDK items → OpenAI messages (via Converter) → Anthropic messages
    - Output: Anthropic response → OpenAI ChatCompletionMessage → SDK output items
    """

    def __init__(
        self,
        model: str,
        anthropic_client: anthropic.AsyncAnthropic,
    ) -> None:
        self.model = model
        self._client = anthropic_client
        self._last_usage: Usage | None = None


    async def get_response(
        self,
        system_instructions: str | None,
        input: str | list[TResponseInputItem],
        model_settings: ModelSettings,
        tools: list[Tool],
        output_schema: AgentOutputSchemaBase | None,
        handoffs: list[Handoff],
        tracing: ModelTracing,
        *,
        previous_response_id: str | None = None,
        conversation_id: str | None = None,
        prompt: ResponsePromptParam | None = None,
    ) -> ModelResponse:
        start = time.perf_counter()

        openai_messages = Converter.items_to_messages(input)
        system_text, anthropic_messages = self._convert_to_anthropic_messages(
            openai_messages, system_instructions
        )

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": anthropic_messages,
            "max_tokens": model_settings.max_tokens or 4096,
        }
        if system_text:
            from app.config import settings
            if settings.ENABLE_PROMPT_CACHING:
                kwargs["system"] = [
                    {"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}
                ]
            else:
                kwargs["system"] = system_text
        if model_settings.temperature is not None:
            kwargs["temperature"] = model_settings.temperature

        anthropic_tools = self._convert_tools(tools, handoffs)
        if anthropic_tools:
            kwargs["tools"] = anthropic_tools

        try:
            response = await self._client.messages.create(**kwargs)
        except anthropic.APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise

        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "anthropic_response",
            extra={
                "model": self.model,
                "elapsed_ms": round(elapsed_ms, 1),
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "stop_reason": response.stop_reason,
                "cache_creation_tokens": getattr(response.usage, "cache_creation_input_tokens", 0),
                "cache_read_tokens": getattr(response.usage, "cache_read_input_tokens", 0),
            },
        )

        message = self._convert_response_to_openai(response)
        items = Converter.message_to_output_items(message)

        usage = Usage(
            requests=1,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
        )
        self._last_usage = usage

        return ModelResponse(
            output=items,
            usage=usage,
            response_id=response.id,
        )

    def stream_response(
        self,
        system_instructions: str | None,
        input: str | list[TResponseInputItem],
        model_settings: ModelSettings,
        tools: list[Tool],
        output_schema: AgentOutputSchemaBase | None,
        handoffs: list[Handoff],
        tracing: ModelTracing,
        *,
        previous_response_id: str | None = None,
        conversation_id: str | None = None,
        prompt: ResponsePromptParam | None = None,
    ) -> AsyncIterator:
        raise NotImplementedError(
            "AnthropicChatModel does not support streaming. "
            "Use get_response() instead."
        )

    @property
    def last_usage(self) -> Usage | None:
        """Last usage data from the most recent API call."""
        return self._last_usage


    @staticmethod
    def _convert_to_anthropic_messages(
        openai_messages: list[dict],
        system_instructions: str | None,
    ) -> tuple[str, list[dict]]:
        """Convert OpenAI chat messages to Anthropic format.

        Returns (system_text, messages) where system messages are extracted
        into the top-level system parameter.
        """
        system_parts: list[str] = []
        if system_instructions:
            system_parts.append(system_instructions)

        messages: list[dict] = []

        for msg in openai_messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role in ("system", "developer"):
                if isinstance(content, str) and content.strip():
                    system_parts.append(content)
                elif isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict) and part.get("type") == "text":
                            system_parts.append(part["text"])
                continue

            if role == "assistant":
                assistant_content: list[dict] = []
                if isinstance(content, str) and content:
                    assistant_content.append({"type": "text", "text": content})
                elif isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict):
                            if part.get("type") == "text":
                                assistant_content.append({"type": "text", "text": part["text"]})

                for tc in msg.get("tool_calls", []):
                    if isinstance(tc, dict) and tc.get("type") == "function":
                        fn = tc.get("function", {})
                        tool_input = fn.get("arguments", "{}")
                        if isinstance(tool_input, str):
                            try:
                                tool_input = json.loads(tool_input)
                            except json.JSONDecodeError:
                                tool_input = {"raw": tool_input}
                        assistant_content.append({
                            "type": "tool_use",
                            "id": tc.get("id", ""),
                            "name": fn.get("name", ""),
                            "input": tool_input,
                        })

                if assistant_content:
                    messages.append({"role": "assistant", "content": assistant_content})
                elif content:
                    messages.append({"role": "assistant", "content": str(content)})

            elif role == "tool":
                messages.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": msg.get("tool_call_id", ""),
                        "content": str(content),
                    }],
                })

            else:
                if isinstance(content, str):
                    messages.append({"role": "user", "content": content})
                elif isinstance(content, list):
                    anthropic_parts = []
                    for part in content:
                        if isinstance(part, dict):
                            if part.get("type") == "text":
                                anthropic_parts.append({"type": "text", "text": part["text"]})
                            elif part.get("type") == "image_url":
                                pass
                    if anthropic_parts:
                        messages.append({"role": "user", "content": anthropic_parts})
                    else:
                        messages.append({"role": "user", "content": str(content)})

        messages = _ensure_valid_anthropic_messages(messages)

        system_text = "\n\n".join(system_parts) if system_parts else ""
        return system_text, messages


    @staticmethod
    def _convert_response_to_openai(
        response: anthropic.types.Message,
    ) -> ChatCompletionMessage:
        """Convert Anthropic Message response to OpenAI ChatCompletionMessage.

        This lets us reuse the Agents SDK's Converter.message_to_output_items().
        """
        text_parts: list[str] = []
        tool_calls: list[ChatCompletionMessageToolCall] = []

        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(
                    ChatCompletionMessageToolCall(
                        id=block.id,
                        type="function",
                        function=Function(
                            name=block.name,
                            arguments=json.dumps(block.input) if isinstance(block.input, dict) else str(block.input),
                        ),
                    )
                )

        return ChatCompletionMessage(
            role="assistant",
            content="\n".join(text_parts) if text_parts else None,
            tool_calls=tool_calls if tool_calls else None,
        )


    @staticmethod
    def _convert_tools(
        tools: list[Tool],
        handoffs: list[Handoff],
    ) -> list[dict]:
        """Convert Agents SDK tools to Anthropic tool format."""
        anthropic_tools: list[dict] = []

        for tool in tools:
            openai_tool = Converter.tool_to_openai(tool)
            if openai_tool and openai_tool.get("type") == "function":
                fn = openai_tool["function"]
                anthropic_tools.append({
                    "name": fn["name"],
                    "description": fn.get("description", ""),
                    "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
                })

        for handoff in handoffs:
            handoff_tool = Converter.convert_handoff_tool(handoff)
            if handoff_tool and handoff_tool.get("type") == "function":
                fn = handoff_tool["function"]
                anthropic_tools.append({
                    "name": fn["name"],
                    "description": fn.get("description", ""),
                    "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
                })

        return anthropic_tools


def _ensure_valid_anthropic_messages(messages: list[dict]) -> list[dict]:
    """Ensure messages follow Anthropic's constraints:
    - Must start with 'user' role
    - Must alternate user/assistant (no consecutive same-role)
    """
    if not messages:
        return [{"role": "user", "content": "Please respond."}]

    result: list[dict] = []

    for msg in messages:
        if not result:
            if msg["role"] != "user":
                result.append({"role": "user", "content": "Begin."})
            result.append(msg)
        elif msg["role"] == result[-1]["role"]:
            prev = result[-1]
            prev_content = prev.get("content", "")
            new_content = msg.get("content", "")
            if isinstance(prev_content, str) and isinstance(new_content, str):
                prev["content"] = prev_content + "\n" + new_content
            elif isinstance(prev_content, list) and isinstance(new_content, list):
                prev["content"] = prev_content + new_content
            elif isinstance(prev_content, str) and isinstance(new_content, list):
                prev["content"] = [{"type": "text", "text": prev_content}] + new_content
            elif isinstance(prev_content, list) and isinstance(new_content, str):
                prev["content"] = prev_content + [{"type": "text", "text": new_content}]
        else:
            result.append(msg)

    if result and result[0]["role"] != "user":
        result.insert(0, {"role": "user", "content": "Begin."})

    return result
