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
  - Susulan (2026-12-24): tampilan README dipercantik atas permintaan pemilik: banner, diagram alur (`docs/assets/*.svg`), badge, navigasi, tabel fitur, dan contoh JSON yang bisa dilipat (D-037). Gambar memakai URL `main`, jadi baru tampil setelah branch ini di-merge dan di-push.
- [x] 9.2 `CHANGELOG.md` dengan entri v0.1.0.
  - Catatan: format Keep a Changelog, berbahasa Indonesia, merujuk nomor D-xxx. Tanggal entri 2026-12-22; sesuaikan bila publish ke PyPI (9.9) jatuh di hari lain.
- [x] 9.3 Pastikan `LICENSE` dan `NOTICE` masuk ke wheel dan sdist: `uv build`, lalu periksa isi arsipnya.
  - Catatan: wheel menyimpan keduanya di `dist-info/licenses/` dan METADATA mencantumkan `License-Expression: Apache-2.0` serta dua `License-File`. sdist berisi `LICENSE`, `NOTICE`, `PKG-INFO`, `README.md`, `pyproject.toml`, dan `src/`. Tidak ada PDF, `bench/`, `tests/`, atau `__pycache__`. Link relatif di README diganti URL GitHub absolut, karena README juga tampil di halaman PyPI.
- [x] 9.4 Ubah versi ke `0.1.0`.
  - Catatan: versi hanya ditulis di `pyproject.toml`; `_version.py` membacanya dari metadata paket. `uv.lock` ikut diperbarui. `caecilia-scribe --version` menampilkan `0.1.0`, dan test lengkap lulus (612). Classifier `Development Status :: 2 - Pre-Alpha` dibiarkan.
- [x] 9.5 Jalankan seluruh checklist SPEC §13, laporkan hasilnya per butir.
  - Hasil (2026-12-22, versi `0.1.0`):

    | Butir SPEC §13 | Hasil | Bukti |
    |---|---|---|
    | `convert` untuk file tunggal dan folder di Windows dan Linux | ✅ | Diuji di GitHub Actions pada 2026-12-25 (D-039): file tunggal dan folder berhasil di Windows dan Linux, dengan Python 3.10 dan 3.13. Sebelumnya hanya diuji di Windows 11. |
    | Aturan pascaproses + unit test lulus | ✅ | Kelima aturan SPEC ditambah tiga aturan tambahan (D-013, D-015, D-033), masing-masing punya file test. 612 test lulus. Kasus wajib SPEC §11 ada. Cakupan `postprocess/`, `render/`, dan `chunking/` 99% (target ≥ 80%). |
    | `--chunks` menghasilkan JSON sesuai §8.3 | ✅ | Kunci tingkat atas, `generator`, `source`, `document`, `options`, dan setiap chunk sama persis dengan §8.3. `chunk_id` berurutan dari 0, `pages` unik dan terurut, token ≤ `max_tokens` kecuali `oversized`, dan ditulis dengan `ensure_ascii=False` indentasi 2. |
    | PDF terenkripsi, rusak, dan hasil scan ditangani dengan pesan jelas | ✅ | Terenkripsi: "PDF terenkripsi atau dilindungi kata sandi …", kode 2. Rusak: "PDF rusak atau tidak bisa dibaca …", kode 2. Scan: peringatan "PDF tampaknya hasil scan; OCR belum didukung.", kode 0. |
    | Benchmark ≥ 10 sintetis + ≥ 4 nyata, GT nyata boleh draf | ✅ | 10 sintetis + 4 nyata dengan GT draf yang ditandai di `bench/REPORT.md`. Butir SPEC ini disesuaikan pada 2026-12-25 (D-041); semula meminta ≥ 10 dokumen nyata yang sudah dikoreksi. |
    | Rata-rata `text_sim`, `heading_f1`, dan `noise_rate` Scribe lebih baik dari `docling_raw` | ✅ | 0,961 vs 0,873; 0,925 vs 0,535; 0,000 vs 0,002 (`bench/REPORT.md`). |
    | `LICENSE` dan `NOTICE` di repo dan masuk wheel/sdist | ✅ | Lihat 9.3. |
    | Tidak ada dependency AGPL/GPL | ✅ | Metadata lisensi 129 paket di lingkungan `uv sync --all-extras` diperiksa dengan `importlib.metadata`, tanpa menambah dependency: tidak ada GPL, AGPL, atau LGPL, dan tidak ada yang lisensinya tidak diketahui. `fitz` dan `pymupdf` tidak terpasang. |
    | README lengkap | ✅ | Lihat 9.1. |
    | Terbit di PyPI | ✅ | Versi 0.1.0 terbit 2026-12-28: https://pypi.org/project/caecilia-scribe/ |
  - Build ulang (2026-12-25): tanggal changelog disesuaikan, dan tautan `Homepage` (halaman proyek) serta `Changelog` ditambahkan ke metadata. `twine check --strict` lulus untuk wheel dan sdist. Wheel dipasang di virtualenv bersih (Windows, Python 3.13) dengan dependency terbaru, bukan dari `uv.lock`; CLI mengonversi `syn-001` dan `syn-002`, dan hasil `syn-002` identik dengan hasil di lingkungan proyek.
- [x] 🧑 9.6 Buat akun pypi.org dan test.pypi.org, aktifkan 2FA, buat API token.
- [x] 🧑 9.7 Publish ke TestPyPI: `uv publish --publish-url https://test.pypi.org/legacy/`.
- [x] 9.8 Uji instalasi dari TestPyPI di virtualenv baru (Windows): `caecilia-scribe convert` pada satu PDF sintetis.
  - Hasil (2026-12-28): SHA-256 wheel dan sdist di TestPyPI sama dengan `dist/`. Wheel dipasang dari TestPyPI di virtualenv baru (Windows, Python 3.13), dengan dependency dari PyPI. `convert --chunks` pada `syn-002` berhasil dan hasilnya identik dengan hasil di lingkungan proyek.
- [x] 🧑 9.9 Publish ke PyPI: `uv publish`.
  - Hasil (2026-12-28): SHA-256 wheel dan sdist di PyPI sama dengan `dist/`. `pip install caecilia-scribe` di virtualenv baru (Windows, Python 3.13) berhasil, dan `convert --chunks` pada `syn-002` identik dengan hasil di lingkungan proyek. Perintah instal di halaman proyek diganti ke PyPI, dan README mendapat badge versi.
- [x] 🧑 9.10 Tag `v0.1.0` dan buat GitHub Release berisi ringkasan + cuplikan benchmark.
  - Hasil (2026-12-28): dikerjakan agent atas izin pemilik. Tag `v0.1.0` ada di commit `9718b22`, dan CI-nya hijau. Release memuat wheel dan sdist yang sama dengan di PyPI: https://github.com/yann-gamedev/caecilia-scribe/releases/tag/v0.1.0
- [x] 9.11 Tambahan atas permintaan pemilik: halaman proyek statis di `site/` (D-040).
  - Catatan: diperiksa di lebar 1280 dan 375 piksel. Diterbitkan lewat GitHub Pages atas persetujuan pemilik (2026-12-25).

## Selesai bila

- [x] `pip install caecilia-scribe` di mesin bersih berhasil dan CLI berjalan
- [x] Semua butir SPEC §13 tercentang
