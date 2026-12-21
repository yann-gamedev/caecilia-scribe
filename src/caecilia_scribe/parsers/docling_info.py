# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""What `caecilia-scribe info` reports about Docling, without importing Docling (task 7.7).

Importing Docling takes seconds, so this module only reads package metadata and environment:

- the installed Docling version, from package metadata;
- where Docling's models live: `DOCLING_ARTIFACTS_PATH` when set (Docling's `artifacts_path`
  setting), otherwise the Hugging Face hub cache that Docling downloads its models into
  (`HF_HUB_CACHE`, `HF_HOME/hub` or `~/.cache/huggingface/hub`, as huggingface_hub resolves it).
"""

from __future__ import annotations

import os
from importlib import metadata
from pathlib import Path

ARTIFACTS_ENV = "DOCLING_ARTIFACTS_PATH"


def docling_version() -> str | None:
    """The installed Docling version, or None if Docling is not installed."""
    try:
        return metadata.version("docling")
    except metadata.PackageNotFoundError:
        return None


def model_dir() -> Path | None:
    """The folder Docling loads its models from, or None if it cannot be known."""
    artifacts = os.environ.get(ARTIFACTS_ENV)
    if artifacts:
        return Path(artifacts)
    try:
        from huggingface_hub import constants
    except ImportError:
        return None
    return Path(constants.HF_HUB_CACHE)
