# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `headings` (SPEC §6.5): make heading levels consistent.

Level 1 belongs to the single `title`; section headings start at level 2. For each heading,
in order of precedence:

1. numbered (``2.``, ``2.1``, ``2.1.1``) -> number of segments + 1;
2. Roman numeral (``I.``, ``II.``) -> 2;
3. letter (``A.``, ``B.``) -> one level below the last heading that is not a letter heading,
   so siblings ``A.`` and ``B.`` share a level;
4. journal section keyword (`SECTION_KEYWORDS`, optionally numbered) -> 2;
5. otherwise the backend's level shifted by one (backend level 1 -> 2; none -> 2).

The result is then capped at `last_level + 1`, so the outline never skips a level. Heading
text is never changed.
"""

from __future__ import annotations

import re

from caecilia_scribe.models import Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import note

RULE_ID = "headings"

TITLE_LEVEL = 1
SECTION_LEVEL = 2

SECTION_KEYWORDS: frozenset[str] = frozenset(
    {
        "abstrak",
        "abstract",
        "pendahuluan",
        "introduction",
        "tinjauan pustaka",
        "landasan teori",
        "metode",
        "metodologi",
        "metode penelitian",
        "hasil",
        "pembahasan",
        "hasil dan pembahasan",
        "kesimpulan",
        "kesimpulan dan saran",
        "saran",
        "ucapan terima kasih",
        "daftar pustaka",
        "referensi",
        "references",
    }
)

_NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)\.?\s")
_ROMAN = re.compile(r"^([IVXLCDM]+)\.\s")
_LETTER = re.compile(r"^([A-Z])\.\s")
_LABEL_PREFIX = re.compile(r"^(?:\d+(?:\.\d+)*\.?|[IVXLCDM]+\.)\s+")
# Single letters that read as Roman numerals when they do not continue a letter sequence.
_ROMAN_LETTERS = frozenset("IVX")


def numbered_level(text: str) -> int | None:
    match = _NUMBERED.match(text)
    return len(match.group(1).split(".")) + 1 if match else None


def keyword_level(text: str) -> int | None:
    name = _LABEL_PREFIX.sub("", text.strip()).rstrip(" .:").lower()
    return SECTION_LEVEL if " ".join(name.split()) in SECTION_KEYWORDS else None


def _pick_title(blocks: list[Block]) -> Block | None:
    titles = [b for b in blocks if b.type == "title"]
    on_first_page = [b for b in titles if b.page == 1]
    return (on_first_page or titles or [None])[0]


def _set(block: Block, *, type_: str, level: int) -> None:
    if block.type != type_ or block.level != level:
        block.type = type_  # type: ignore[assignment]
        block.level = level
        note(block, RULE_ID)


def apply(doc: Document, opts: ConvertOptions) -> Document:
    title = _pick_title(doc.blocks)
    last_level = TITLE_LEVEL
    parent_level = TITLE_LEVEL  # level of the last non-letter heading
    last_letter: str | None = None

    for block in doc.blocks:
        if block.type not in ("title", "heading"):
            continue
        if block is title:
            _set(block, type_="title", level=TITLE_LEVEL)
            continue

        text = block.text.strip()
        letter = _LETTER.match(text)
        label = letter.group(1) if letter else None
        continues_letters = (
            label is not None and last_letter is not None and ord(label) == ord(last_letter) + 1
        )
        is_letter = label is not None and (label not in _ROMAN_LETTERS or continues_letters)

        level = numbered_level(text)
        if level is None and not is_letter and _ROMAN.match(text):
            level = SECTION_LEVEL
        if level is None and is_letter:
            level = parent_level + 1
        if level is None:
            level = keyword_level(text)
        if level is None:
            level = (block.level or 1) + 1

        level = max(SECTION_LEVEL, min(level, last_level + 1))
        _set(block, type_="heading", level=level)
        last_level = level
        if is_letter:
            last_letter = label
        else:
            parent_level = level
            last_letter = None
    return doc
