# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `headers_footers` (SPEC §6.2): remove running headers, footers and page numbers.

1. Blocks typed `page_header`, `page_footer` or `page_number` are removed.
2. `paragraph` blocks in the top zone (bbox.y1 < 0.08) or bottom zone (bbox.y0 > 0.92) are
   removed when their normalized text (lowercase, each run of digits -> "#", spaces collapsed)
   appears on at least half of the pages and on at least 3 pages, or when they look like a
   page number ("3", "Halaman 3", "- 3 -", "3 | Jurnal ..."), or hold no letter or digit at
   all (leftovers such as the "·" Docling splits off a "- 3 -" footer, D-011).
3. A warning is added when the zone heuristic of step 2 removed more than 30% of all blocks.
   Blocks the parser already labelled as furniture do not count (D-012), so short documents
   with real headers and footers do not raise a false alarm.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict

from caecilia_scribe.models import Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import FURNITURE_TYPES

RULE_ID = "headers_footers"

TOP_ZONE = 0.08
BOTTOM_ZONE = 0.92
MIN_PAGES = 3
MIN_PAGE_RATIO = 0.5
WARN_RATIO = 0.30

_DIGITS = re.compile(r"\d+")
_SPACES = re.compile(r"\s+")
_SEP = r"[|·•]"
_PAGE_NUMBER_PATTERNS = [
    re.compile(p)
    for p in (
        r"\d+",
        r"(halaman|hal\.?|hlm\.?|page|p\.)\s*\d+(\s*(dari|of|/)\s*\d+)?",
        r"[-–—]\s*\d+\s*[-–—]",
        rf"\d+\s*{_SEP}\s*\S.*",
        rf".*\S\s*{_SEP}\s*\d+",
        r"\d+\s*/\s*\d+",
    )
]


def normalize_key(text: str) -> str:
    """Text key used to spot repetition across pages, independent of the page number."""
    return _SPACES.sub(" ", _DIGITS.sub("#", text.lower())).strip()


def is_page_number(text: str) -> bool:
    candidate = _SPACES.sub(" ", text.strip().lower())
    return any(p.fullmatch(candidate) for p in _PAGE_NUMBER_PATTERNS)


def _is_furniture_text(text: str) -> bool:
    return is_page_number(text) or not any(ch.isalnum() for ch in text)


def _in_zone(block: Block) -> bool:
    box = block.bbox
    return box is not None and (box.y1 < TOP_ZONE or box.y0 > BOTTOM_ZONE)


def apply(doc: Document, opts: ConvertOptions) -> Document:
    total = len(doc.blocks)
    zone_blocks = [b for b in doc.blocks if b.type == "paragraph" and _in_zone(b)]

    pages_by_key: dict[str, set[int]] = defaultdict(set)
    for block in zone_blocks:
        pages_by_key[normalize_key(block.text)].add(block.page)
    threshold = max(MIN_PAGES, math.ceil(MIN_PAGE_RATIO * doc.page_count))
    repeated = {key for key, pages in pages_by_key.items() if len(pages) >= threshold}

    heuristic = {
        b.id for b in zone_blocks if normalize_key(b.text) in repeated or _is_furniture_text(b.text)
    }
    doc.blocks = [b for b in doc.blocks if b.type not in FURNITURE_TYPES and b.id not in heuristic]
    if total and len(heuristic) / total > WARN_RATIO:
        doc.warnings.append(
            f"Aturan headers_footers membuang {len(heuristic)} dari {total} blok (lebih dari "
            "30%). Periksa apakah ada isi yang ikut terbuang."
        )
    return doc
