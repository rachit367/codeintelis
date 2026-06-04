"""Per-user rate limiting for agent calls.

Distinct from the HTTP rate limiter in middleware — this limits the number
of LLM agent invocations per user to prevent abuse and cost overruns.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict

from app.config import settings

logger = logging.getLogger("codeintelis.guardrails")


class AgentRateLimiter:
    """In-memory sliding-window rate limiter for agent calls per user.

    For production multi-process deployments, replace with Redis-backed
    implementation (same interface).
    """

    def __init__(
        self,
        max_calls: int | None = None,
        window_seconds: int | None = None,
    ) -> None:
        self.max_calls = max_calls or settings.AGENT_RATE_LIMIT_PER_USER
        self.window_seconds = window_seconds or settings.AGENT_RATE_LIMIT_WINDOW_SECONDS
        self._hits: dict[str, list[float]] = defaultdict(list)

    def check_and_record(self, user_id: str) -> bool:
        """Check if the user is within rate limits and record the call.

        Returns True if the call is allowed, False if rate limit exceeded.
        """
        now = time.time()
        window_start = now - self.window_seconds

        self._hits[user_id] = [
            t for t in self._hits[user_id] if t > window_start
        ]

        if len(self._hits[user_id]) >= self.max_calls:
            logger.warning(
                f"Agent rate limit exceeded for user {user_id}: "
                f"{len(self._hits[user_id])}/{self.max_calls} calls "
                f"in {self.window_seconds}s window"
            )
            return False

        self._hits[user_id].append(now)
        return True


agent_rate_limiter = AgentRateLimiter()
