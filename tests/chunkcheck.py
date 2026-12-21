# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Required chunk properties (task 6.11, SPEC §8), checked on any `convert()` result."""

from __future__ import annotations

from collections import Counter

from caecilia_scribe.chunking.tokens import count_tokens
from caecilia_scribe.models import ChunksFile, ConvertResult

NEVER_SPLIT = frozenset({"table", "formula", "code"})


def assert_chunk_properties(result: ConvertResult) -> None:
    """Assert the SPEC §8 guarantees that hold for every document and every option set."""
    opts = result.options
    chunks = result.chunks
    assert chunks is not None
    blocks = {b.id: b for b in result.document.blocks}

    # chunk_id from 0, consecutive
    assert [c.chunk_id for c in chunks] == list(range(len(chunks)))

    seen = Counter(i for c in chunks for i in c.block_ids)
    for chunk in chunks:
        # tokens are counted on the final text and stay within max_tokens unless oversized
        assert chunk.tokens == count_tokens(chunk.text, opts.tokenizer)
        assert chunk.oversized or chunk.tokens <= opts.max_tokens, chunk.chunk_id
        # pages unique and sorted
        assert chunk.pages == sorted(set(chunk.pages))
        # a chunk never mixes roles: every block in it has the chunk's role
        assert {blocks[i].meta["role"] for i in chunk.block_ids} == {chunk.role}
        # every chunk outside _front starts with its section heading line
        if chunk.section_path != ["_front"]:
            assert chunk.text.startswith("## "), chunk.chunk_id
        else:
            assert chunk.role == "front_matter"

    # tables, formulas and code are never split: each sits whole in exactly one chunk
    for block_id, block in blocks.items():
        if block.type in NEVER_SPLIT and block.meta["role"] in {c.role for c in chunks}:
            assert seen[block_id] == 1, block_id

    # exclude_references drops every reference chunk
    if opts.exclude_references:
        assert all(c.role != "references" for c in chunks)

    # the JSON validates against ChunksFile and round-trips
    text = result.to_chunks_json()
    assert ChunksFile.model_validate_json(text).chunks == chunks
