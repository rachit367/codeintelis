"""Token usage and cost tracking per analysis session.

Instantiated per-analysis-run in the orchestrator to enforce budget limits
and provide observability into LLM usage.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from app.config import settings

logger = logging.getLogger("codeintelis.guardrails")


@dataclass
class AgentCallRecord:
    agent_name: str
    input_tokens: int
    output_tokens: int
    elapsed_ms: float
    success: bool
    timestamp: float = field(default_factory=time.time)


class CostTracker:
    """Track token usage and cost for a single analysis/migration run."""

    def __init__(self) -> None:
        self._calls: list[AgentCallRecord] = []
        self._cache_hits: int = 0

    def record_call(
        self,
        agent_name: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        elapsed_ms: float = 0.0,
        success: bool = True,
    ) -> None:
        self._calls.append(AgentCallRecord(
            agent_name=agent_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            elapsed_ms=elapsed_ms,
            success=success,
        ))

    @property
    def total_input_tokens(self) -> int:
        return sum(c.input_tokens for c in self._calls)

    @property
    def total_output_tokens(self) -> int:
        return sum(c.output_tokens for c in self._calls)

    @property
    def total_elapsed_ms(self) -> float:
        return sum(c.elapsed_ms for c in self._calls)

    @property
    def call_count(self) -> int:
        return len(self._calls)

    @property
    def success_rate(self) -> float:
        if not self._calls:
            return 1.0
        return sum(1 for c in self._calls if c.success) / len(self._calls)

    @property
    def estimated_cost_usd(self) -> float:
        """Calculate estimated USD cost based on Claude Sonnet pricing."""
        input_cost = (self.total_input_tokens / 1_000_000) * settings.CLAUDE_INPUT_COST_PER_MTK
        output_cost = (self.total_output_tokens / 1_000_000) * settings.CLAUDE_OUTPUT_COST_PER_MTK
        return round(input_cost + output_cost, 6)

    def check_budget(self) -> bool:
        """Returns True if within budget, False if exceeded."""
        if settings.AI_BUDGET_LIMIT_USD <= 0:
            return True
        return self.estimated_cost_usd < settings.AI_BUDGET_LIMIT_USD

    def record_cache_hit(self, agent_name: str) -> None:
        """Record a cache hit (no LLM call made)."""
        self._cache_hits += 1

    @property
    def cache_hit_ratio(self) -> float:
        total = self.call_count + self._cache_hits
        return self._cache_hits / total if total > 0 else 0.0

    def summary(self) -> dict:
        return {
            "total_calls": self.call_count,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_elapsed_ms": round(self.total_elapsed_ms, 1),
            "success_rate": round(self.success_rate, 3),
            "estimated_cost_usd": self.estimated_cost_usd,
            "cache_hits": self._cache_hits,
            "cache_hit_ratio": round(self.cache_hit_ratio, 3),
            "per_agent": self._per_agent_summary(),
        }

    def _per_agent_summary(self) -> dict:
        agents: dict[str, dict] = {}
        for c in self._calls:
            if c.agent_name not in agents:
                agents[c.agent_name] = {
                    "calls": 0, "successes": 0,
                    "input_tokens": 0, "output_tokens": 0,
                    "elapsed_ms": 0.0,
                }
            a = agents[c.agent_name]
            a["calls"] += 1
            a["successes"] += int(c.success)
            a["input_tokens"] += c.input_tokens
            a["output_tokens"] += c.output_tokens
            a["elapsed_ms"] += c.elapsed_ms
        return agents
