# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""End-to-end tests of the Docling backend on the synthetic fixture PDFs (slow: loads models)."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

from caecilia_scribe import ConvertOptions, ConvertResult, convert
from caecilia_scribe.errors import EncryptedPdfError, InvalidInputError, ParseError
from caecilia_scribe.models import Document
from caecilia_scribe.parsers._assembly import SCAN_WARNING
from caecilia_scribe.parsers.base import get_backend
from tests.mdcheck import assert_round_trip
from tests.pdf_bytes import blank_pdf, corrupt_pdf, encrypted_pdf

pytestmark = pytest.mark.slow

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
GT = ROOT / "bench" / "gt"
MULTI_PAGE_PDF = ROOT / "bench" / "datasets" / "synthetic" / "pdf" / "syn-008.pdf"
EXPECTED_PAGES = {"syn-001": 1, "syn-003": 1, "syn-006": 1}


@pytest.fixture(scope="module")
def parsed() -> dict[str, Document]:
    backend = get_backend("docling")
    return {
        name: backend.parse(FIXTURES / f"{name}.pdf", ConvertOptions()) for name in EXPECTED_PAGES
    }


def gt_headings(name: str) -> list[str]:
    text = (GT / f"{name}.md").read_text(encoding="utf-8")
    return [m.group(1).strip() for m in re.finditer(r"^#{2,6} (.+)$", text, flags=re.MULTILINE)]


@pytest.mark.parametrize("name", sorted(EXPECTED_PAGES))
def test_document_metadata(parsed: dict[str, Document], name: str) -> None:
    doc = parsed[name]
    pdf = FIXTURES / f"{name}.pdf"
    assert doc.source_name == pdf.name
    assert doc.source_sha256 == hashlib.sha256(pdf.read_bytes()).hexdigest()
    assert doc.page_count == EXPECTED_PAGES[name]
    assert doc.warnings == []
    assert [b.id for b in doc.blocks] == [f"b{i:04d}" for i in range(1, len(doc.blocks) + 1)]


@pytest.mark.parametrize("name", sorted(EXPECTED_PAGES))
def test_bboxes_are_normalized_top_left(parsed: dict[str, Document], name: str) -> None:
    for block in parsed[name].blocks:
        assert block.bbox is not None
        box = block.bbox
        assert 0.0 <= box.x0 <= box.x1 <= 1.0
        assert 0.0 <= box.y0 <= box.y1 <= 1.0
    footers = [b for b in parsed[name].blocks if b.type == "page_footer"]
    assert footers and all(b.bbox and b.bbox.y0 > 0.9 for b in footers)


@pytest.mark.parametrize("name", sorted(EXPECTED_PAGES))
def test_headings_detected_in_reading_order(parsed: dict[str, Document], name: str) -> None:
    headings = [b.text for b in parsed[name].blocks if b.type in ("heading", "title")]
    expected = gt_headings(name)
    found = [h for h in headings if h in expected]
    assert found == expected  # every GT heading, in GT order


def test_two_column_reading_order_and_running_header(parsed: dict[str, Document]) -> None:
    doc = parsed["syn-003"]
    assert doc.blocks[0].type == "page_header"
    assert doc.blocks[0].bbox is not None and doc.blocks[0].bbox.y1 < 0.08
    assert doc.blocks[-1].type == "page_footer"
    paragraphs = [b for b in doc.blocks if b.type == "paragraph"]
    # Left column (x0 < 0.5) comes entirely before the right column on this one-page layout.
    columns = [b.bbox.x0 >= 0.5 for b in paragraphs if b.bbox and b.page_end is None]
    assert columns == sorted(columns)
    assert any(columns) and not all(columns)


def test_line_end_hyphens_survive_for_postprocess(parsed: dict[str, Document]) -> None:
    text = "\n".join(b.text for b in parsed["syn-003"].blocks)
    assert "buku-\nbuku" in text  # reduplication broken at a line end
    assert "bukubuku" not in text
    assert "\u00ad" not in text  # soft hyphens are closed up by the backend


