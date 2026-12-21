# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Docling parser backend: PDF -> IR `Document` (SPEC §5.2, §5.3).

This is the only module in the package that imports Docling (AGENTS.md §3.2). API names were
checked against the pinned Docling 2.159.1 (see docs/DECISIONS.md, D-007).
"""

from __future__ import annotations

import hashlib
import threading
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from docling.datamodel.backend_options import PdfBackendOptions
from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.document import ConversionResult
from docling.datamodel.pipeline_options import PdfPipelineOptions, TableStructureOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.models.stages.page_assemble.page_assemble_model import (
    PageAssembleModel,
    PageAssembleOptions,
)
from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
from docling.utils.text_normalization import normalize_extracted_text
from docling_core.types.doc import (
    CodeItem,
    ContentLayer,
    DocItem,
    DoclingDocument,
    FormulaItem,
    ListItem,
    PictureItem,
    SectionHeaderItem,
    TableItem,
    TextItem,
)

from caecilia_scribe.errors import EncryptedPdfError, InvalidInputError, ParseError
from caecilia_scribe.models import (
    BBox,
    Block,
    BlockType,
    ConvertOptions,
    Document,
    TableCell,
    TableData,
)
from caecilia_scribe.parsers._assembly import (
    SCAN_WARNING,
    join_lines,
    list_item_text,
    looks_scanned,
)
from caecilia_scribe.parsers._assembly import normalize_bbox as _normalize_bbox

# Docling label -> IR block type (SPEC §5.2). Anything else becomes "paragraph".
_LABEL_TO_TYPE: dict[str, BlockType] = {
    "title": "title",
    "section_header": "heading",
    "text": "paragraph",
    "paragraph": "paragraph",
    "list_item": "list_item",
    "table": "table",
    "picture": "figure",
    "chart": "figure",
    "caption": "caption",
    "formula": "formula",
    "code": "code",
    "footnote": "footnote",
    "page_header": "page_header",
    "page_footer": "page_footer",
}

PARTIAL_WARNING = "Sebagian halaman PDF gagal diproses; hasil konversi mungkin tidak lengkap."


# --- Docling pipeline ----------------------------------------------------------


class _ScribePageAssembleModel(PageAssembleModel):
    """Page assembly that keeps line-end hyphens visible for the postprocess rules.

    Docling's own ``sanitize_text`` drops a hyphen at the end of a line and closes up the word,
    which turns broken Indonesian reduplication ("buku-" / "buku") into "bukubuku" before
    Scribe can see it (D-007). Only the line joining differs; character normalization is
    Docling's.
    """

    def sanitize_text(self, lines: list[str]) -> str:
        return normalize_extracted_text(join_lines(list(lines))).strip()


class _ScribePdfPipeline(StandardPdfPipeline):
    def _init_models(self) -> None:
        super()._init_models()
        self.assemble_model = _ScribePageAssembleModel(options=PageAssembleOptions())


def _pipeline_options() -> PdfPipelineOptions:
    # OCR off, table structure on, every enrichment off (SPEC §5.2). Enrichment defaults are
    # already False in 2.159.1; they are set explicitly so a version bump cannot turn them on.
    return PdfPipelineOptions(
        do_ocr=False,
        do_table_structure=True,
        table_structure_options=TableStructureOptions(do_cell_matching=True),
        do_code_enrichment=False,
        do_formula_enrichment=False,
        do_picture_classification=False,
        do_picture_description=False,
        do_chart_extraction=False,
        generate_page_images=False,
        generate_picture_images=False,
    )


_LOCK = threading.Lock()
_CONVERTERS: dict[str, DocumentConverter] = {}


def _get_converter(kind: str) -> DocumentConverter:
    """Lazily build one converter per kind and reuse it; model loading is expensive."""
    with _LOCK:
        converter = _CONVERTERS.get(kind)
        if converter is None:
            option = PdfFormatOption(pipeline_options=_pipeline_options())
            if kind == "scribe":
                # Keep dashes and minus signs as the PDF encodes them (docling-parse would
                # flatten every variant to "-"); unicode_norm does the normalization we want.
                option = PdfFormatOption(
                    pipeline_cls=_ScribePdfPipeline,
                    pipeline_options=_pipeline_options(),
                    backend_options=PdfBackendOptions(do_char_normalization=False),
                )
            converter = DocumentConverter(format_options={InputFormat.PDF: option})
            _CONVERTERS[kind] = converter
        return converter


# --- Backend -------------------------------------------------------------------


class DoclingBackend:
    """`ParserBackend` implementation on top of Docling."""

    name = "docling"

    def parse(self, path: Path, options: ConvertOptions) -> Document:
        result = _run(_get_converter("scribe"), path, options)
        doc = result.document
        blocks = _blocks_from_docling(doc)
        page_count = result.input.page_count or len(doc.pages)

        warnings: list[str] = []
        if result.status == ConversionStatus.PARTIAL_SUCCESS:
            warnings.append(PARTIAL_WARNING)
        if looks_scanned(blocks, page_count):
            warnings.append(SCAN_WARNING)

        title = next((b.text for b in blocks if b.type == "title" and b.text), None)
        return Document(
            source_name=path.name,
            source_sha256=_sha256(path),
            page_count=page_count,
            title=title,
            blocks=blocks,
            warnings=warnings,
        )


def export_raw_markdown(path: Path, options: ConvertOptions | None = None) -> str:
    """Docling's own Markdown export with stock text assembly and no Scribe postprocessing.

    Benchmark baseline ``docling_raw`` (SPEC §10.6). Uses the same pipeline options (OCR off).
    """
    result = _run(_get_converter("raw"), path, options or ConvertOptions())
    return result.document.export_to_markdown()


def _run(converter: DocumentConverter, path: Path, options: ConvertOptions) -> ConversionResult:
    try:
        result = converter.convert(path, raises_on_error=False, max_num_pages=options.max_pages)
    except Exception as exc:  # Docling or a model failed unexpectedly
        raise ParseError(f"Gagal membaca PDF: {path.name} ({exc.__class__.__name__}).") from exc

    if result.status in (ConversionStatus.SUCCESS, ConversionStatus.PARTIAL_SUCCESS):
        return result

    page_count = result.input.page_count or 0
    if page_count > options.max_pages:
        raise InvalidInputError(
            f"PDF terlalu panjang: {page_count} halaman (batas {options.max_pages}). "
            "Naikkan batas dengan --max-pages."
        )
    messages = " ".join(err.error_message for err in result.errors).lower()
    if "encrypted" in messages or "password" in messages:
        raise EncryptedPdfError(
            f"PDF terenkripsi atau dilindungi kata sandi dan tidak bisa dibuka: {path.name}"
        )
    raise ParseError(f"PDF rusak atau tidak bisa dibaca: {path.name}")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# --- Mapping Docling items -> IR blocks ----------------------------------------------


def _blocks_from_docling(doc: DoclingDocument) -> list[Block]:
    """Map items in reading order; page headers/footers are slotted in at their page edges."""
    blocks: list[Block] = []
    ref_to_id: dict[str, str] = {}
    headers, footers = _furniture_by_page(doc)
    current_page = 0

    def add(item: DocItem) -> None:
        block_id = f"b{len(blocks) + 1:04d}"
        block = _map_item(doc, item, block_id, ref_to_id)
        if block is not None:
            ref_to_id[item.self_ref] = block_id
            blocks.append(block)

    def advance_to(page: int) -> None:
        nonlocal current_page
        while current_page < page:
            if current_page:
                for item in footers.pop(current_page, []):
                    add(item)
            current_page += 1
            for item in headers.pop(current_page, []):
                add(item)

    for item in _iter_doc_items(doc, {ContentLayer.BODY}):
        advance_to(_first_page(item) or current_page or 1)
        add(item)
    advance_to(max([current_page, *headers, *footers], default=0) + 1)
    return blocks


def _furniture_by_page(doc: DoclingDocument) -> tuple[dict[int, list[DocItem]], ...]:
    headers: dict[int, list[DocItem]] = defaultdict(list)
    footers: dict[int, list[DocItem]] = defaultdict(list)
    for item in _iter_doc_items(doc, {ContentLayer.FURNITURE}):
        page = _first_page(item)
        if page is None:
            continue
        (footers if item.label.value == "page_footer" else headers)[page].append(item)
    return headers, footers


def _iter_doc_items(doc: DoclingDocument, layers: set[ContentLayer]) -> Iterator[DocItem]:
    for item, _level in doc.iterate_items(included_content_layers=layers):
        if isinstance(item, DocItem):
            yield item


def _first_page(item: DocItem) -> int | None:
    return item.prov[0].page_no if item.prov else None


def _map_item(
    doc: DoclingDocument, item: DocItem, block_id: str, ref_to_id: dict[str, str]
) -> Block | None:
    label = item.label.value
    block_type = _LABEL_TO_TYPE.get(label, "paragraph")
    meta: dict[str, Any] = {}
    if label not in _LABEL_TO_TYPE:
        meta["source_label"] = label

    text = item.text if isinstance(item, TextItem) else ""
    level: int | None = None
    table: TableData | None = None

    if isinstance(item, SectionHeaderItem):
        level = item.level
    elif isinstance(item, ListItem):
        text = list_item_text(item.text, item.marker or "", item.enumerated)
        meta["list_marker"] = (item.marker or "").strip()
        meta["enumerated"] = bool(item.enumerated)
    elif isinstance(item, FormulaItem):
        # With formula enrichment off, `text` is empty and the raw extracted text is in `orig`.
        text = item.text or item.orig
    elif isinstance(item, CodeItem):
        language = item.code_language.value if item.code_language else ""
        if language and language != "unknown":
            meta["code_language"] = language
    elif isinstance(item, TableItem):
        table = _map_table(item)
    elif isinstance(item, PictureItem):
        text = ""

    if label == "caption" and item.parent is not None:
        parent_id = ref_to_id.get(item.parent.cref)
        if parent_id is not None:
            meta["caption_of"] = parent_id

    if not item.prov:
        return None  # nothing on the page to anchor the block (should not happen for PDFs)
    first, last = item.prov[0], item.prov[-1]
    return Block(
        id=block_id,
        type=block_type,
        text=text,
        level=level,
        page=first.page_no,
        page_end=last.page_no if last.page_no != first.page_no else None,
        bbox=_bbox(doc, first),
        table=table,
        meta=meta,
    )


def _bbox(doc: DoclingDocument, prov: Any) -> BBox | None:
    page = doc.pages.get(prov.page_no)
    if page is None or page.size is None:
        return None
    box = prov.bbox
    return _normalize_bbox(
        box.l,
        box.t,
        box.r,
        box.b,
        page_width=page.size.width,
        page_height=page.size.height,
        origin_bottom_left=box.coord_origin.value == "BOTTOMLEFT",
    )


def _map_table(item: TableItem) -> TableData:
    data = item.data
    cells = [
        TableCell(
            row=cell.start_row_offset_idx,
            col=cell.start_col_offset_idx,
            row_span=max(1, cell.end_row_offset_idx - cell.start_row_offset_idx),
            col_span=max(1, cell.end_col_offset_idx - cell.start_col_offset_idx),
            text=cell.text.strip(),
            is_header=bool(cell.column_header),
        )
        for cell in data.table_cells
    ]
    cells.sort(key=lambda c: (c.row, c.col))
    return TableData(n_rows=data.num_rows, n_cols=data.num_cols, cells=cells)
