# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.models import ConvertOptions, Document
from caecilia_scribe.postprocess import pipeline
from caecilia_scribe.postprocess.pipeline import RULE_IDS, run_pipeline, validate_rule_ids
from tests.irbuild import load_ir, make_doc, para


def test_rule_order_matches_spec() -> None:
    assert RULE_IDS == (
        "unicode_norm",
        "headers_footers",
        "caption_merge",
        "table_merge",
        "float_order",
        "hyphenation",
        "paragraph_merge",
        "headings",
    )
    assert [rule_id for rule_id, _ in pipeline.RULES] == list(RULE_IDS)


def _recorder(calls: list[str], rule_id: str):  # noqa: ANN202
    def rule(doc: Document, opts: ConvertOptions) -> Document:
        calls.append(rule_id)
        return doc

    return rule


def test_runs_rules_in_order_and_skips_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(pipeline, "RULES", [(r, _recorder(calls, r)) for r in RULE_IDS])
    run_pipeline(make_doc(para("x")), ConvertOptions(disabled_rules=["hyphenation", "headings"]))
    assert calls == [
        "unicode_norm",
        "headers_footers",
        "caption_merge",
        "table_merge",
        "float_order",
        "paragraph_merge",
    ]


def test_unknown_rule_id_is_rejected() -> None:
    with pytest.raises(InvalidInputError, match="tidak_ada"):
        validate_rule_ids(["hyphenation", "tidak_ada"])
    with pytest.raises(InvalidInputError):
        run_pipeline(make_doc(para("x")), ConvertOptions(disabled_rules=["tidak_ada"]))


def test_all_rules_disabled_returns_equal_document() -> None:
    doc = load_ir("hyphenation")
    out = run_pipeline(doc, ConvertOptions(disabled_rules=list(RULE_IDS)))
    assert out == doc


def test_pipeline_does_not_mutate_input_and_is_deterministic() -> None:
    doc = load_ir("references")
    before = doc.model_dump_json()
    first = run_pipeline(doc, ConvertOptions())
    second = run_pipeline(doc, ConvertOptions())
    assert doc.model_dump_json() == before
    assert first.model_dump_json() == second.model_dump_json()
