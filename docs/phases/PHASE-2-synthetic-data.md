# Fase 2 — Data sintetis & fixture

**Tujuan:** punya PDF uji dengan jawaban benar yang pasti, sebelum menyentuh parser.
**Rujukan:** SPEC §10.1, §10.2, §11

## Tugas

- [ ] 2.1 Tentukan alat konversi Markdown → PDF: Typst (disarankan, ringan dan bisa dua kolom) atau Pandoc + Typst. Catat keputusannya di `DECISIONS.md`. Alat ini hanya dipakai oleh `bench/`, bukan dependency paket.
- [ ] 2.2 Buat 3 template Typst: `single-column`, `two-column-journal` (header nama jurnal + nomor halaman di footer), dan `long-table` (tabel melintasi halaman).
- [ ] 2.3 `bench/build_synthetic.py`: membaca `bench/datasets/synthetic/src/<id>.md` + nama template dari front matter → membuat `pdf/<id>.pdf` dan menyalin Markdown asal ke `bench/gt/<id>.md`.
- [ ] 2.4 Tulis minimal **10** dokumen sumber sintetis berbahasa Indonesia yang mencakup:
  - heading bernomor (1., 2.1, 2.1.1) dan heading kata kunci (PENDAHULUAN, HASIL DAN PEMBAHASAN, DAFTAR PUSTAKA)
  - paragraf panjang yang terpotong kolom/halaman
  - kata ulang (`buku-buku`) dan kata panjang yang akan terpenggal
  - tabel sederhana, tabel dengan sel gabungan, tabel panjang
  - daftar butir, footnote, caption gambar, rumus sederhana
  - abstrak dwibahasa dan daftar pustaka
- [ ] 2.5 Isi `bench/manifest.yaml` untuk ke-10 dokumen sintetis, termasuk `features`.
- [ ] 2.6 Salin 3 PDF sintetis terkecil ke `tests/fixtures/` (dipakai test integrasi).
- [ ] 2.7 Buat fixture IR JSON buatan tangan di `tests/fixtures/ir/` untuk test fase 4–6: header/footer berulang, kata terpotong, paragraf lintas halaman, heading campuran, dan bagian Daftar Pustaka.

## Selesai bila

- [ ] `uv run python bench/build_synthetic.py` membangun ulang semua PDF tanpa error
- [ ] 10 PDF sintetis + ground truth tersedia, manifest lengkap
- [ ] Fixture IR JSON bisa dimuat oleh fake backend dari Fase 1
