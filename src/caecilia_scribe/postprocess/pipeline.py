# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Run the postprocess rules over the IR in SPEC §6 order.

Three rules go beyond SPEC §6: `caption_merge` (D-033), `table_merge` (D-013) and
`float_order` (D-015).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.models import ConvertOptions, Document
from caecilia_scribe.postprocess import (
    caption_merge,
    float_order,
    headers_footers,
    headings,
    hyphenation,
    paragraph_merge,
    table_merge,
    unicode_norm,
)

Rule = Callable[[Document, ConvertOptions], Document]

RULES: list[tuple[str, Rule]] = [
    (unicode_norm.RULE_ID, unicode_norm.apply),
    (headers_footers.RULE_ID, headers_footers.apply),
    (caption_merge.RULE_ID, caption_merge.apply),
    (table_merge.RULE_ID, table_merge.apply),
    (float_order.RULE_ID, float_order.apply),
    (hyphenation.RULE_ID, hyphenation.apply),
    (paragraph_merge.RULE_ID, paragraph_merge.apply),
    (headings.RULE_ID, headings.apply),
]
RULE_IDS: tuple[str, ...] = tuple(rule_id for rule_id, _ in RULES)


def validate_rule_ids(rule_ids: Iterable[str]) -> None:
    """Raise `InvalidInputError` if any id is not a known rule."""
    unknown = sorted(set(rule_ids) - set(RULE_IDS))
    if unknown:
        raise InvalidInputError(
            f"Aturan pascaproses tidak dikenal: {', '.join(unknown)}. "
            f"Aturan yang tersedia: {', '.join(RULE_IDS)}."
        )


def run_pipeline(doc: Document, opts: ConvertOptions) -> Document:
    """Apply every enabled rule in order.

    Rules may modify the document they receive; they get a deep copy, so the caller's
    document is never modified.
    """
    validate_rule_ids(opts.disabled_rules)
    disabled = set(opts.disabled_rules)
    result = doc.model_copy(deep=True)
    for rule_id, rule in RULES:
        if rule_id not in disabled:
            result = rule(result, opts)
    return result
