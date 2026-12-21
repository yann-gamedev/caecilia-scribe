# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `unicode_norm` (SPEC §6.1): Unicode and whitespace normalization.

- NFKC: ligatures ("ﬁ" -> "fi"), compatibility spaces, math alphanumerics.
- Control characters are removed except "\\n"; tabs become spaces, CR/CRLF become "\\n".
- Soft hyphens and zero-width characters are removed.
- Runs of spaces collapse to one (except inside `code`), spaces around "\\n" are dropped,
  and every text is trimmed. Table cell texts get the same treatment.
- Text blocks that end up empty are removed; `table` and `figure` blocks never are, because
  their content is not in `text` (D-009).
"""

from __future__ import annotations

import re
import unicodedata

from caecilia_scribe.models import Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import TEXT_TYPES, note

RULE_ID = "unicode_norm"

# Format characters that carry no text: soft hyphen, zero-width space, BOM, word joiner.
_INVISIBLE = dict.fromkeys(map(ord, "\u00ad\u200b\u2060\ufeff"))
_SPACE_RUN = re.compile(r" {2,}")
_SPACE_AROUND_NEWLINE = re.compile(r" *\n *")


def normalize_text(text: str, *, keep_spacing: bool = False) -> str:
    """Normalize one text value. `keep_spacing` preserves inner space runs (code)."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = unicodedata.normalize("NFKC", text).translate(_INVISIBLE)
    chars = []
    for ch in text:
        if ch == "\n":
            chars.append(ch)
        elif ch == "\t" or unicodedata.category(ch) == "Zs":
            chars.append(" ")
        elif unicodedata.category(ch) != "Cc":
            chars.append(ch)
    text = "".join(chars)
    if not keep_spacing:
        text = _SPACE_RUN.sub(" ", text)
        text = _SPACE_AROUND_NEWLINE.sub("\n", text)
    return text.strip()


def apply(doc: Document, opts: ConvertOptions) -> Document:
    blocks: list[Block] = []
    for block in doc.blocks:
        new_text = normalize_text(block.text, keep_spacing=block.type == "code")
        changed = new_text != block.text
        block.text = new_text
        if block.table is not None:
            for cell in block.table.cells:
                cell_text = normalize_text(cell.text)
                changed = changed or cell_text != cell.text
                cell.text = cell_text
        if block.type in TEXT_TYPES and not block.text:
            continue
        if changed:
            note(block, RULE_ID)
        blocks.append(block)
    doc.blocks = blocks
    return doc
