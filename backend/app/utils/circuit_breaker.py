"""Circuit breaker pattern for LLM API calls.

Prevents cascade failures when the LLM provider is down by fast-failing
after a threshold of consecutive failures, then gradually recovering.

States:
- CLOSED: Normal operation, calls pass through.
- OPEN: Provider is failing — reject calls immediately (raises CircuitBreakerOpenError).
- HALF_OPEN: Recovery probe — allow one call through to test if provider is back.
"""

from __future__ import annotations

import asyncio
import logging
import time
from enum import Enum
from typing import Any, Coroutine

logger = logging.getLogger("codeintelis.circuit_breaker")


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreakerOpenError(Exception):
    """Raised when the circuit breaker is OPEN and calls are being rejected."""

    def __init__(self, recovery_at: float) -> None:
        remaining = max(0, recovery_at - time.monotonic())
        super().__init__(
            f"Circuit breaker is OPEN. Recovery in {remaining:.0f}s."
        )
        self.recovery_at = recovery_at


class CircuitBreaker:
    """Async-safe circuit breaker for wrapping LLM provider calls.

    Args:
        failure_threshold: Consecutive failures before opening the circuit.
        recovery_timeout: Seconds to wait in OPEN state before trying HALF_OPEN.
        half_open_max_calls: Max concurrent calls allowed in HALF_OPEN state.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        half_open_max_calls: int = 1,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time = 0.0
        self._half_open_calls = 0
        self._lock = asyncio.Lock()

    @property
    def state(self) -> CircuitState:
        """Current circuit state (may transition from OPEN to HALF_OPEN on read)."""
        if self._state == CircuitState.OPEN:
            if time.monotonic() - self._last_failure_time >= self.recovery_timeout:
                return CircuitState.HALF_OPEN
        return self._state

    async def call(self, coro: Coroutine[Any, Any, Any]) -> Any:
        """Execute a coroutine through the circuit breaker.

        Raises CircuitBreakerOpenError if the circuit is OPEN.
        """
        async with self._lock:
            current_state = self.state

            if current_state == CircuitState.OPEN:
                raise CircuitBreakerOpenError(
                    self._last_failure_time + self.recovery_timeout
                )

            if current_state == CircuitState.HALF_OPEN:
                if self._half_open_calls >= self.half_open_max_calls:
                    raise CircuitBreakerOpenError(
                        self._last_failure_time + self.recovery_timeout
                    )
                self._half_open_calls += 1

        try:
            result = await coro
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise

    async def _on_success(self) -> None:
        async with self._lock:
            if self._state in (CircuitState.HALF_OPEN, CircuitState.CLOSED):
                self._failure_count = 0
                self._half_open_calls = 0
                if self._state != CircuitState.CLOSED:
                    logger.info("Circuit breaker: HALF_OPEN -> CLOSED (recovery confirmed)")
                self._state = CircuitState.CLOSED

    async def _on_failure(self) -> None:
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()

            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.OPEN
                self._half_open_calls = 0
                logger.warning(
                    "Circuit breaker: HALF_OPEN -> OPEN (recovery probe failed)"
                )

            elif self._failure_count >= self.failure_threshold:
                self._state = CircuitState.OPEN
                logger.warning(
                    f"Circuit breaker: CLOSED -> OPEN "
                    f"({self._failure_count} consecutive failures)"
                )
