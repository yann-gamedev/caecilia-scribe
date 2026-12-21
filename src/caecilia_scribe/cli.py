# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Command-line interface for Caecilia Scribe (user messages in Indonesian, SPEC §9.2)."""

import typer

from caecilia_scribe import __version__

DEFAULT_BACKEND = "docling"

app = typer.Typer(
    name="caecilia-scribe",
    help="Konversi PDF menjadi Markdown yang siap dibaca AI.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"caecilia-scribe {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        help="Tampilkan versi lalu keluar.",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """Konversi PDF menjadi Markdown yang siap dibaca AI."""


@app.command()
def info() -> None:
    """Tampilkan versi dan backend parser."""
    typer.echo(f"caecilia-scribe {__version__}")
    typer.echo(f"Backend: {DEFAULT_BACKEND}")
