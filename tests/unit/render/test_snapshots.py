# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Snapshot tests: each IR fixture, postprocessed and rendered, must match its expected file.

To regenerate after an intended change, run with ``SCRIBE_UPDATE_SNAPSHOTS=1`` and review the
diff of ``tests/fixtures/expected/`` before committing.
"""

import os
from pathlib import Path

import pytest

from caecilia_scribe.models import ConvertOptions, Document
from caecilia_scribe.postprocess.pipeline import run_pipeline
from caecilia_scribe.render.markdown import render_markdown
from caecilia_scribe.render.tables import mark_complex_tables
from tests.irbuild import IR_DIR, load_ir

EXPECTED_DIR = IR_DIR.parent / "expected"
FIXTURES = sorted(p.stem for p in IR_DIR.glob("*.json"))
VERSION = "0.0.0-test"


def render_fixture(name: str) -> str:
    doc: Document = run_pipeline(load_ir(name), ConvertOptions())
    mark_complex_tables(doc)
    return render_markdown(doc, ConvertOptions(), version=VERSION)


@pytest.mark.parametrize("name", FIXTURES)
def test_snapshot(name: str) -> None:
    actual = render_fixture(name)
    expected_path: Path = EXPECTED_DIR / f"{name}.md"
    if os.environ.get("SCRIBE_UPDATE_SNAPSHOTS") == "1":
        EXPECTED_DIR.mkdir(exist_ok=True)
        expected_path.write_text(actual, encoding="utf-8", newline="\n")
    assert expected_path.exists(), f"missing snapshot {expected_path.name}"
    assert actual == expected_path.read_bytes().decode("utf-8")


@pytest.mark.parametrize("name", FIXTURES)
def test_rendering_is_deterministic(name: str) -> None:
    first = render_fixture(name).encode("utf-8")
    second = render_fixture(name).encode("utf-8")
    assert first == second
    assert b"\r" not in first and first.endswith(b"\n") and not first.endswith(b"\n\n")