def test_dashes_are_kept_as_encoded(parsed: dict[str, Document]) -> None:
    text = "\n".join(b.text for b in parsed["syn-003"].blocks)
    assert "77\u201390" in text  # en dash in a page range is not flattened to "-"


def test_tables_are_mapped(parsed: dict[str, Document]) -> None:
    tables = [b for b in parsed["syn-001"].blocks if b.type == "table"]
    assert len(tables) == 1
    table = tables[0].table
    assert table is not None
    assert (table.n_rows, table.n_cols) == (5, 3)
    header = [c.text for c in table.cells if c.is_header]
    assert header == ["Struktur", "Jenis", "Akses Elemen"]

    merged = next(b for b in parsed["syn-006"].blocks if b.type == "table").table
    assert merged is not None
    spans = {(c.text, c.col_span) for c in merged.cells if c.row == 0}
    assert ("Tahun 2025", 2) in spans and ("Tahun 2026", 2) in spans


def test_captions_are_linked_to_their_table(parsed: dict[str, Document]) -> None:
    blocks = parsed["syn-006"].blocks
    ids = {b.id: b for b in blocks}
    captions = [b for b in blocks if b.type == "caption"]
    assert len(captions) == 3
    for caption in captions:
        assert ids[caption.meta["caption_of"]].type == "table"


def test_list_items_keep_enumeration(parsed: dict[str, Document]) -> None:
    items = [b for b in parsed["syn-001"].blocks if b.type == "list_item"]
    numbered = [b.text for b in items if b.meta.get("enumerated")]
    assert numbered[0].startswith("1. Jelaskan perbedaan")
    bullets = [b.text for b in items if not b.meta.get("enumerated")]
    assert bullets and bullets[0].startswith("larik")


def test_parse_is_deterministic(parsed: dict[str, Document]) -> None:
    again = get_backend("docling").parse(FIXTURES / "syn-003.pdf", ConvertOptions())
    assert again.model_dump_json() == parsed["syn-003"].model_dump_json()


def test_convert_uses_docling_by_default() -> None:
    result = convert(FIXTURES / "syn-001.pdf")
    assert isinstance(result, ConvertResult)
    assert result.document.page_count == 1


# --- special cases (SPEC §5.3) -------------------------------------------------------


def test_encrypted_pdf(tmp_path: Path) -> None:
    path = tmp_path / "terkunci.pdf"
    path.write_bytes(encrypted_pdf())
    with pytest.raises(EncryptedPdfError):
        convert(path)


@pytest.mark.parametrize(
    "data",
    [corrupt_pdf(), (FIXTURES / "syn-001.pdf").read_bytes()[:3000]],
    ids=["garbage", "truncated"],
)
def test_corrupt_pdf(tmp_path: Path, data: bytes) -> None:
    path = tmp_path / "rusak.pdf"
    path.write_bytes(data)
    with pytest.raises(ParseError):
        convert(path)


def test_too_many_pages() -> None:
    with pytest.raises(InvalidInputError, match="3 halaman"):
        convert(MULTI_PAGE_PDF, ConvertOptions(max_pages=2))


def test_scanned_pdf_warns(tmp_path: Path) -> None:
    path = tmp_path / "scan.pdf"
    path.write_bytes(blank_pdf())
    result = convert(path)
    assert result.document.page_count == 1
    assert SCAN_WARNING in result.warnings


# --- rendered Markdown (phase 5) ------------------------------------------------------


@pytest.mark.parametrize("name", sorted(EXPECTED_PAGES))
def test_markdown_parses_back(name: str) -> None:
    result = convert(FIXTURES / f"{name}.pdf", ConvertOptions(page_markers=True))
    assert_round_trip(result.markdown, result.document, page_markers=True)
    assert (
        result.markdown
        == convert(FIXTURES / f"{name}.pdf", ConvertOptions(page_markers=True)).markdown
    )
