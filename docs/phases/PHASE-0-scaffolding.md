# Fase 0 — Scaffolding

**Tujuan:** repo siap dikerjakan. Ada struktur folder, tooling, dan CLI kosong yang bisa dijalankan.
**Rujukan:** SPEC §1, §3, §12 · AGENTS.md §3.1, §4

## Tugas

- [x] 🧑 Buat repo GitHub `yann-gamedev/caecilia-scribe` dengan lisensi Apache 2.0 (GitHub otomatis membuat `LICENSE`).
- [x] 🧑 Pastikan `NOTICE`, `docs/PRD.md`, `docs/SPEC.md`, `docs/ROADMAP.md`, `AGENTS.md`, dan `docs/phases/` sudah ada di repo.
- [x] 0.1 Inisialisasi proyek `uv` dengan *src layout*: `src/caecilia_scribe/`.
- [x] 0.2 Tulis `pyproject.toml`:
  - `name = "caecilia-scribe"`, `version = "0.1.0.dev0"`, `requires-python = ">=3.10"`
  - `license = "Apache-2.0"`, `license-files = ["LICENSE", "NOTICE"]`
  - Dependency inti: `docling` (pin versi stabil terbaru), `pydantic>=2`, `typer`, `tiktoken`
  - Extras: `mcp`, `bench` (`rapidfuzz`, `pyyaml`), `dev` (`pytest`, `ruff`)
  - `[project.scripts] caecilia-scribe = "caecilia_scribe.cli:app"`
  - Marker pytest `slow`
- [x] 0.3 Buat semua folder dan file kosong sesuai SPEC §3, masing-masing dengan header lisensi.
- [x] 0.4 `src/caecilia_scribe/__init__.py`: ekspor `__version__`, dibaca dari metadata paket.
- [x] 0.5 `cli.py`: aplikasi Typer dengan perintah `info` yang menampilkan versi. `caecilia-scribe --version` juga berfungsi.
- [x] 0.6 `.gitignore`: Python standar, `.venv/`, `out/`, `bench/datasets/real/`, `bench/gt/real-*`, `bench/results/`, `.env`.
- [x] 0.7 Konfigurasi ruff di `pyproject.toml` (line length 100, aturan dasar + isort).
- [x] 0.8 `tests/test_smoke.py`: import paket dan cek `__version__` tidak kosong.
- [x] 0.9 Buat `docs/DECISIONS.md` berisi D-001: versi Docling yang di-pin dan alasannya.
- [x] 0.10 README sementara: satu paragraf deskripsi + "status: dalam pengembangan".

## Selesai bila

- [x] `uv sync --all-extras` berhasil di Windows
- [x] `uv run caecilia-scribe info` menampilkan versi
- [x] `uv run pytest` dan `uv run ruff check .` bersih
- [x] Tidak ada dependency (A)GPL (cek dengan `uv run pip-licenses` atau sejenisnya; catat hasilnya di PR)
