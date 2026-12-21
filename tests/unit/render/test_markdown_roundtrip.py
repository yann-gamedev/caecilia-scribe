# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rendered Markdown parses back (markdown-it-py) into the structure the IR describes."""

import pytest

from caecilia_scribe.models import ConvertOptions
from caecilia_scribe.postprocess.pipeline import run_pipeline
from caecilia_scribe.render.markdown import render_markdown
from tests.irbuild import IR_DIR, load_ir
from tests.mdcheck import assert_round_trip, split_front_matter

FIXTURES = sorted(p.stem for p in IR_DIR.glob("*.json"))


@pytest.mark.parametrize("page_markers", [False, True])
@pytest.mark.parametrize("name", FIXTURES)
def test_round_trip(name: str, page_markers: bool) -> None:
    opts = ConvertOptions(page_markers=page_markers)
    doc = run_pipeline(load_ir(name), opts)
    assert_round_trip(render_markdown(doc, opts), doc, page_markers=page_markers)


@pytest.mark.parametrize("front_matter", [False, True])
def test_front_matter_is_a_separate_leading_block(front_matter: bool) -> None:
    opts = ConvertOptions(front_matter=front_matter)
    markdown = render_markdown(run_pipeline(load_ir("render"), opts), opts)
    header, body = split_front_matter(markdown)
    assert bool(header) is front_matter
    assert body.startswith("# Model Prediksi")
