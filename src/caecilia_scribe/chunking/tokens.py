# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Token counting for the chunker (SPEC §8.1, task 6.1).

Tokens are counted with tiktoken (default encoding `cl100k_base`). If tiktoken cannot load the
encoding (not installed, no network to fetch the BPE file on first use, or an unknown encoding
name), the count falls back to `ceil(len(text) / 4)`. Each encoding is loaded at most once per
process; a failed load is cached too, so the fallback does not retry on every call.
`uses_fallback()` lets callers report that counts are estimates (D-016).

Text is encoded as plain text: special-token markers such as `<|endoftext|>` inside a PDF are
counted like any other characters instead of raising.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

DEFAULT_ENCODING = "cl100k_base"


def _get_encoding(name: str) -> Any:
    import tiktoken

    return tiktoken.get_encoding(name)


@lru_cache(maxsize=None)
def load_encoding(name: str) -> Any | None:
    """Return the tiktoken encoding `name`, or None if it cannot be loaded."""
    try:
        return _get_encoding(name)
    except Exception:  # noqa: BLE001 - any load failure means "use the fallback"
        return None


def uses_fallback(name: str = DEFAULT_ENCODING) -> bool:
    """True when counts for encoding `name` come from the `len / 4` estimate."""
    return load_encoding(name) is None


def count_tokens(text: str, name: str = DEFAULT_ENCODING) -> int:
    """Count the tokens of `text` with encoding `name` (fallback: `ceil(len(text) / 4)`)."""
    encoding = load_encoding(name)
    if encoding is None:
        return math.ceil(len(text) / 4)
    return len(encoding.encode(text, disallowed_special=()))
