# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Test-only parser backend that returns an IR `Document` from a JSON fixture (no Docling)."""

from __future__ import annotations

from pathlib import Path

from caecilia_scribe.models import ConvertOptions, Document

DEFAULT_FIXTURE = Path(__file__).parent / "fixtures" / "ir" / "simple.json"


class FakeBackend:
    """Returns a deep copy of the fixture document on every `parse()` call."""

    name = "fake"

    def __init__(self, fixture: Path = DEFAULT_FIXTURE) -> None:
        self.document = Document.model_validate_json(fixture.read_text(encoding="utf-8"))
        self.calls: list[Path] = []

    def parse(self, path: Path, options: ConvertOptions) -> Document:
        self.calls.append(path)
        return self.document.model_copy(deep=True)
