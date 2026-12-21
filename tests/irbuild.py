# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Small builders for hand-made IR in unit tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from caecilia_scribe.models import BBox, Block, Document

IR_DIR = Path(__file__).parent / "fixtures" / "ir"


def load_ir(name: str) -> Document:
    return Document.model_validate_json((IR_DIR / f"{name}.json").read_text(encoding="utf-8"))


def box(x0: float, y0: float, x1: float, y1: float) -> BBox:
    return BBox(x0=x0, y0=y0, x1=x1, y1=y1)


def make_doc(*specs: dict[str, Any], page_count: int | None = None) -> Document:
    """Build a Document from block specs; ids are assigned b0001, b0002, ..."""
    blocks = [Block(id=f"b{i:04d}", **{"page": 1, **spec}) for i, spec in enumerate(specs, 1)]
    pages = page_count or max((b.page_end or b.page for b in blocks), default=1)
    return Document(source_name="t.pdf", source_sha256="0" * 64, page_count=pages, blocks=blocks)


def para(text: str, **kw: Any) -> dict[str, Any]:
    return {"type": "paragraph", "text": text, **kw}


def heading(text: str, level: int | None = 1, **kw: Any) -> dict[str, Any]:
    return {"type": "heading", "text": text, "level": level, **kw}


def texts(doc: Document) -> list[str]:
    return [b.text for b in doc.blocks]
