# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `hyphenation` (SPEC §6.3, adjusted by D-009): rejoin words split at a line end.

The parser keeps every line-end hyphen as ``"-\\n"`` (D-008). For each ``left-\\nright``:

- the hyphen is **kept** when it belongs to the word:
  - Indonesian reduplication: a base of at least 3 letters ends `left` and starts `right`
    (``buku-buku``, ``buku-bukunya``, ``kemerah-merahan``, ``bermain-main``);
  - sound-changing reduplication from `REDUPLICATION_EXCEPTIONS` (``sayur-mayur``);
  - a configured prefix (`HYPHEN_PREFIXES`: ``non-formal``);
  - digits or a single character on either side (``45-58``, ``uji-t``, ``e-mail``);
  - an uppercase abbreviation before a non-uppercase part (``DNA-binding``, ``PT-nya``);
- otherwise the halves are closed up without the hyphen (``pengem-`` + ``bangan``).

Splits across two blocks are handled by `paragraph_merge`, which calls `join_across`.
"""

from __future__ import annotations

import re

from caecilia_scribe.models import ConvertOptions, Document
from caecilia_scribe.postprocess._common import TEXT_TYPES, note

RULE_ID = "hyphenation"

# Prefixes that are written with a hyphen and must keep it when split at a line end.
HYPHEN_PREFIXES: frozenset[str] = frozenset({"non", "pra"})

# Sound-changing reduplication (kata ulang berubah bunyi). The right part may carry a suffix.
REDUPLICATION_EXCEPTIONS: frozenset[tuple[str, str]] = frozenset(
    {
        ("asal", "usul"),
        ("bolak", "balik"),
        ("compang", "camping"),
        ("gerak", "gerik"),
        ("hiruk", "pikuk"),
        ("kocar", "kacir"),
        ("lauk", "pauk"),
        ("lika", "liku"),
        ("mondar", "mandir"),
        ("porak", "poranda"),
        ("pukul", "memukul"),
        ("ramah", "tamah"),
        ("sayur", "mayur"),
        ("serba", "serbi"),
        ("tolong", "menolong"),
        ("warna", "warni"),
    }
)

MIN_BASE_LETTERS = 3

# Text types the rule rewrites; code and formulas keep their characters as extracted.
_TARGET_TYPES = TEXT_TYPES - {"code", "formula"}
_IN_BLOCK = re.compile(r"(\w+)-[ \t]*\n[ \t]*(\w+)")
_TRAILING_WORD = re.compile(r"(\w+)-\s*$")
_LEADING_WORD = re.compile(r"^\s*(\w+)")


def _hyphen_belongs_to_word(left: str, right: str) -> bool:
    if len(left) == 1 or len(right) == 1:
        return True
    if left[-1].isdigit() or right[0].isdigit():
        return True
    lo_left, lo_right = left.lower(), right.lower()
    if lo_left in HYPHEN_PREFIXES:
        return True
    if left.isupper() and not right.isupper():
        return True
    if any(lo_left == a and lo_right.startswith(b) for a, b in REDUPLICATION_EXCEPTIONS):
        return True
    longest = min(len(lo_left), len(lo_right))
    if any(lo_left[-k:] == lo_right[:k] for k in range(MIN_BASE_LETTERS, longest + 1)):
        return True
    return not (left.isalpha() and right.isalpha())


def join_pair(left: str, right: str) -> str:
    """Join two halves of a word split at a line-end hyphen."""
    if _hyphen_belongs_to_word(left, right):
        return f"{left}-{right}"
    return left + right


def join_across(a: str, b: str) -> str:
    """Join block text `a` (ending in a hyphen) with the following block text `b`."""
    tail, head = _TRAILING_WORD.search(a), _LEADING_WORD.match(b)
    if tail is None or head is None:
        return f"{a.rstrip()} {b.lstrip()}"
    joined = join_pair(tail.group(1), head.group(1))
    return a[: tail.start()] + joined + b[head.end() :]


def _rejoin(text: str, joins: list[str]) -> str:
    def replace(match: re.Match[str]) -> str:
        joined = join_pair(match.group(1), match.group(2))
        joins.append(joined)
        return joined

    return _IN_BLOCK.sub(replace, text)


def apply(doc: Document, opts: ConvertOptions) -> Document:
    for block in doc.blocks:
        joins: list[str] = []
        if block.type in _TARGET_TYPES:
            block.text = _rejoin(block.text, joins)
        if block.table is not None:
            for cell in block.table.cells:
                cell.text = _rejoin(cell.text, joins)
        if joins:
            note(block, RULE_ID)
            block.meta.setdefault("hyphen_joins", []).extend(joins)
    return doc
