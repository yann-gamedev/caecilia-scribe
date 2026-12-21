# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.models import Block
from caecilia_scribe.parsers._assembly import (
    SCAN_CHARS_PER_PAGE,
    join_lines,
    list_item_text,
    looks_scanned,
    normalize_bbox,
)

# --- join_lines --------------------------------------------------------------


def test_join_lines_plain_breaks_become_spaces() -> None:
    assert join_lines(["Data dikumpulkan ", "melalui tes."]) == "Data dikumpulkan  melalui tes."
    assert join_lines(["satu", "dua", "tiga"]) == "satu dua tiga"


def test_join_lines_soft_hyphen_closes_up() -> None:
    assert join_lines(["kegiatan ke\u00ad", "giatan"]) == "kegiatan kegiatan"
    assert join_lines(["me\u00ad", "mengaruhi hasil"]) == "memengaruhi hasil"


def test_join_lines_keeps_hard_hyphen_for_postprocess() -> None:
    # Reduplication and ordinary hyphenation both stay visible as "-\n".
    assert join_lines(["membaca buku-", "buku cerita"]) == "membaca buku-\nbuku cerita"
    assert join_lines(["pengem-", "bangan"]) == "pengem-\nbangan"


def test_join_lines_detached_dash_is_a_space() -> None:
    assert join_lines(["tahun 2020 -", "2025"]) == "tahun 2020 - 2025"


def test_join_lines_trailing_hyphen_on_last_line_is_kept() -> None:
    assert join_lines(["akhir-"]) == "akhir-"
    assert join_lines([]) == ""


# --- normalize_bbox ----------------------------------------------------------


def test_normalize_bbox_flips_bottom_left_origin() -> None:
    # A header near the top of an A4 page, given in PDF (bottom-left) coordinates.
    box = normalize_bbox(
        51.0, 820.0, 544.0, 800.0, page_width=595.0, page_height=842.0, origin_bottom_left=True
    )
    assert box.y0 == pytest.approx(22 / 842, abs=1e-6)
    assert box.y1 == pytest.approx(42 / 842, abs=1e-6)
    assert box.y0 < box.y1 < 0.08
    assert box.x0 == pytest.approx(51 / 595, abs=1e-6)


def test_normalize_bbox_top_left_origin_unchanged() -> None:
    box = normalize_bbox(
        0.0, 100.0, 300.0, 200.0, page_width=600.0, page_height=1000.0, origin_bottom_left=False
    )
    assert (box.x0, box.y0, box.x1, box.y1) == (0.0, 0.1, 0.5, 0.2)


def test_normalize_bbox_clamps_to_page() -> None:
    box = normalize_bbox(
        -5.0, 1010.0, 610.0, -3.0, page_width=600.0, page_height=1000.0, origin_bottom_left=True
    )
    assert (box.x0, box.y0, box.x1, box.y1) == (0.0, 0.0, 1.0, 1.0)


def test_normalize_bbox_rejects_empty_page() -> None:
    with pytest.raises(ValueError):
        normalize_bbox(0, 0, 1, 1, page_width=0, page_height=10, origin_bottom_left=True)


# --- looks_scanned -----------------------------------------------------------


def _para(text: str, page: int = 1) -> Block:
    return Block(id="b0001", type="paragraph", text=text, page=page)


def test_looks_scanned_threshold() -> None:
    below = [_para("x" * (SCAN_CHARS_PER_PAGE * 2 - 1))]
    at = [_para("x" * (SCAN_CHARS_PER_PAGE * 2))]
    assert looks_scanned(below, page_count=2) is True
    assert looks_scanned(at, page_count=2) is False


def test_looks_scanned_ignores_headers_and_empty_documents() -> None:
    header = Block(id="b0001", type="page_header", text="x" * 500, page=1)
    assert looks_scanned([header], page_count=1) is True
    assert looks_scanned([], page_count=0) is False


# --- list_item_text ----------------------------------------------------------


def test_list_item_keeps_enumeration_marker() -> None:
    assert list_item_text("Hitung rata-rata.", "1.", enumerated=True) == "1. Hitung rata-rata."
    assert list_item_text("1. Sudah ada.", "1.", enumerated=True) == "1. Sudah ada."


def test_list_item_drops_bullet_marker() -> None:
    assert list_item_text(" larik ", "·", enumerated=False) == "larik"


def test_join_lines_closes_up_after_a_line_end_dash() -> None:
    assert (
        join_lines(["Jurnal Literasi, 3(2), 45\u2013", "58."])
        == "Jurnal Literasi, 3(2), 45\u201358."
    )
    assert join_lines(["sebuah jeda\u2014", "lalu lanjut"]) == "sebuah jeda\u2014lalu lanjut"
    assert join_lines(["ruang \u2013", "lalu"]) == "ruang \u2013 lalu"  # spaced dash stays spaced
