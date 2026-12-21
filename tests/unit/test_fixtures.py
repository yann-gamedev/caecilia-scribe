# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Consistency checks for test fixtures and the synthetic benchmark dataset."""

import re
from pathlib import Path

import pytest

from caecilia_scribe import ConvertOptions, ConvertResult, convert
from caecilia_scribe.models import Document
from caecilia_scribe.parsers import base
from caecilia_scribe.postprocess.pipeline import run_pipeline
from caecilia_scribe.render.tables import mark_complex_tables
from tests.fakes import FakeBackend

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
IR_FIXTURES = sorted((FIXTURES / "ir").glob("*.json"))
BENCH = ROOT / "bench"
SYN_SRC = BENCH / "datasets" / "synthetic" / "src"
SYN_PDF = BENCH / "datasets" / "synthetic" / "pdf"
GT = BENCH / "gt"

REQUIRED_IR = {"headers_footers", "hyphenation", "paragraph_merge", "headings", "references"}


def manifest_synthetic_ids() -> list[str]:
    text = (BENCH / "manifest.yaml").read_text(encoding="utf-8")
    entries = re.findall(r"^- id: (\S+)\n\s+kind: (\S+)", text, flags=re.MULTILINE)
    return [doc_id for doc_id, kind in entries if kind == "synthetic"]


def test_required_ir_fixtures_exist() -> None:
    assert REQUIRED_IR <= {p.stem for p in IR_FIXTURES}


@pytest.mark.parametrize("path", IR_FIXTURES, ids=lambda p: p.stem)
def test_ir_fixture_is_valid(path: Path) -> None:
    doc = FakeBackend(path).document
    assert Document.model_validate_json(doc.model_dump_json()) == doc
    ids = [b.id for b in doc.blocks]
    assert all(re.fullmatch(r"b\d{4}", i) for i in ids)
    assert ids == sorted(set(ids)), "block ids must be unique and increasing"
    assert all(1 <= b.page <= doc.page_count for b in doc.blocks)
    pages = [b.page for b in doc.blocks]
    assert pages == sorted(pages), "blocks must be in reading order"


@pytest.mark.parametrize("path", IR_FIXTURES, ids=lambda p: p.stem)
def test_ir_fixture_runs_through_convert(
    path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    backend = FakeBackend(path)
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    pdf = tmp_path / "input.pdf"
    pdf.write_bytes(b"%PDF-1.7\n")
    result = convert(pdf, ConvertOptions(backend="fake"))
    assert isinstance(result, ConvertResult)
    expected = run_pipeline(backend.document, ConvertOptions())
    mark_complex_tables(expected)
    assert result.document == expected
    assert result.markdown.endswith("\n")
    assert result.document.page_count == backend.document.page_count


def test_manifest_lists_every_synthetic_source() -> None:
    ids = manifest_synthetic_ids()
    sources = sorted(p.stem for p in SYN_SRC.glob("*.md"))
    assert len(sources) >= 10
    assert sorted(ids) == sources
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("doc_id", manifest_synthetic_ids())
def test_synthetic_document_is_built(doc_id: str) -> None:
    pdf = SYN_PDF / f"{doc_id}.pdf"
    assert pdf.read_bytes().startswith(b"%PDF")
    assert (GT / f"{doc_id}.md").read_bytes() == (SYN_SRC / f"{doc_id}.md").read_bytes()


def test_pdf_fixtures_match_benchmark_copies() -> None:
    pdfs = sorted(FIXTURES.glob("syn-*.pdf"))
    assert len(pdfs) == 3
    for pdf in pdfs:
        assert pdf.read_bytes() == (SYN_PDF / pdf.name).read_bytes(), pdf.name
