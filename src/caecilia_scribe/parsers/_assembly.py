# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Backend-independent helpers used while building the IR from a parser's output.

Nothing here imports Docling, so these functions are unit-tested without loading models.
"""

from __future__ import annotations

from collections.abc import Iterable

from caecilia_scribe.models import BBox, Block

SOFT_HYPHEN = "\u00ad"
DASHES = "\u2013\u2014"  # en dash, em dash

# SPEC §5.3: fewer characters than this per page on average suggests a scanned PDF.
SCAN_CHARS_PER_PAGE = 50
SCAN_WARNING = "PDF tampaknya hasil scan; OCR belum didukung."

# Block types whose text counts as real page content for scan detection.
_CONTENT_TYPES = {"title", "heading", "paragraph", "list_item", "caption", "footnote", "code"}


def join_lines(lines: list[str]) -> str:
    """Join the text lines of one layout region without losing hyphenation information.

    - A line ending in a soft hyphen (U+00AD) is a typesetter's word break: the halves are
      closed up and the soft hyphen is dropped.
    - A line ending in a hyphen attached to a word ("buku-" / "buku", "pengem-" / "bangan") is
      kept as ``"-\\n"``. Whether the hyphen belongs to the word (Indonesian reduplication) is
      decided later by the ``hyphenation`` postprocess rule (SPEC §6.3), not by the parser.
    - A line ending in an en or em dash attached to the text ("45–" / "58.") is closed up
      without a space; a dash with a space before it stays spaced.
    - Every other line break becomes a single space.
    """
    if not lines:
        return ""
    parts: list[str] = []
    for current, following in zip(lines, lines[1:]):
        if current.endswith(SOFT_HYPHEN):
            parts.append(current[:-1])
        elif _ends_with_attached_hyphen(current) and following.strip():
            parts.append(current + "\n")
        elif _ends_with_attached_dash(current):
            parts.append(current)
        else:
            parts.append(current + " ")
    parts.append(lines[-1])
    return "".join(parts).strip()


def _ends_with_attached_hyphen(line: str) -> bool:
    return len(line) > 1 and line.endswith("-") and line[-2].isalnum()


def _ends_with_attached_dash(line: str) -> bool:
    return len(line) > 1 and line[-1] in DASHES and not line[-2].isspace()


def normalize_bbox(
    left: float,
    top: float,
    right: float,
    bottom: float,
    *,
    page_width: float,
    page_height: float,
    origin_bottom_left: bool,
) -> BBox:
    """Convert a page-space box to the IR convention: 0..1 of the page size, y0 = top edge.

    PDF coordinates usually start at the bottom-left corner (y grows upwards); in that case
    ``top`` is the larger y value and is flipped against the page height.
    """
    if page_width <= 0 or page_height <= 0:
        raise ValueError("page size must be positive")
    if origin_bottom_left:
        y_top, y_bottom = page_height - top, page_height - bottom
    else:
        y_top, y_bottom = top, bottom
    x0, x1 = sorted((left / page_width, right / page_width))
    y0, y1 = sorted((y_top / page_height, y_bottom / page_height))
    return BBox(x0=_unit(x0), y0=_unit(y0), x1=_unit(x1), y1=_unit(y1))


def _unit(value: float) -> float:
    # Rounded so the IR JSON is stable and readable; 1e-6 of a page is far below one point.
    return round(min(1.0, max(0.0, value)), 6)


def looks_scanned(blocks: Iterable[Block], page_count: int) -> bool:
    """True when the average extracted text per page is below SPEC's scan threshold."""
    if page_count <= 0:
        return False
    chars = sum(len(b.text.strip()) for b in blocks if b.type in _CONTENT_TYPES)
    return chars / page_count < SCAN_CHARS_PER_PAGE


def list_item_text(text: str, marker: str, enumerated: bool) -> str:
    """Keep an enumeration marker ("1.", "a.") in the text so the renderer can preserve it.

    Bullet markers are dropped: the renderer writes its own "- " (SPEC §7).
    """
    text = text.strip()
    marker = marker.strip()
    if enumerated and marker and not text.startswith(marker):
        return f"{marker} {text}"
    return text
