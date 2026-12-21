# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Footnotes as GFM footnotes (D-013).

Docling gives a footnote as one block whose text starts with its number ("1Pengelola ...")
and leaves the reference glued to a word in the body ("daerah1."). Each footnote becomes
``[^label]: text``; on the footnote's page, the first occurrence of its number glued to a
letter in a paragraph or list item is replaced by ``[^label]``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from caecilia_scribe.models import Block

_NUMBERED = re.compile(r"^(\d{1,3})\s*(\S.*)$", re.DOTALL)
_LINKABLE_TYPES = frozenset({"paragraph", "list_item"})
_AFTER_MARKER = r"(?=[\s.,;:!?)\]\"'”’]|$)"


@dataclass(frozen=True)
class Footnote:
    block_id: str
    label: str
    number: str | None
    text: str
    page: int


def collect(blocks: list[Block]) -> list[Footnote]:
    notes: list[Footnote] = []
    used: set[str] = set()
    for block in blocks:
        if block.type != "footnote":
            continue
        match = _NUMBERED.match(block.text.strip())
        number, text = (match.group(1), match.group(2)) if match else (None, block.text.strip())
        base = number or str(len(notes) + 1)
        label, suffix = base, 1
        while label in used:  # per-page numbering repeats numbers
            label = f"{base}-p{block.page}" + (f"-{suffix}" if suffix > 1 else "")
            suffix += 1
        used.add(label)
        notes.append(
            Footnote(
                block_id=block.id,
                label=label,
                number=number,
                text=" ".join(text.split()),
                page=block.page,
            )
        )
    return notes


def link(blocks: list[Block], notes: list[Footnote]) -> dict[str, str]:
    """Body texts with footnote markers inserted, keyed by block id (only changed blocks)."""
    texts: dict[str, str] = {}
    for note in notes:
        if note.number is None:
            continue
        pattern = re.compile(rf"(?<=[^\W\d_]){note.number}{_AFTER_MARKER}")
        for block in blocks:
            if block.type not in _LINKABLE_TYPES:
                continue
            if not block.page <= note.page <= (block.page_end or block.page):
                continue
            current = texts.get(block.id, block.text)
            updated, count = pattern.subn(f"[^{note.label}]", current, count=1)
            if count:
                texts[block.id] = updated
                break
    return texts
