# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Re-parse rendered Markdown with markdown-it-py and compare its structure with the IR."""

from __future__ import annotations

import re
from collections import Counter

from markdown_it import MarkdownIt

from caecilia_scribe.models import Document

_PARSER = MarkdownIt("commonmark").enable("table")
# YAML front matter is not Markdown; tools strip it before parsing, as we do here.
_FRONT_MATTER = re.compile(r"\A---\n(?:[a-z_]+: .*\n)+---\n(?:\n|\Z)")


def split_front_matter(markdown: str) -> tuple[str, str]:
    match = _FRONT_MATTER.match(markdown)
    return (match.group(0), markdown[match.end() :]) if match else ("", markdown)


def structure(markdown: str) -> Counter[str]:
    tokens = _PARSER.parse(split_front_matter(markdown)[1])
    counts: Counter[str] = Counter()
    for token in tokens:
        if token.type in ("heading_open", "table_open", "fence", "html_block"):
            counts[token.type] += 1
        if token.type == "inline":
            counts["image"] += sum(1 for child in token.children or [] if child.type == "image")
    return counts


def expected_structure(doc: Document, *, page_markers: bool = False) -> Counter[str]:
    types = Counter(b.type for b in doc.blocks)
    footnotes = types["footnote"] > 0
    pages = len({b.page for b in doc.blocks if b.type != "footnote"}) if page_markers else 0
    return Counter(
        {
            "heading_open": types["title"] + types["heading"] + (1 if footnotes else 0),
            "table_open": sum(
                1 for b in doc.blocks if b.type == "table" and b.table and b.table.n_rows
            ),
            "fence": types["code"],
            "html_block": types["formula"] + pages,
            "image": types["figure"],
        }
    )


def assert_round_trip(markdown: str, doc: Document, *, page_markers: bool = False) -> None:
    got = structure(markdown)
    want = expected_structure(doc, page_markers=page_markers)
    assert {k: got[k] for k in want} == dict(want)
