# Fase 9 — Rilis v0.1.0

**Tujuan:** Caecilia Scribe terbit di PyPI dan siap dipakai orang lain.
**Rujukan:** SPEC §12, §13 · PRD §10

## Tugas

- [x] 9.1 README lengkap:
  - deskripsi dan alasan proyek ini ada
  - instalasi (`pip install caecilia-scribe`), termasuk catatan bahwa Docling mengunduh model pada pemakaian pertama
  - contoh CLI dan API Python
  - contoh sebelum/sesudah dan contoh `chunks.json`
  - tabel benchmark dari `REPORT.md`
  - keterbatasan (belum ada OCR, rumus masih mentah, kata ulang berubah bunyi)
  - bagian **Lisensi & Kredit**: Apache 2.0, wajib menyertakan `NOTICE`
  - Catatan: contoh sebelum/sesudah dan `chunks.json` memakai PDF sintetis `syn-002` (bukan jurnal nyata, aman ditampilkan). Tabel benchmark diambil dari `bench/REPORT.md` (D-034/D-035). Keterbatasan ditambah dua dari temuan sebelumnya: blok kode kehilangan baris baru (D-007) dan penanda catatan kaki (D-015). Kredit Docling (MIT) dicek dari metadata paket.
- [x] 9.2 `CHANGELOG.md` dengan entri v0.1.0.
  - Catatan: format Keep a Changelog, berbahasa Indonesia, merujuk nomor D-xxx. Tanggal entri 2026-12-22; sesuaikan bila publish ke PyPI (9.9) jatuh di hari lain.
- [x] 9.3 Pastikan `LICENSE` dan `NOTICE` masuk ke wheel dan sdist: `uv build`, lalu periksa isi arsipnya.
  - Catatan: wheel menyimpan keduanya di `dist-info/licenses/` dan METADATA mencantumkan `License-Expression: Apache-2.0` serta dua `License-File`. sdist berisi `LICENSE`, `NOTICE`, `PKG-INFO`, `README.md`, `pyproject.toml`, dan `src/`. Tidak ada PDF, `bench/`, `tests/`, atau `__pycache__`. Link relatif di README diganti URL GitHub absolut, karena README juga tampil di halaman PyPI.
- [x] 9.4 Ubah versi ke `0.1.0`.
  - Catatan: versi hanya ditulis di `pyproject.toml`; `_version.py` membacanya dari metadata paket. `uv.lock` ikut diperbarui. `caecilia-scribe --version` menampilkan `0.1.0`, dan test lengkap lulus (612). Classifier `Development Status :: 2 - Pre-Alpha` dibiarkan.
- [ ] 9.5 Jalankan seluruh checklist SPEC §13, laporkan hasilnya per butir.
- [ ] 🧑 9.6 Buat akun pypi.org dan test.pypi.org, aktifkan 2FA, buat API token.
- [ ] 🧑 9.7 Publish ke TestPyPI: `uv publish --publish-url https://test.pypi.org/legacy/`.
- [ ] 9.8 Uji instalasi dari TestPyPI di virtualenv baru (Windows): `caecilia-scribe convert` pada satu PDF sintetis.
- [ ] 🧑 9.9 Publish ke PyPI: `uv publish`.
- [ ] 🧑 9.10 Tag `v0.1.0` dan buat GitHub Release berisi ringkasan + cuplikan benchmark.

## Selesai bila

- [ ] `pip install caecilia-scribe` di mesin bersih berhasil dan CLI berjalan
- [ ] Semua butir SPEC §13 tercentang
