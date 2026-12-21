# AGENTS.md — Caecilia Scribe

Panduan wajib untuk semua coding agent (Claude Code, Codex, Gemini CLI, dll.) yang bekerja di repo ini. Baca file ini sampai habis sebelum mengerjakan apa pun.

---

## 1. Proyek ini apa

**Caecilia Scribe** adalah konverter PDF → Markdown open source yang hasilnya siap dibaca AI: struktur dokumen terjaga, noise dibuang, dan dokumen bisa dipotong menjadi chunk bermetadata untuk RAG. Fokus awal: jurnal ilmiah dan modul kuliah berbahasa Indonesia.

- Paket PyPI: `caecilia-scribe` · modul Python: `caecilia_scribe` · perintah CLI: `caecilia-scribe`
- Lisensi: Apache 2.0 · Pemilik: Christian Bagus Prasetya (`yann-gamedev`)

## 2. Sumber kebenaran

Urutan prioritas bila ada konflik:

1. **`docs/SPEC.md`**: perilaku teknis, skema, algoritma, aturan
2. **`docs/PRD.md`**: tujuan, ruang lingkup, prioritas
3. **`AGENTS.md`** (file ini): cara kerja
4. **`docs/phases/PHASE-*.md`**: daftar tugas per fase
5. **`docs/ROADMAP.md`**: hanya referensi. **Jangan dikerjakan** kecuali diminta.

Bila SPEC tidak menjawab sesuatu atau tampak salah: **berhenti dan tanya pemilik.** Jangan menebak. Setelah dijawab, catat keputusannya di `docs/DECISIONS.md` (format di §8).

## 3. ATURAN WAJIB

### 3.1 Lisensi
- Proyek berlisensi **Apache 2.0**. File `LICENSE` dan `NOTICE` tidak boleh diubah tanpa izin.
- **DILARANG** menambah dependency berlisensi AGPL/GPL/LGPL, terutama `PyMuPDF`, `fitz`, `pymupdf4llm`.
- Sebelum menambah dependency baru: cek lisensinya, tulis alasannya di `docs/DECISIONS.md`, lalu minta persetujuan pemilik.
- Setiap file `.py` baru diawali:
  ```python
  # Copyright 2026 Christian Bagus Prasetya
  # SPDX-License-Identifier: Apache-2.0
  ```

### 3.2 Arsitektur
- Pipeline: `ParserBackend → Postprocess → Renderer → Chunker` (SPEC §2).
- **Hanya `src/caecilia_scribe/parsers/` yang boleh meng-import `docling`.** Modul lain bekerja di atas IR (`models.py`).
- Pascaproses mengubah **IR**, tidak pernah memanipulasi string Markdown.
- Chunker ditulis sendiri. **Jangan memakai chunker bawaan Docling.**
- Logika inti tidak boleh `print`, membaca argumen CLI, atau menulis file. Yang boleh melakukan I/O hanya `cli.py`, `mcp_server.py`, dan `bench/`.
- Output harus **deterministik**: input dan opsi yang sama menghasilkan byte yang sama. Jangan memakai timestamp, `set` tak berurutan, atau angka acak di output.

### 3.3 Docling
- Versi Docling di-pin di `pyproject.toml`.
- Contoh API Docling di SPEC hanya menggambarkan maksud. **Verifikasi nama kelas dan opsi ke dokumentasi Docling versi yang di-pin** sebelum menulis kode.
- OCR selalu **mati** di MVP.

### 3.4 Data & hak cipta
- **Jangan pernah commit PDF jurnal nyata** atau ground truth-nya, kecuali `manifest.yaml` menyatakan lisensinya CC.
- Folder `bench/datasets/real/` dan `bench/gt/real-*` wajib ada di `.gitignore`.

### 3.5 Ruang lingkup
- Kerjakan hanya fase yang sedang aktif (§5). Jangan menambah fitur dari ROADMAP (OCR, vision model, web app, LaTeX, dll.).
- Jangan mengubah `docs/SPEC.md` atau `docs/PRD.md` tanpa persetujuan pemilik. Usulkan perubahannya, lalu tunggu.

### 3.6 Bahasa
- Kode, nama variabel, docstring, dan pesan commit: **bahasa Inggris**.
- Pesan CLI untuk pengguna: **bahasa Indonesia** (SPEC §9.2).
- Dokumen di `docs/`: bahasa Indonesia.

## 4. Lingkungan & perintah

Pemilik bekerja di **Windows 11**. Kode harus berjalan di Windows, macOS, dan Linux.

- Gunakan `pathlib.Path`, jangan menyusun path dengan string.
- Selalu tulis file dengan `encoding="utf-8"` dan `newline="\n"`.

