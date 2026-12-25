# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Build the interactive demo of the project page from a real conversion (D-040).

Converts the synthetic document ``syn-002``, renders its first page to ``site/syn-002.webp`` and
rewrites the part of ``site/index.html`` between the ``demo`` markers: one button per block on
the page image, and the Markdown piece each block became. Nothing in the demo is typed by hand,
so it always shows what Scribe really does. Same input, same HTML.

Usage::

    uv run python site/build_demo.py
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

import pypdfium2 as pdfium

from caecilia_scribe.models import Block, ConvertOptions, Document
from caecilia_scribe.parsers.base import get_backend
from caecilia_scribe.postprocess._common import FURNITURE_TYPES
from caecilia_scribe.postprocess.pipeline import run_pipeline
from caecilia_scribe.render.markdown import render_pieces

SITE = Path(__file__).resolve().parent
PDF = SITE.parent / "bench" / "datasets" / "synthetic" / "pdf" / "syn-002.pdf"
SELECTED = "b0006"  # the abstract: shows both a joined word and a kept reduplication
BROKEN_WORD = re.compile("[\u00ad\ufffe\x02]|-\r?\n")


def note(raw: Block, out: Block | None, printed: str) -> str:
    """What happened to a block, in one sentence for the reader."""
    if out is None:
        return "Teks ini berulang di setiap halaman, jadi dibuang."
    if out.type == "title":
        return "Dikenali sebagai judul artikel, ditulis dengan #."
    if out.type == "heading":
        marks = "#" * (out.level or 2)
        return f"Heading, ditulis dengan {marks} sesuai tingkatnya."
    if out.type == "table":
        return "Tabel ditulis sebagai tabel Markdown."
    if out.type == "caption":
        return "Keterangan tabel tetap menempel pada tabelnya."
    if out.page_end and out.page_end > out.page:
        return "Paragraf ini berlanjut di halaman 2. Kedua potongannya disambung."
    if BROKEN_WORD.search(printed):
        return "Kata yang terpenggal di ujung baris sudah disambung."
    return "Paragraf disalin utuh."


def build(doc: Document, page: pdfium.PdfPage) -> tuple[str, str]:
    """The HTML of the page buttons and of the Markdown pieces."""
    processed = run_pipeline(doc, ConvertOptions())
    final = {b.id: b for b in processed.blocks}
    width, height = page.get_size()
    text = page.get_textpage()
    spots = []
    for raw in (b for b in doc.blocks if b.page == 1 and b.bbox):
        box = raw.bbox
        printed = text.get_text_bounded(
            box.x0 * width, (1 - box.y1) * height, box.x1 * width, (1 - box.y0) * height
        )
        out = final.get(raw.id)
        label = raw.text[:60] or "Tabel"
        css = "spot gone" if raw.type in FURNITURE_TYPES else "spot"
        spots.append(
            f'<button type="button" class="{css}" data-id="{raw.id}" '
            f'aria-pressed="{"true" if raw.id == SELECTED else "false"}" '
            f'data-note="{escape(note(raw, out, printed))}" '
            f'aria-label="{escape(label)}" style="left:{box.x0:.2%};top:{box.y0:.2%};'
            f'width:{box.x1 - box.x0:.2%};height:{box.y1 - box.y0:.2%}"></button>'
        )
    pieces = []
    for piece in render_pieces(processed):
        ids = [b.id for b in piece.blocks if b.page == 1]
        if ids:
            css = "piece on" if SELECTED in ids else "piece"
            pieces.append(
                f'<p class="{css}" data-ids="{" ".join(ids)}">{escape(piece.markdown)}</p>'
            )
    return "\n".join(spots) + "\n", "\n".join(pieces) + "\n"


def main() -> None:
    doc = get_backend("docling").parse(PDF, ConvertOptions())
    page = pdfium.PdfDocument(PDF)[0]
    page.render(scale=2.2).to_pil().convert("L").save(SITE / "syn-002.webp", quality=80, method=6)
    html = (SITE / "index.html").read_text(encoding="utf-8")
    for name, content in zip(("spots", "pieces"), build(doc, page), strict=True):
        pattern = re.compile(rf"(<!-- demo:{name} -->\n).*?(<!-- /demo:{name} -->)", re.S)
        html, count = pattern.subn(lambda m, c=content: m[1] + c + m[2], html)
        if count != 1:
            raise SystemExit(f"Penanda demo:{name} tidak ditemukan di index.html")
    (SITE / "index.html").write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
