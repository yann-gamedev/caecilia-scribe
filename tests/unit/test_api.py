# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from caecilia_scribe import ConvertOptions, ConvertResult, convert
from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.parsers import base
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
    assert result.document == fake_backend.document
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


def test_convert_with_chunks_option_returns_list(fake_backend: FakeBackend, pdf_file: Path) -> None:
    result = convert(pdf_file, ConvertOptions(backend="fake", chunks=True))
    assert result.chunks == []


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
