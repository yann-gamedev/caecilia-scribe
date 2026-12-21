# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Public `convert()` entry point (SPEC §9.1).

Validates input, runs the parser backend, the postprocess rules and the Markdown renderer.
Chunking is filled in by a later phase.
"""

from __future__ import annotations

from pathlib import Path

from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.models import Chunk, ConvertOptions, ConvertResult, Document
from caecilia_scribe.parsers.base import get_backend
from caecilia_scribe.postprocess.pipeline import run_pipeline, validate_rule_ids
from caecilia_scribe.render.markdown import render_markdown
from caecilia_scribe.render.tables import mark_complex_tables

PDF_MAGIC = b"%PDF"


def _validate_input(path: Path) -> None:
    if not path.exists():
        raise InvalidInputError(f"File tidak ditemukan: {path}")
    if not path.is_file():
        raise InvalidInputError(f"Bukan file: {path}")
    if path.suffix.lower() != ".pdf":
        raise InvalidInputError(f"File harus berekstensi .pdf: {path}")
    with path.open("rb") as fh:
        head = fh.read(len(PDF_MAGIC))
    if head != PDF_MAGIC:
        raise InvalidInputError(f"File bukan PDF yang valid: {path}")


def _check_page_limit(doc: Document, options: ConvertOptions) -> None:
    if doc.page_count > options.max_pages:
        raise InvalidInputError(
            f"PDF terlalu panjang: {doc.page_count} halaman (batas {options.max_pages}). "
            "Naikkan batas dengan --max-pages."
        )


def convert(path: str | Path, options: ConvertOptions | None = None) -> ConvertResult:
    """Convert a PDF into Markdown (and optionally chunks)."""
    options = options or ConvertOptions()
    path = Path(path)
    _validate_input(path)
    validate_rule_ids(options.disabled_rules)

    backend = get_backend(options.backend)
    doc = backend.parse(path, options)
    _check_page_limit(doc, options)
    doc = run_pipeline(doc, options)
    mark_complex_tables(doc)
    markdown = render_markdown(doc, options)

    # Placeholder until phase 6 implements chunking.
    chunks: list[Chunk] | None = [] if options.chunks else None

    return ConvertResult(
        markdown=markdown,
        chunks=chunks,
        document=doc,
        warnings=list(doc.warnings),
        options=options,
    )
