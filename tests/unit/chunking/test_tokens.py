# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.chunking import tokens
from caecilia_scribe.chunking.tokens import count_tokens, uses_fallback


@pytest.fixture(autouse=True)
def _fresh_cache():
    tokens.load_encoding.cache_clear()
    yield
    tokens.load_encoding.cache_clear()


def test_counts_with_tiktoken() -> None:
    import tiktoken

    text = "Struktur data linear menyimpan elemen secara berurutan."
    expected = len(tiktoken.get_encoding("cl100k_base").encode(text))
    assert count_tokens(text) == expected
    assert not uses_fallback("cl100k_base")


def test_empty_text_has_no_tokens() -> None:
    assert count_tokens("") == 0


def test_special_token_text_is_counted_as_plain_text() -> None:
    # Text from a PDF may contain "<|endoftext|>"; it must not raise.
    assert count_tokens("akhir <|endoftext|> teks") > 0


def test_encoding_is_loaded_once() -> None:
    count_tokens("satu")
    count_tokens("dua")
    assert tokens.load_encoding.cache_info().misses == 1


def test_falls_back_to_quarter_length_when_tiktoken_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(name: str) -> None:
        raise OSError("no network to download the BPE file")

    monkeypatch.setattr(tokens, "_get_encoding", broken)
    assert uses_fallback("cl100k_base")
    assert count_tokens("abcde") == 2  # ceil(5 / 4)
    assert count_tokens("abcd") == 1
    assert count_tokens("") == 0


def test_unknown_encoding_name_falls_back() -> None:
    assert uses_fallback("no-such-encoding")
    assert count_tokens("abcdefghi", "no-such-encoding") == 3
