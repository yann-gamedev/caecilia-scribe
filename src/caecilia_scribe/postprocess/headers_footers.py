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

Addition approved by the owner (D-035): the journal masthead on page 1 is removed. Logos are
small figures (at most `LOGO_MAX_WIDTH` x `LOGO_MAX_HEIGHT`) whose bottom edge lies in the top
`MASTHEAD_ZONE` of page 1. Every page-1 block lying entirely within their vertical band,
widened by `BAND_TOLERANCE`, is masthead and is removed together with the logos (real-002:
journal name, subtitle and URL between two logos, which Docling labels as a heading and so
became the document title). Nothing is removed unless a `heading` or `title` starts below the
band, so a title that sits beside a logo is never lost. These blocks do not count towards the
warning of step 3.

Addition approved by the owner (D-038): running headers and footers that Docling mislabels on
some pages are removed wherever they sit on the page. The evidence is a *furniture line*: the
height at which the parser labelled a `page_header` (or `page_footer`) on any page. A
`paragraph`, `heading` or `list_item` on such a line (both edges within `LINE_TOLERANCE`) is
removed when nothing but furniture lies above it (below it, for a footer) and its normalized
text sits on that line on at least a third of the pages and on at least 3 pages. Labelled
copies count as repetitions. A third rather than a half, because odd and even pages often carry
different headers (real-006). Without a labelled header on the same line nothing is removed, so
a workbook whose pages all start with "Latihan n" keeps its headings. These blocks count
towards the warning of step 3.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict

from caecilia_scribe.models import BBox, Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import FURNITURE_TYPES

RULE_ID = "headers_footers"

TOP_ZONE = 0.08
BOTTOM_ZONE = 0.92
MIN_PAGES = 3
MIN_PAGE_RATIO = 0.5
WARN_RATIO = 0.30
MASTHEAD_ZONE = 0.30
LOGO_MAX_WIDTH = 0.25
LOGO_MAX_HEIGHT = 0.15
BAND_TOLERANCE = 0.02
LINE_TOLERANCE = 0.01
LINE_PAGE_RATIO = 1 / 3
LINE_TYPES = frozenset({"paragraph", "heading", "list_item"})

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


def _is_logo(block: Block) -> bool:
    box = block.bbox
    return (
        block.type == "figure"
        and block.page == 1
        and box is not None
        and box.y1 <= MASTHEAD_ZONE
        and box.x1 - box.x0 <= LOGO_MAX_WIDTH
        and box.y1 - box.y0 <= LOGO_MAX_HEIGHT
    )


def masthead_ids(doc: Document) -> set[str]:
    """Ids of the page-1 logos and the blocks within their vertical band (D-035)."""
    logos = [b for b in doc.blocks if _is_logo(b)]
    if not logos:
        return set()
    top = min(b.bbox.y0 for b in logos if b.bbox) - BAND_TOLERANCE
    bottom = max(b.bbox.y1 for b in logos if b.bbox) + BAND_TOLERANCE
    page1 = [b for b in doc.blocks if b.page == 1 and b.bbox is not None]
    if not any(
        b.type in ("heading", "title") and b.bbox is not None and b.bbox.y0 > bottom for b in page1
    ):
        return set()
    return {b.id for b in page1 if b.bbox is not None and b.bbox.y0 >= top and b.bbox.y1 <= bottom}


def _same_line(a: BBox, b: BBox) -> bool:
    return abs(a.y0 - b.y0) <= LINE_TOLERANCE and abs(a.y1 - b.y1) <= LINE_TOLERANCE


def _is_outermost(block: Block, content: list[Block], label: str) -> bool:
    """No content block of the same page lies above ``block`` (below it, for a footer)."""
    box = block.bbox
    others = [b.bbox for b in content if b.page == block.page and b.id != block.id and b.bbox]
    if box is None:
        return False
    if label == "page_header":
        return all(other.y1 > box.y0 for other in others)
    return all(other.y0 < box.y1 for other in others)


def mislabelled_ids(doc: Document) -> set[str]:
    """Ids of running headers/footers the parser labelled as content on some pages (D-038)."""
    content = [b for b in doc.blocks if b.type not in FURNITURE_TYPES]
    threshold = max(MIN_PAGES, math.ceil(LINE_PAGE_RATIO * doc.page_count))
    found: set[str] = set()
    for label in ("page_header", "page_footer"):
        labelled = [b for b in doc.blocks if b.type == label and b.bbox is not None]
        candidates = [
            b
            for b in content
            if b.type in LINE_TYPES
            and b.bbox is not None
            and any(_same_line(b.bbox, known.bbox) for known in labelled if known.bbox)
            and _is_outermost(b, content, label)
        ]
        for block in candidates:
            key = normalize_key(block.text)
            pages = {
                b.page
                for b in labelled + candidates
                if block.bbox
                and b.bbox
                and _same_line(b.bbox, block.bbox)
                and normalize_key(b.text) == key
            }
            if len(pages) >= threshold:
                found.add(block.id)
    return found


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
    } | mislabelled_ids(doc)
    masthead = masthead_ids(doc)
    doc.blocks = [
        b
        for b in doc.blocks
        if b.type not in FURNITURE_TYPES and b.id not in heuristic and b.id not in masthead
    ]
    if total and len(heuristic) / total > WARN_RATIO:
        doc.warnings.append(
            f"Aturan headers_footers membuang {len(heuristic)} dari {total} blok (lebih dari "
            "30%). Periksa apakah ada isi yang ikut terbuang."
        )
    return doc
