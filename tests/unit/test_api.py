# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import json
from pathlib import Path

import pytest

from caecilia_scribe import ConvertOptions, ConvertResult, api, convert
from caecilia_scribe.chunking.chunker import chunk_document
from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.models import ChunksFile
from caecilia_scribe.parsers import base
from caecilia_scribe.postprocess.pipeline import RULE_IDS, run_pipeline
from tests.fakes import FakeBackend

FIXTURE = Path(__file__).parent.parent / "fixtures" / "ir" / "simple.json"


@pytest.fixture
def fake_backend(monkeypatch: pytest.MonkeyPatch) -> FakeBackend:
    backend = FakeBackend(FIXTURE)
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    return backend


@pytest.fixture
def pdf_file(tmp_path: Path) -> Path:
    path = tmp_path / "jurnal.pdf"
    path.write_bytes(b"%PDF-1.7\n%fake\n")
    return path


def test_convert_with_fake_backend_returns_result(
    fake_backend: FakeBackend, pdf_file: Path
) -> None:
    result = convert(pdf_file, ConvertOptions(backend="fake"))
    assert isinstance(result, ConvertResult)
    assert result.document == run_pipeline(fake_backend.document, ConvertOptions())
    assert result.chunks is None
    assert result.warnings == result.document.warnings
    assert fake_backend.calls == [pdf_file]


def test_convert_accepts_str_path(fake_backend: FakeBackend, pdf_file: Path) -> None:
    result = convert(str(pdf_file), ConvertOptions(backend="fake"))
    assert isinstance(result, ConvertResult)


def test_convert_uppercase_extension(fake_backend: FakeBackend, tmp_path: Path) -> None:
    path = tmp_path / "JURNAL.PDF"
    path.write_bytes(b"%PDF-1.4\n")
    assert isinstance(convert(path, ConvertOptions(backend="fake")), ConvertResult)


def test_convert_with_chunks_option_returns_chunks(
    fake_backend: FakeBackend, pdf_file: Path
) -> None:
    result = convert(pdf_file, ConvertOptions(backend="fake", chunks=True))
    assert result.chunks == chunk_document(result.document, result.options)
    assert result.chunks
    # roles are written to the IR blocks when chunks are computed (SPEC §8.2a)
    assert all("role" in b.meta for b in result.document.blocks)


def test_convert_without_chunks_leaves_roles_out(fake_backend: FakeBackend, pdf_file: Path) -> None:
    doc = convert(pdf_file, ConvertOptions(backend="fake")).document
    assert all("role" not in b.meta for b in doc.blocks)


def test_exclude_references_keeps_the_markdown_complete(
    monkeypatch: pytest.MonkeyPatch, pdf_file: Path
) -> None:
    backend = FakeBackend(FIXTURE.parent / "references.json")
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    full = convert(pdf_file, ConvertOptions(backend="fake", chunks=True))
    lean = convert(pdf_file, ConvertOptions(backend="fake", chunks=True, exclude_references=True))
    assert any(c.role == "references" for c in full.chunks or [])
    assert lean.chunks is not None
    assert all(c.role != "references" for c in lean.chunks)
    assert len(lean.chunks) < len(full.chunks or [])
    assert lean.markdown == full.markdown


