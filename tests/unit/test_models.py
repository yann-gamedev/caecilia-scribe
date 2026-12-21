# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from caecilia_scribe import __version__
from caecilia_scribe.models import (
    Block,
    Chunk,
    ChunksFile,
    ConvertOptions,
    ConvertResult,
    Document,
)

FIXTURE = Path(__file__).parent.parent / "fixtures" / "ir" / "simple.json"


def load_doc() -> Document:
    return Document.model_validate_json(FIXTURE.read_text(encoding="utf-8"))


def make_chunk(chunk_id: int = 0, **overrides: object) -> Chunk:
    data: dict[str, object] = {
        "chunk_id": chunk_id,
        "section_path": ["1. PENDAHULUAN"],
        "role": "body",
        "pages": [1, 2],
        "types": ["heading", "paragraph"],
        "tokens": 12,
        "block_ids": ["b0003", "b0004"],
        "text": "## 1. PENDAHULUAN\n\nBuku-buku “lama” dibahas di sini.",
    }
    data.update(overrides)
    return Chunk.model_validate(data)


# --- IR round-trip -------------------------------------------------------


def test_document_json_round_trip_is_lossless() -> None:
    doc = load_doc()
    dumped = doc.model_dump_json()
    restored = Document.model_validate_json(dumped)
    assert restored == doc
    assert restored.model_dump_json() == dumped


def test_document_keeps_all_optional_fields() -> None:
    doc = load_doc()
    para = doc.blocks[3]
    assert para.page_end == 2
    assert para.meta == {"merged_from": ["b0004", "b0005"]}
    table = doc.blocks[4].table
    assert table is not None
    assert table.cells[0].is_header is True
    assert table.cells[2].row_span == 1


def test_block_defaults() -> None:
    block = Block(id="b0001", type="paragraph", page=1)
    assert block.text == ""
    assert block.level is None
    assert block.page_end is None
    assert block.bbox is None
    assert block.table is None
    assert block.meta == {}
    assert Block(id="b0002", type="paragraph", page=1).meta is not block.meta


def test_block_rejects_unknown_type() -> None:
    with pytest.raises(ValidationError):
        Block(id="b0001", type="sidebar", page=1)  # type: ignore[arg-type]


# --- ConvertOptions ------------------------------------------------------


def test_convert_options_defaults() -> None:
    opts = ConvertOptions()
    assert opts.chunks is False
    assert opts.max_tokens == 800
    assert opts.min_tokens == 64
    assert opts.tokenizer == "cl100k_base"
    assert opts.exclude_references is False
    assert opts.page_markers is False
    assert opts.front_matter is True
    assert opts.max_pages == 300
    assert opts.disabled_rules == []
    assert opts.backend == "docling"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_tokens": 0},
        {"max_tokens": -5},
        {"min_tokens": 0},
        {"max_pages": 0},
        {"min_tokens": 800, "max_tokens": 800},
        {"min_tokens": 900, "max_tokens": 800},
        {"tokenizer": ""},
        {"backend": ""},
    ],
)
def test_convert_options_rejects_invalid_values(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ConvertOptions(**kwargs)  # type: ignore[arg-type]


def test_convert_options_rejects_unknown_field() -> None:
    with pytest.raises(ValidationError):
        ConvertOptions(max_token=500)  # type: ignore[call-arg]


def test_convert_options_round_trip() -> None:
    opts = ConvertOptions(chunks=True, max_tokens=500, disabled_rules=["hyphenation"])
    assert ConvertOptions.model_validate_json(opts.model_dump_json()) == opts


# --- Chunk / ChunksFile --------------------------------------------------


def test_chunk_defaults_and_round_trip() -> None:
    chunk = make_chunk()
    assert chunk.oversized is False
    assert Chunk.model_validate_json(chunk.model_dump_json()) == chunk


def test_chunk_rejects_unknown_role() -> None:
    with pytest.raises(ValidationError):
        make_chunk(role="discussion")


# --- ConvertResult.to_chunks_json ----------------------------------------


def test_to_chunks_json_matches_schema() -> None:
    doc = load_doc()
    opts = ConvertOptions(chunks=True)
    result = ConvertResult(
        markdown="", chunks=[make_chunk(0), make_chunk(1)], document=doc, options=opts
    )
    raw = result.to_chunks_json()

    data = json.loads(raw)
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
    assert data["generator"] == {
        "name": "caecilia-scribe",
        "version": __version__,
        "backend": "docling",
    }
    assert data["source"] == {
        "filename": "simple.pdf",
        "sha256": doc.source_sha256,
        "pages": 2,
    }
    assert data["document"] == {"title": "Analisis Kata Ulang dalam Jurnal"}
    assert data["options"] == {
        "max_tokens": 800,
        "min_tokens": 64,
        "tokenizer": "cl100k_base",
        "exclude_references": False,
    }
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
    assert [c["chunk_id"] for c in data["chunks"]] == [0, 1]
    assert ChunksFile.model_validate_json(raw).chunks == result.chunks


def test_to_chunks_json_is_utf8_indented_and_deterministic() -> None:
    result = ConvertResult(markdown="", chunks=[make_chunk()], document=load_doc())
    raw = result.to_chunks_json()
    assert "“lama”" in raw  # ensure_ascii=False
    assert "\\u201c" not in raw
    assert raw.startswith('{\n  "schema_version": "1.0",')  # indent=2
    assert raw == result.to_chunks_json()


def test_to_chunks_json_requires_chunks() -> None:
    result = ConvertResult(markdown="", chunks=None, document=load_doc())
    with pytest.raises(ValueError):
        result.to_chunks_json()


def test_convert_result_warnings_default_empty() -> None:
    result = ConvertResult(markdown="", document=load_doc())
    assert result.chunks is None
    assert result.warnings == []
