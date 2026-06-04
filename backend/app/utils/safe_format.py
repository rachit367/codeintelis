"""Safe prompt formatting that doesn't break on source code containing { or }.

Python's str.format() raises KeyError/IndexError when the template or
injected values contain literal braces — extremely common in C, Java, Go,
JSON, etc.  This module provides a replacement that only substitutes
explicitly named placeholders.
"""

from __future__ import annotations

import uuid

_SENTINEL = f"__BRACE_{uuid.uuid4().hex[:8]}__"


def safe_prompt_format(template: str, **kwargs: str) -> str:
    """Replace ``{key}`` placeholders without Python's ``str.format()``.

    1. Escaped braces ``{{`` / ``}}`` (used for literal braces in JSON
       examples inside prompts) are temporarily replaced with a sentinel.
    2. Named ``{key}`` placeholders are substituted from *kwargs*.
    3. Sentinels are restored to single ``{`` / ``}``.

    This avoids the KeyError that ``str.format()`` throws when the source
    code being injected contains braces.
    """
    sentinel_open = _SENTINEL + "OPEN"
    sentinel_close = _SENTINEL + "CLOSE"
    result = template.replace("{{", sentinel_open).replace("}}", sentinel_close)

    for key, value in kwargs.items():
        result = result.replace("{" + key + "}", value)

    result = result.replace(sentinel_open, "{").replace(sentinel_close, "}")
    return result
