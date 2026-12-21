# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Chunk roles from heading keywords (SPEC §8.2a, task 6.2).

`ROLE_KEYWORDS` is the single place to add keywords. `detect_role(heading_text)` matches a
heading against it (D-017):

- a leading label is ignored: `5.`, `5`, `6.1`, a Roman numeral (`V.`) or a single letter (`E.`);
- case, repeated spaces and trailing `:`/`.` are ignored;
- the remaining text must equal a keyword, so `Tinjauan Pustaka` stays `body`;
- an appendix may also carry its own label: `Lampiran A`, `Appendix 2: Questionnaire`.

Any heading that matches nothing is `body`. `front_matter` is assigned by position, not by
keyword.

`assign_roles(doc)` writes the role of every block to `block.meta["role"]` (task 6.3, D-018):

- blocks before the first heading are `front_matter` (the `title` is not a heading);
- a heading with no open heading above it (a top-level heading in `section_path`) opens a
  role from its keywords; every later block takes that role until the next top-level heading;
- a nested heading inherits the top-level role even if it is a keyword itself (SPEC §8.2a);
- a heading without a level counts as level 2, the level the `headings` rule gives sections.
"""

from __future__ import annotations

import re

from caecilia_scribe.models import ChunkRole, Document

ROLE_KEYWORDS: dict[ChunkRole, frozenset[str]] = {
    "abstract": frozenset({"abstrak", "abstract", "intisari"}),
    "acknowledgment": frozenset(
        {
            "ucapan terima kasih",
            "acknowledgment",
            "acknowledgments",
            "acknowledgement",
            "acknowledgements",
        }
    ),
    "references": frozenset({"daftar pustaka", "referensi", "references", "bibliography"}),
    "appendix": frozenset({"lampiran", "lampiran-lampiran", "appendix", "appendices"}),
}

DEFAULT_HEADING_LEVEL = 2

_LABEL_PREFIX = re.compile(r"^(?:\d+(?:\.\d+)*\.?|[IVXLCDM]+\.|[A-Z]\.)\s+")
# "Lampiran A", "Appendix 2: ..." — an appendix with its own letter or number label.
_APPENDIX_LABEL = re.compile(r"^(?:lampiran|appendix)\s+(?:[a-z]|\d+)(?:[.:)\s]|$)")


def _section_name(text: str) -> str:
    name = _LABEL_PREFIX.sub("", text.strip(), count=1)
    return " ".join(name.split()).casefold().rstrip(":. ")


def detect_role(heading_text: str) -> ChunkRole:
    """Return the role a heading opens: a keyword role, or `body`."""
    name = _section_name(heading_text)
    for role, keywords in ROLE_KEYWORDS.items():
        if name in keywords:
            return role
    if _APPENDIX_LABEL.match(name):
        return "appendix"
    return "body"


def assign_roles(doc: Document) -> None:
    """Write each block's role to `block.meta["role"]`, in place (SPEC §8.2a)."""
    open_levels: list[int] = []  # levels of the headings in the current section_path
    role: ChunkRole = "front_matter"
    for block in doc.blocks:
        if block.type == "heading":
            level = block.level if block.level is not None else DEFAULT_HEADING_LEVEL
            while open_levels and open_levels[-1] >= level:
                open_levels.pop()
            if not open_levels:
                role = detect_role(block.text)
            open_levels.append(level)
        block.meta["role"] = role
