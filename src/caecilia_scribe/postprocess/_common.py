# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for postprocess rules."""

from __future__ import annotations

from caecilia_scribe.models import Block

# Block types whose content lives in `text` (everything except tables and figures).
TEXT_TYPES = frozenset(
    {
        "title",
        "heading",
        "paragraph",
        "list_item",
        "caption",
        "formula",
        "code",
        "footnote",
        "page_header",
        "page_footer",
        "page_number",
    }
)

# Page furniture that SPEC §6.2 removes; other rules look past it.
FURNITURE_TYPES = frozenset({"page_header", "page_footer", "page_number"})


def note(block: Block, rule_id: str) -> None:
    """Record in `block.meta["rules"]` that `rule_id` changed this block (SPEC §6)."""
    rules = block.meta.setdefault("rules", [])
    if rule_id not in rules:
        rules.append(rule_id)
