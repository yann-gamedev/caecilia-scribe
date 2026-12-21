# Fase 7 — API & CLI lengkap

**Tujuan:** pengguna bisa memakai Scribe dari terminal dan dari kode Python.
**Rujukan:** SPEC §9.1, §9.2

## Tugas

- [x] 7.1 Finalisasi `api.py`: `convert()` menjalankan semua tahap dan mengumpulkan warnings dari semua tahap. Ekspor publik di `__init__.py`: `convert`, `ConvertOptions`, `ConvertResult`, `__version__`.
  - Dikerjakan: ekspor publik sudah ada sejak Fase 1. Setiap tahap menulis peringatan ke `Document.warnings` sesuai urutan pipeline (parser → pascaproses → chunker), dan `result.warnings` adalah salinannya. Test baru memastikan peringatan dari ketiga tahap sampai ke hasil dan ke JSON chunk.
- [x] 7.2 `caecilia-scribe convert INPUT` untuk file tunggal: tulis `<nama>.md` (dan `<nama>.chunks.json` bila `--chunks`) ke `--out` atau ke folder input.
- [x] 7.3 Semua opsi SPEC §9.2: `--chunks`, `--max-tokens`, `--min-tokens`, `--exclude-references`, `--page-markers`, `--no-front-matter`, `--recursive`, `--overwrite`, `--disable-rule` (bisa diulang), `--max-pages`, `--strict`, `-v/--verbose`.
- [x] 7.4 Mode folder: proses semua `.pdf` (rekursif bila `--recursive`), lewati output yang sudah ada kecuali `--overwrite`, kegagalan satu file tidak menghentikan file lain, ringkasan akhir (berhasil / dilewati / gagal).
  - Dikerjakan (D-023), 7.2–7.4:
    - dengan `--out`, mode folder mempertahankan struktur subfolder;
    - tanpa `--overwrite`, output yang sudah ada tidak pernah ditimpa, dan hanya output yang belum ada yang ditulis;
    - `--strict` tidak menulis output untuk PDF yang menghasilkan peringatan;
    - opsi diperiksa sebelum parsing;
    - exit code 0/1/2/3 sudah diterapkan.

    Diuji dengan 22 test `CliRunner` dan dengan Docling sungguhan pada tiga fixture PDF; output CLI byte-identik dengan `convert()`.
  - Temuan untuk 7.6: progress bar Docling `Loading weights …` masih tampil tanpa `--verbose`.
- [x] 7.5 Exit code sesuai SPEC: 0 / 1 / 2 / 3. `--strict` mengubah warning menjadi gagal.
- [x] 7.6 Pesan pengguna dalam bahasa Indonesia; detail teknis hanya muncul dengan `--verbose`.
- [x] 7.7 `caecilia-scribe info`: versi, backend, versi Docling, lokasi cache model Docling bila bisa diketahui.
  - Dikerjakan (D-024), 7.5–7.7:
    - exit code diuji untuk semua kasus;
    - tanpa `--verbose`, log, peringatan, dan progress bar pustaka disembunyikan selama perintah berjalan, lalu pengaturannya dikembalikan;
    - `--verbose` menampilkan semuanya beserta durasi per PDF;
    - `info` membaca versi dan lokasi model tanpa meng-import Docling.
  - Batasan: pesan bawaan Click/Typer (mis. nilai opsi yang salah tipe) tetap berbahasa Inggris.
- [x] 7.8 Test CLI dengan `typer.testing.CliRunner` dan fake backend: file tunggal, folder, overwrite, exit code, `--strict`.
- [x] 7.9 Uji manual di Windows: path dengan spasi dan karakter non-ASCII (mis. `Jurnal Ilmiah – Edisi 2.pdf`).
  - 7.8: `tests/unit/test_cli.py` mencakup file tunggal, folder, `--overwrite` (file tunggal dan folder), semua exit code, `--strict`, mode senyap/`--verbose`, `info`, dan path dengan spasi/non-ASCII. Total 47 test.
  - 7.9 (D-025): uji manual di Windows 11 menemukan crash. Bila output dialihkan ke file, nama PDF berisi `Ğ`/`日本` membuat CLI gagal dengan `UnicodeEncodeError`. Sudah diperbaiki: karakter yang tidak bisa ditulis konsol dicetak `?`. Uji ulang dengan Docling sungguhan berhasil, baik output ke layar maupun dialihkan, dan nama file output benar.

## Selesai bila

- [x] Semua contoh perintah di SPEC §9.2 berjalan (`convert` dengan semua opsi dan `info` diuji dengan Docling sungguhan; `mcp` adalah v0.2, Fase 10)
- [x] Test lulus, termasuk uji path Windows (507 test, termasuk `slow`)