def test_token_fallback_adds_a_warning(
    fake_backend: FakeBackend, pdf_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(api, "uses_fallback", lambda name: True)
    result = convert(pdf_file, ConvertOptions(backend="fake", chunks=True))
    assert any("tiktoken" in w for w in result.warnings)
    assert result.warnings == result.document.warnings
    quiet = convert(pdf_file, ConvertOptions(backend="fake"))
    assert not any("tiktoken" in w for w in quiet.warnings)


def test_to_chunks_json_follows_the_spec_schema(fake_backend: FakeBackend, pdf_file: Path) -> None:
    result = convert(pdf_file, ConvertOptions(backend="fake", chunks=True))
    text = result.to_chunks_json()
    data = json.loads(text)
    assert list(data) == [
        "schema_version",
        "generator",
        "source",
        "document",
        "options",
        "chunks",
        "warnings",
    ]
    assert data["schema_version"] == "1.0"
    assert data["generator"]["backend"] == "fake"
    assert data["source"]["filename"] == result.document.source_name
    assert data["options"]["max_tokens"] == 800
    assert list(data["chunks"][0]) == [
        "chunk_id",
        "section_path",
        "role",
        "pages",
        "types",
        "tokens",
        "oversized",
        "block_ids",
        "text",
    ]
    assert ChunksFile.model_validate_json(text).chunks == result.chunks
    assert text.startswith('{\n  "schema_version"')  # indent 2
    assert text == convert(pdf_file, ConvertOptions(backend="fake", chunks=True)).to_chunks_json()


def test_convert_rejects_missing_file(fake_backend: FakeBackend, tmp_path: Path) -> None:
    with pytest.raises(InvalidInputError):
        convert(tmp_path / "missing.pdf", ConvertOptions(backend="fake"))


def test_convert_rejects_directory(fake_backend: FakeBackend, tmp_path: Path) -> None:
    folder = tmp_path / "folder.pdf"
    folder.mkdir()
    with pytest.raises(InvalidInputError):
        convert(folder, ConvertOptions(backend="fake"))


def test_convert_rejects_non_pdf_extension(fake_backend: FakeBackend, tmp_path: Path) -> None:
    path = tmp_path / "catatan.txt"
    path.write_bytes(b"%PDF-1.7\n")
    with pytest.raises(InvalidInputError):
        convert(path, ConvertOptions(backend="fake"))


def test_convert_rejects_wrong_magic_bytes(fake_backend: FakeBackend, tmp_path: Path) -> None:
    path = tmp_path / "palsu.pdf"
    path.write_text("bukan pdf", encoding="utf-8")
    with pytest.raises(InvalidInputError):
        convert(path, ConvertOptions(backend="fake"))
    assert fake_backend.calls == []


def test_convert_rejects_too_many_pages(fake_backend: FakeBackend, pdf_file: Path) -> None:
    with pytest.raises(InvalidInputError):
        convert(pdf_file, ConvertOptions(backend="fake", max_pages=1))


def test_convert_rejects_unknown_backend(pdf_file: Path) -> None:
    with pytest.raises(InvalidInputError):
        convert(pdf_file, ConvertOptions(backend="does-not-exist"))


def test_convert_runs_postprocess(monkeypatch: pytest.MonkeyPatch, pdf_file: Path) -> None:
    backend = FakeBackend(FIXTURE.parent / "headers_footers.json")
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    result = convert(pdf_file, ConvertOptions(backend="fake"))
    assert {b.type for b in result.document.blocks} == {"paragraph"}
    assert any("headers_footers" in w for w in result.warnings)
    assert result.warnings == result.document.warnings


def test_convert_with_all_rules_disabled_keeps_backend_ir(
    fake_backend: FakeBackend, pdf_file: Path
) -> None:
    options = ConvertOptions(backend="fake", disabled_rules=list(RULE_IDS))
    assert convert(pdf_file, options).document == fake_backend.document


def test_convert_rejects_unknown_rule_before_parsing(
    fake_backend: FakeBackend, pdf_file: Path
) -> None:
    with pytest.raises(InvalidInputError, match="bukan_aturan"):
        convert(pdf_file, ConvertOptions(backend="fake", disabled_rules=["bukan_aturan"]))
    assert fake_backend.calls == []


def test_convert_renders_markdown(fake_backend: FakeBackend, pdf_file: Path) -> None:
    result = convert(pdf_file, ConvertOptions(backend="fake"))
    assert result.markdown.startswith("---\ntitle: ")
    assert "(backend: fake)" in result.markdown
    assert result.markdown.endswith("\n") and not result.markdown.endswith("\n\n")


def test_convert_marks_complex_tables(monkeypatch: pytest.MonkeyPatch, pdf_file: Path) -> None:
    backend = FakeBackend(FIXTURE.parent / "render.json")
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    doc = convert(pdf_file, ConvertOptions(backend="fake")).document
    flags = [b.meta.get("complex", False) for b in doc.blocks if b.type == "table"]
    assert flags == [False, True]


def test_warnings_from_every_stage_reach_the_result_in_order(
    monkeypatch: pytest.MonkeyPatch, pdf_file: Path
) -> None:
    backend = FakeBackend(FIXTURE.parent / "headers_footers.json")
    backend.document.warnings = ["parser: sebagian halaman gagal"]
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "fake": lambda: backend})
    monkeypatch.setattr(api, "uses_fallback", lambda name: True)
    result = convert(pdf_file, ConvertOptions(backend="fake", chunks=True))
    assert len(result.warnings) == 3
    assert result.warnings[0] == "parser: sebagian halaman gagal"
    assert "headers_footers" in result.warnings[1]
    assert "tiktoken" in result.warnings[2]
    assert result.warnings == result.document.warnings
    assert result.to_chunks_file().warnings == result.warnings


def test_public_exports() -> None:
    import caecilia_scribe

    assert sorted(caecilia_scribe.__all__) == [
        "ConvertOptions",
        "ConvertResult",
        "__version__",
        "convert",
    ]
    assert caecilia_scribe.__version__
