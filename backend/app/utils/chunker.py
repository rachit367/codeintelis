"""Code chunking strategies for LLM context window management.

Moved from app.ai.chunker — the old import path still works via
the compatibility shim in app/ai/chunker.py.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger("codeintelis.utils")

CHARS_PER_TOKEN = 3.5
DEFAULT_MAX_TOKENS = 6000
MAX_CHUNKS = 100


class CodeChunker:
    """Split source code files into LLM-friendly chunks."""

    def __init__(self, max_tokens: int = DEFAULT_MAX_TOKENS) -> None:
        self.max_chars: int = int(max_tokens * CHARS_PER_TOKEN)

    def estimate_tokens(self, text: str) -> int:
        """Rough token count estimate (avoids tiktoken dependency for speed)."""
        return int(len(text) / CHARS_PER_TOKEN)

    def needs_chunking(self, content: str) -> bool:
        """Check if a file exceeds the token limit."""
        return len(content) > self.max_chars

    def chunk_file(self, content: str, language: str) -> list[str]:
        """Split a file into chunks, respecting code boundaries where possible."""
        if not self.needs_chunking(content):
            return [content]

        chunks = self._split_by_definitions(content, language)
        if chunks:
            merged = self._merge_small_chunks(chunks)
        else:
            merged = self._split_by_blocks(content)

        if len(merged) > MAX_CHUNKS:
            logger.warning(
                f"File produced {len(merged)} chunks, truncating to {MAX_CHUNKS}"
            )
            merged = merged[:MAX_CHUNKS]
        return merged

    def _split_by_definitions(
        self, content: str, language: str
    ) -> Optional[list[str]]:
        """Split by top-level function/class definitions."""
        patterns: dict[str, str] = {
            "Python": r"^(class |def |async def )",
            "JavaScript": r"^(function |class |const |let |var |export )",
            "TypeScript": r"^(function |class |const |let |var |export |interface |type )",
            "Java": r"^(public |private |protected |class |interface |enum )",
            "C#": r"^(public |private |protected |internal |class |interface |enum |namespace )",
            "Go": r"^(func |type |package )",
            "Rust": r"^(fn |pub fn |struct |enum |impl |mod |trait )",
        }

        pattern = patterns.get(language)
        if not pattern:
            return None

        lines = content.split("\n")
        chunks: list[str] = []
        current_chunk_lines: list[str] = []

        for line in lines:
            if re.match(pattern, line) and current_chunk_lines:
                chunk_text = "\n".join(current_chunk_lines)
                if len(chunk_text) > self.max_chars:
                    chunks.extend(self._split_by_blocks(chunk_text))
                else:
                    chunks.append(chunk_text)
                current_chunk_lines = []
            current_chunk_lines.append(line)

        if current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines)
            if len(chunk_text) > self.max_chars:
                chunks.extend(self._split_by_blocks(chunk_text))
            else:
                chunks.append(chunk_text)

        return chunks if chunks else None

    def _split_by_blocks(self, content: str) -> list[str]:
        """Fallback: split by double newlines (paragraph-style blocks)."""
        blocks = re.split(r"\n\s*\n", content)
        chunks: list[str] = []
        current = ""

        for block in blocks:
            if len(current) + len(block) + 2 > self.max_chars:
                if current:
                    chunks.append(current)
                if len(block) > self.max_chars:
                    for i in range(0, len(block), self.max_chars):
                        chunks.append(block[i : i + self.max_chars])
                    current = ""
                else:
                    current = block
            else:
                current = current + "\n\n" + block if current else block

        if current:
            chunks.append(current)

        return chunks

    def _merge_small_chunks(self, chunks: list[str]) -> list[str]:
        """Merge small adjacent chunks to reduce API calls."""
        merged: list[str] = []
        current = ""

        for chunk in chunks:
            if len(current) + len(chunk) + 2 <= self.max_chars:
                current = current + "\n\n" + chunk if current else chunk
            else:
                if current:
                    merged.append(current)
                current = chunk

        if current:
            merged.append(current)

        return merged

    def batch_small_files(
        self, files: list[dict[str, str]], max_batch_chars: int = 0
    ) -> list[list[dict[str, str]]]:
        """Group small files into batches for fewer API calls."""
        max_chars = max_batch_chars or self.max_chars
        batches: list[list[dict[str, str]]] = []
        current_batch: list[dict[str, str]] = []
        current_size = 0

        for f in files:
            file_chars = len(f["content"]) + len(f["path"]) + 100
            if current_size + file_chars > max_chars and current_batch:
                batches.append(current_batch)
                current_batch = []
                current_size = 0
            current_batch.append(f)
            current_size += file_chars

        if current_batch:
            batches.append(current_batch)

        return batches
