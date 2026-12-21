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

Additions approved by the owner (D-012):

- If the document has no `title`, the first heading on page 1 becomes the title, provided it
  is a plain heading (not numbered, Roman, letter or keyword) and no such structural heading
  precedes it. Docling does not label titles reliably.
- ``Lampiran A``/``Appendix 2`` headings sit one level below the nearest ``LAMPIRAN`` or
  ``APPENDIX`` heading.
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
_APPENDIX_PARENT = frozenset({"lampiran", "appendix", "appendices", "lampiran-lampiran"})
_APPENDIX_CHILD = re.compile(r"^(?:lampiran|appendix)\s+(?:[A-Z]|\d+)\b", re.IGNORECASE)
# Single letters that read as Roman numerals when they do not continue a letter sequence.
_ROMAN_LETTERS = frozenset("IVX")


def numbered_level(text: str) -> int | None:
    match = _NUMBERED.match(text)
    return len(match.group(1).split(".")) + 1 if match else None


def keyword_level(text: str) -> int | None:
    return SECTION_LEVEL if _section_name(text) in SECTION_KEYWORDS else None


def _section_name(text: str) -> str:
    return " ".join(_LABEL_PREFIX.sub("", text.strip()).rstrip(" .:").lower().split())


def _is_structural(text: str) -> bool:
    text = text.strip()
    return bool(
        numbered_level(text) or _ROMAN.match(text) or _LETTER.match(text) or keyword_level(text)
    )


def _pick_title(blocks: list[Block]) -> Block | None:
    titles = [b for b in blocks if b.type == "title"]
    on_first_page = [b for b in titles if b.page == 1]
    if titles:
        return (on_first_page or titles)[0]
    for block in blocks:
        if block.type != "heading":
            continue
        if block.page == 1 and not _is_structural(block.text):
            return block
        return None
    return None


def _set(block: Block, *, type_: str, level: int) -> None:
    if block.type != type_ or block.level != level:
        block.type = type_  # type: ignore[assignment]
        block.level = level
        note(block, RULE_ID)


def apply(doc: Document, opts: ConvertOptions) -> Document:
    title = _pick_title(doc.blocks)
    if title is not None:
        doc.title = " ".join(title.text.split())
    last_level = TITLE_LEVEL
    parent_level = TITLE_LEVEL  # level of the last non-letter heading
    last_letter: str | None = None
    appendix_level: int | None = None  # level of the nearest LAMPIRAN/APPENDIX heading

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
        if level is None and appendix_level is not None and _APPENDIX_CHILD.match(text):
            level = appendix_level + 1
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
        if _section_name(text) in _APPENDIX_PARENT:
            appendix_level = level
        elif level <= SECTION_LEVEL and not _APPENDIX_CHILD.match(text):
            appendix_level = None
        if is_letter:
            last_letter = label
        else:
            parent_level = level
            last_letter = None
    return doc
