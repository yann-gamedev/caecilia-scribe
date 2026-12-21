# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Task 6.11: the required chunker tests, run end to end on every IR fixture via `convert()`.

The rules are also tested one by one in test_chunker.py, test_chunk_merge.py,
test_chunk_metadata.py and test_roles.py; here they are checked on whole fixture documents
with several option sets.
"""

from pathlib import Path

import pytest

from caecilia_scribe import ConvertOptions, ConvertResult, convert
from caecilia_scribe.parsers import base
from caecilia_scribe.render.markdown import render_pieces
from tests.chunkcheck import assert_chunk_properties
from tests.fakes import FakeBackend

IR_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "ir"
FIXTURES = sorted(p.stem for p in IR_DIR.glob("*.json"))
OPTION_SETS = {
    "default": {},
    "tight": {"max_tokens": 40, "min_tokens": 10},
    "no-refs": {"exclude_references": True},
    "tight-no-refs": {"max_tokens": 40, "min_tokens": 10, "exclude_references": True},
}


def run(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fixture: str, **options: object
) -> ConvertResult:
    backend = FakeBackend(IR_DIR / f"{fixture}.json")
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.7\n")
    return convert(pdf, ConvertOptions(backend="fake", chunks=True, **options))


@pytest.mark.parametrize("option_set", OPTION_SETS)
@pytest.mark.parametrize("fixture", FIXTURES)
def test_required_properties_hold_on_every_fixture(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fixture: str, option_set: str
) -> None:
    assert_chunk_properties(run(monkeypatch, tmp_path, fixture, **OPTION_SETS[option_set]))


@pytest.mark.parametrize("fixture", FIXTURES)
def test_output_is_deterministic(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fixture: str
) -> None:
    first = run(monkeypatch, tmp_path, fixture, max_tokens=40, min_tokens=10)
    second = run(monkeypatch, tmp_path, fixture, max_tokens=40, min_tokens=10)
    assert first.to_chunks_json() == second.to_chunks_json()
    assert first.markdown == second.markdown


def test_tables_are_never_split_even_when_oversized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    result = run(monkeypatch, tmp_path, "render", max_tokens=40, min_tokens=10)
    tables = {p.block.id: p.markdown for p in render_pieces(result.document) if p.block.table}
    assert len(tables) >= 2
    for table_id, markdown in tables.items():
        holders = [c for c in result.chunks or [] if table_id in c.block_ids]
        assert len(holders) == 1
        assert markdown in holders[0].text  # the whole table, with its caption
    assert any(c.oversized for c in result.chunks or [] if "table" in c.types)


def test_reference_section_and_its_subsections_get_the_references_role(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    result = run(monkeypatch, tmp_path, "references")
    refs = [c for c in result.chunks or [] if c.role == "references"]
    assert refs
    assert all(c.section_path[0].upper().endswith("DAFTAR PUSTAKA") for c in refs)


def test_conclusion_is_never_merged_with_references(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # A huge min_tokens makes every chunk "small", so step 5 merges wherever it is allowed.
    result = run(monkeypatch, tmp_path, "references", max_tokens=4000, min_tokens=3999)
    for chunk in result.chunks or []:
        has_refs = "DAFTAR PUSTAKA" in chunk.text.upper()
        has_conclusion = "KESIMPULAN" in chunk.text.upper()
        assert not (has_refs and has_conclusion)
    assert {c.role for c in result.chunks or []} >= {"body", "references"}


def test_exclude_references_keeps_the_markdown_file_complete(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    full = run(monkeypatch, tmp_path, "references")
    lean = run(monkeypatch, tmp_path, "references", exclude_references=True)
    assert "DAFTAR PUSTAKA" in lean.markdown.upper()
    assert lean.markdown == full.markdown
    assert [c.role for c in full.chunks or [] if c.role != "references"] == [
        c.role for c in lean.chunks or []
    ]
