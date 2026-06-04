"""Content-hash based LLM result caching to avoid re-analyzing unchanged files.

Moved from app.ai.cache — the old import path still works via
the compatibility shim in app/ai/cache.py.
"""

import hashlib
import logging
import time
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.file_analysis import FileAnalysis

logger = logging.getLogger("codeintelis.utils")

PROMPT_VERSION = "v2.0"


def compute_content_hash(
    content: str,
    prompt_version: str = PROMPT_VERSION,
    project_id: str = "",
) -> str:
    """Compute a SHA-256 hash of file content + prompt version + project scope.

    This ensures:
    - Cached results are invalidated when prompts change
    - Different projects don't share cache (prevents information disclosure)
    """
    payload = f"{project_id}::{prompt_version}::{content}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def get_cached_analysis(
    db: AsyncSession, project_id: str, content_hash: str
) -> Optional[dict]:
    """Check if we already have analysis results for this content hash."""
    result = await db.execute(
        select(FileAnalysis).where(
            FileAnalysis.project_id == project_id,
            FileAnalysis.content_hash == content_hash,
        )
    )
    existing = result.scalar_one_or_none()
    if existing and existing.summary:
        logger.info(f"Cache hit: {existing.file_path} (hash={content_hash[:12]})")
        return {
            "file_name": existing.file_path,
            "summary": existing.summary,
            "language": existing.language,
            "functions": existing.functions,
            "classes": existing.classes,
            "dependencies": existing.dependencies,
            "external_integrations": existing.external_integrations,
            "layer": existing.layer,
            "risks": existing.risks,
        }
    return None



class InMemoryResultCache:
    """TTL-based in-memory cache for LLM agent results.

    Deduplicates identical agent+input requests within the TTL window.
    Thread/async-safe via simple dict operations (GIL-protected).
    """

    def __init__(self, max_size: int = 256, ttl_seconds: int = 3600) -> None:
        self._store: dict[str, tuple[float, Any]] = {}
        self._max_size = max_size
        self._ttl = ttl_seconds

    def get(self, key: str) -> Any | None:
        """Return cached value if present and not expired, else None."""
        entry = self._store.get(key)
        if entry is None:
            return None
        ts, value = entry
        if time.time() - ts > self._ttl:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        """Store a value. Evicts oldest entries if at capacity."""
        if len(self._store) >= self._max_size:
            sorted_keys = sorted(self._store, key=lambda k: self._store[k][0])
            for k in sorted_keys[: self._max_size // 4]:
                del self._store[k]
        self._store[key] = (time.time(), value)

    @staticmethod
    def compute_key(agent_name: str, input_text: str) -> str:
        """Compute a cache key from agent name and input text."""
        return hashlib.sha256(f"{agent_name}::{input_text}".encode()).hexdigest()

    def clear(self) -> None:
        """Clear all cached entries."""
        self._store.clear()

    @property
    def size(self) -> int:
        return len(self._store)


from app.config import settings as _settings
result_cache = InMemoryResultCache(
    max_size=_settings.RESULT_CACHE_MAX_SIZE,
    ttl_seconds=_settings.RESULT_CACHE_TTL_SECONDS,
)