| Tujuan | Perintah |
|---|---|
| Install dependency | `uv sync --all-extras` |
| Test cepat | `uv run pytest -m "not slow"` |
| Test lengkap | `uv run pytest` |
| Lint | `uv run ruff check .` |
| Format | `uv run ruff format .` |
| Coba CLI | `uv run caecilia-scribe convert tests/fixtures/<file>.pdf -o out/` |
| Benchmark | `uv run python bench/run.py` lalu `uv run python bench/report.py` |

## 5. Fase pengerjaan

| Fase | File | Isi | Versi |
|---|---|---|---|
| 0 | `docs/phases/PHASE-0-scaffolding.md` | Struktur repo, pyproject, tooling | v0.1 |
| 1 | `docs/phases/PHASE-1-ir-models.md` | IR, opsi, error, kerangka API | v0.1 |
| 2 | `docs/phases/PHASE-2-synthetic-data.md` | Generator PDF sintetis + fixture test | v0.1 |
| 3 | `docs/phases/PHASE-3-docling-backend.md` | Parser Docling → IR | v0.1 |
| 4 | `docs/phases/PHASE-4-postprocess.md` | Lima aturan pascaproses | v0.1 |
| 5 | `docs/phases/PHASE-5-renderer.md` | IR → Markdown | v0.1 |
| 6 | `docs/phases/PHASE-6-chunker.md` | Chunking, role, metadata, JSON | v0.1 |
| 7 | `docs/phases/PHASE-7-cli-api.md` | API `convert()` lengkap + CLI | v0.1 |
| 8 | `docs/phases/PHASE-8-benchmark.md` | Metrik, runner, laporan, data nyata | v0.1 |
| 9 | `docs/phases/PHASE-9-release-v0.1.md` | README, packaging, TestPyPI → PyPI | v0.1 |
| 10 | `docs/phases/PHASE-10-mcp-server.md` | MCP server + cache | v0.2 |

**Fase aktif** dicatat di `docs/phases/STATUS.md`. Kerjakan fase berurutan. Fase berikutnya baru boleh dimulai setelah semua kriteria selesai di fase sebelumnya tercentang **dan** pemilik menyetujuinya.

Tugas bertanda 🧑 adalah **tugas manusia** (pemilik). Agent tidak mengerjakannya. Agent cukup mengingatkan pemilik bila tugas tersebut menghalangi pekerjaan.

## 6. Alur kerja per tugas

1. Baca `docs/phases/STATUS.md` → buka file fase aktif → ambil **satu** tugas yang belum dicentang, sesuai urutan.
2. Baca bagian SPEC yang dirujuk tugas itu.
3. Tulis atau perbarui **test lebih dulu** bila tugasnya berupa logika (aturan, renderer, chunker, metrik).
4. Implementasikan sekecil mungkin sampai test lulus.
5. Jalankan `uv run ruff check .` dan `uv run pytest -m "not slow"`. Keduanya harus bersih.
6. Centang tugas di file fase (`- [ ]` → `- [x]`), dan perbarui `docs/phases/STATUS.md`.
7. Commit (format di §7). Satu tugas = satu commit, kecuali tugasnya sangat kecil.
8. Laporkan ke pemilik secara singkat: apa yang dikerjakan, file yang berubah, hasil test, dan pertanyaan bila ada.

Bila tugas ternyata terlalu besar: pecah jadi sub-tugas di file fase, beri tahu pemilik, lalu lanjutkan dari sub-tugas pertama.

## 7. Konvensi

- **Commit:** Conventional Commits, misalnya `feat(postprocess): add hyphenation rule`, `test(chunker): …`, `fix: …`, `docs: …`, `chore: …`.
- **Branch:** `phase-<n>-<nama-singkat>`, misalnya `phase-4-postprocess`. Merge ke `main` setelah fase disetujui.
- **Gaya kode:** type hints di semua fungsi publik; ruff sebagai standar; fungsi kecil dan murni bila memungkinkan.
- **Test:** nama file `test_<modul>.py`; test yang memanggil Docling diberi `@pytest.mark.slow`.

## 8. `docs/DECISIONS.md`

Setiap keputusan yang tidak tertulis di SPEC dicatat dengan format:

```markdown
## D-003 — Judul singkat (2026-12-22)
- Konteks: …
- Keputusan: …
- Disetujui: pemilik / menunggu
```

## 9. Yang tidak boleh dilakukan

- Menambah dependency tanpa izin, atau dependency (A)GPL dalam kondisi apa pun
- Meng-import Docling di luar `parsers/`
- Mengerjakan fitur ROADMAP
- Commit PDF jurnal nyata, API key, atau file `.env`
- Menonaktifkan, melewati (`skip`), atau melonggarkan test supaya lulus
- Mengubah SPEC/PRD/LICENSE/NOTICE tanpa izin
- Menyatakan tugas selesai tanpa menjalankan test dan lint
