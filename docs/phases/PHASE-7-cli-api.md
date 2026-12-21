# Fase 7 — API & CLI lengkap

**Tujuan:** pengguna bisa memakai Scribe dari terminal dan dari kode Python.
**Rujukan:** SPEC §9.1, §9.2

## Tugas

- [x] 7.1 Finalisasi `api.py`: `convert()` menjalankan semua tahap dan mengumpulkan warnings dari semua tahap. Ekspor publik di `__init__.py`: `convert`, `ConvertOptions`, `ConvertResult`, `__version__`.
  - Dikerjakan: ekspor publik sudah ada sejak Fase 1. Setiap tahap menulis peringatan ke `Document.warnings` sesuai urutan pipeline (parser → pascaproses → chunker), dan `result.warnings` adalah salinannya. Test baru memastikan peringatan dari ketiga tahap sampai ke hasil dan ke JSON chunk.
- [ ] 7.2 `caecilia-scribe convert INPUT` untuk file tunggal: tulis `<nama>.md` (dan `<nama>.chunks.json` bila `--chunks`) ke `--out` atau ke folder input.
- [ ] 7.3 Semua opsi SPEC §9.2: `--chunks`, `--max-tokens`, `--min-tokens`, `--exclude-references`, `--page-markers`, `--no-front-matter`, `--recursive`, `--overwrite`, `--disable-rule` (bisa diulang), `--max-pages`, `--strict`, `-v/--verbose`.
- [ ] 7.4 Mode folder: proses semua `.pdf` (rekursif bila `--recursive`), lewati output yang sudah ada kecuali `--overwrite`, kegagalan satu file tidak menghentikan file lain, ringkasan akhir (berhasil / dilewati / gagal).
- [ ] 7.5 Exit code sesuai SPEC: 0 / 1 / 2 / 3. `--strict` mengubah warning menjadi gagal.
- [ ] 7.6 Pesan pengguna dalam bahasa Indonesia; detail teknis hanya muncul dengan `--verbose`.
- [ ] 7.7 `caecilia-scribe info`: versi, backend, versi Docling, lokasi cache model Docling bila bisa diketahui.
- [ ] 7.8 Test CLI dengan `typer.testing.CliRunner` dan fake backend: file tunggal, folder, overwrite, exit code, `--strict`.
- [ ] 7.9 Uji manual di Windows: path dengan spasi dan karakter non-ASCII (mis. `Jurnal Ilmiah – Edisi 2.pdf`).

## Selesai bila

- [ ] Semua contoh perintah di SPEC §9.2 berjalan
- [ ] Test lulus, termasuk uji path Windows
