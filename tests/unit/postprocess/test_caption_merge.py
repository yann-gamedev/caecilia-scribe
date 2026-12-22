# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from typing import Any

import pytest

from caecilia_scribe.models import ConvertOptions
from caecilia_scribe.postprocess.caption_merge import apply
from tests.irbuild import box, heading, make_doc, para, texts

OPTS = ConvertOptions()


def caption(text: str, **kw: Any) -> dict[str, Any]:
    return {"type": "caption", "text": text, **kw}


def real002_like(label: str = "Tabel 1.", **head_kw: Any) -> list[dict[str, Any]]:
    """Layout of real-002 page 5: a bare caption label, its second line read as a heading."""
    head = {"page": 5, "bbox": box(0.515, 0.084, 0.916, 0.096), **head_kw}
    return [
        para(
            "Hasil perhitungan node 1 ditunjukkan pada tabel 1.",
            page=5,
            bbox=box(0.062, 0.705, 0.485, 0.766),
        ),
        caption(label, page=5, bbox=box(0.694, 0.067, 0.76, 0.079)),
        heading("Hasil perhitungan entropy dan gain untuk node 1", **head),
        {"type": "table", "page": 5, "bbox": box(0.517, 0.097, 0.934, 0.443)},
    ]


def test_heading_below_bare_label_joins_the_caption() -> None:
    out = apply(make_doc(*real002_like()), OPTS)
    assert [b.type for b in out.blocks] == ["paragraph", "caption", "table"]
    cap = out.blocks[1]
    assert cap.id == "b0002"
    assert cap.text == "Tabel 1. Hasil perhitungan entropy dan gain untuk node 1"
    assert cap.meta["merged_from"] == ["b0002", "b0003"]
    assert cap.meta["rules"] == ["caption_merge"]
    assert cap.bbox == box(0.515, 0.067, 0.916, 0.096)


@pytest.mark.parametrize(
    "label",
    [
        "Tabel 1.",
        "Tabel 2",
        "TABEL 3:",
        "Table 4.",
        "Gambar 4.",
        "Figure 12",
        "Fig. 3.",
        "Grafik 1.",
        "Tabel 3.1",
        "Tabel IV.",
    ],
)
def test_known_labels_are_recognised(label: str) -> None:
    out = apply(make_doc(*real002_like(label)), OPTS)
    assert len(out.blocks) == 3
    assert out.blocks[1].text.startswith(label + " ")


@pytest.mark.parametrize(
    "label", ["Tabel 1. Hasil uji", "Tabel", "Lihat Tabel 1.", "Sumber: data primer"]
)
def test_caption_that_is_not_a_bare_label_is_left_alone(label: str) -> None:
    doc = make_doc(*real002_like(label))
    assert apply(doc, OPTS) == make_doc(*real002_like(label))


def test_heading_far_below_the_label_is_kept() -> None:
    doc = make_doc(*real002_like(bbox=box(0.515, 0.12, 0.916, 0.132)))
    assert texts(apply(doc, OPTS)) == texts(doc)


def test_heading_beside_the_label_in_other_column_is_kept() -> None:
    doc = make_doc(*real002_like(bbox=box(0.06, 0.084, 0.45, 0.096)))
    assert len(apply(doc, OPTS).blocks) == 4


def test_heading_on_another_page_is_kept() -> None:
    doc = make_doc(*real002_like(page=6))
    assert len(apply(doc, OPTS).blocks) == 4


def test_missing_bbox_is_kept() -> None:
    doc = make_doc(caption("Tabel 1.", page=5), heading("Hasil uji", page=5))
    assert len(apply(doc, OPTS).blocks) == 2


def test_label_followed_by_paragraph_is_kept() -> None:
    doc = make_doc(
        caption("Tabel 1.", bbox=box(0.4, 0.10, 0.6, 0.11)),
        para("Hasil uji", bbox=box(0.1, 0.112, 0.9, 0.13)),
    )
    assert len(apply(doc, OPTS).blocks) == 2


def test_input_is_deterministic() -> None:
    assert apply(make_doc(*real002_like()), OPTS) == apply(make_doc(*real002_like()), OPTS)
