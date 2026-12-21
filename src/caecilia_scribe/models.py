# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Internal representation (SPEC §4), options (§8.1, §9.1) and output schema (§8.3)."""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from caecilia_scribe._version import __version__

# --- IR (SPEC §4) ----------------------------------------------------------

BlockType = Literal[
    "title",
    "heading",
    "paragraph",
    "list_item",
    "table",
    "figure",
    "caption",
    "formula",
    "code",
    "footnote",
    "page_header",
    "page_footer",
    "page_number",
]


class BBox(BaseModel):
    """Bounding box normalised to 0..1 of the page size; y0 is the top edge."""

    x0: float
    y0: float
    x1: float
    y1: float


class TableCell(BaseModel):
    row: int
    col: int
    row_span: int = 1
    col_span: int = 1
    text: str
    is_header: bool = False


class TableData(BaseModel):
    n_rows: int
    n_cols: int
    cells: list[TableCell]


class Block(BaseModel):
    id: str  # "b0001", stable and sequential
    type: BlockType
    text: str = ""
    level: int | None = None  # heading: 1..6
    page: int  # 1-based, first page
    page_end: int | None = None  # set when the block was merged across pages
    bbox: BBox | None = None
    table: TableData | None = None
    meta: dict[str, Any] = {}  # rule notes, e.g. {"merged_from": ["b0040", "b0041"]}


class Document(BaseModel):
    source_name: str
    source_sha256: str
    page_count: int
    title: str | None = None
    blocks: list[Block]  # already in READING ORDER
    warnings: list[str] = []


# --- Options (SPEC §8.1, §9.1) ---------------------------------------------


class ConvertOptions(BaseModel):
    """Options for `convert()`. Unknown fields are rejected to catch typos."""

    model_config = ConfigDict(extra="forbid")

    chunks: bool = False
    max_tokens: int = Field(default=800, gt=0)
    min_tokens: int = Field(default=64, gt=0)
    tokenizer: str = Field(default="cl100k_base", min_length=1)
    exclude_references: bool = False
    page_markers: bool = False
    front_matter: bool = True
    max_pages: int = Field(default=300, gt=0)
    disabled_rules: list[str] = []
    backend: str = Field(default="docling", min_length=1)

    @model_validator(mode="after")
    def _check_token_bounds(self) -> ConvertOptions:
        if self.min_tokens >= self.max_tokens:
            raise ValueError("min_tokens must be smaller than max_tokens")
        return self


# --- Chunk output (SPEC §8.2a, §8.3) ---------------------------------------

ChunkRole = Literal["front_matter", "abstract", "body", "acknowledgment", "references", "appendix"]

CHUNKS_SCHEMA_VERSION = "1.0"


class Chunk(BaseModel):
    chunk_id: int
    section_path: list[str]
    role: ChunkRole
    pages: list[int]
    types: list[BlockType]
    tokens: int
    oversized: bool = False
    block_ids: list[str]
    text: str


class GeneratorInfo(BaseModel):
    name: str = "caecilia-scribe"
    version: str
    backend: str


class SourceInfo(BaseModel):
    filename: str
    sha256: str
    pages: int


class DocumentInfo(BaseModel):
    title: str | None = None


class ChunkOptions(BaseModel):
    max_tokens: int
    min_tokens: int
    tokenizer: str
    exclude_references: bool


class ChunksFile(BaseModel):
    """Top-level schema of `<name>.chunks.json`."""

    schema_version: str = CHUNKS_SCHEMA_VERSION
    generator: GeneratorInfo
    source: SourceInfo
    document: DocumentInfo
    options: ChunkOptions
    chunks: list[Chunk]
    warnings: list[str] = []


# --- Result (SPEC §9.1) ----------------------------------------------------


class ConvertResult(BaseModel):
    markdown: str
    chunks: list[Chunk] | None = None
    document: Document
    warnings: list[str] = []
    options: ConvertOptions = ConvertOptions()

    def to_chunks_file(self) -> ChunksFile:
        """Build the `.chunks.json` model. Raises ValueError if chunks were not computed."""
        if self.chunks is None:
            raise ValueError("chunks were not computed; use ConvertOptions(chunks=True)")
        opts = self.options
        return ChunksFile(
            generator=GeneratorInfo(version=__version__, backend=opts.backend),
            source=SourceInfo(
                filename=self.document.source_name,
                sha256=self.document.source_sha256,
                pages=self.document.page_count,
            ),
            document=DocumentInfo(title=self.document.title),
            options=ChunkOptions(
                max_tokens=opts.max_tokens,
                min_tokens=opts.min_tokens,
                tokenizer=opts.tokenizer,
                exclude_references=opts.exclude_references,
            ),
            chunks=self.chunks,
            warnings=self.warnings,
        )

    def to_chunks_json(self) -> str:
        """Serialise chunks per SPEC §8.3 (UTF-8 kept as-is, 2-space indent, stable order)."""
        data = self.to_chunks_file().model_dump(mode="json")
        return json.dumps(data, ensure_ascii=False, indent=2)
