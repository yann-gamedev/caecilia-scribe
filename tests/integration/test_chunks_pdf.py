# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Task 6.11 on real PDFs: the required chunk properties on the fixture PDFs (slow: Docling)."""

from __future__ import annotations

from pathlib import Path

import pytest

from caecilia_scribe import ConvertOptions, convert
from tests.chunkcheck import assert_chunk_properties

pytestmark = pytest.mark.slow

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
PDFS = ["syn-001", "syn-003", "syn-006"]
OPTION_SETS = [
    ConvertOptions(chunks=True),
    ConvertOptions(chunks=True, max_tokens=60, min_tokens=10, exclude_references=True),
]


@pytest.mark.parametrize("name", PDFS)
def test_required_chunk_properties_on_fixture_pdfs(name: str) -> None:
    for options in OPTION_SETS:
        result = convert(FIXTURES / f"{name}.pdf", options)
        assert_chunk_properties(result)
        again = convert(FIXTURES / f"{name}.pdf", options)
        assert again.to_chunks_json() == result.to_chunks_json()


def test_syn003_sections_and_roles() -> None:
    result = convert(FIXTURES / "syn-003.pdf", ConvertOptions(chunks=True))
    chunks = result.chunks or []
    assert [c.section_path for c in chunks][0] == ["_front"]
    roles = {c.section_path[0]: c.role for c in chunks}
    assert roles["ABSTRAK"] == "abstract"
    assert roles["KESIMPULAN"] == "body"
    assert roles["DAFTAR PUSTAKA"] == "references"
