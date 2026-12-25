# Changelog

Semua perubahan penting pada Caecilia Scribe dicatat di file ini.

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/), dan versi mengikuti [Semantic Versioning](https://semver.org/lang/id/). Rincian setiap keputusan ada di [`docs/DECISIONS.md`](docs/DECISIONS.md), dengan nomor D-xxx.

## [0.1.0] — 2026-12-25

Rilis pertama.

### Ditambahkan

- **Konversi PDF → Markdown** untuk PDF berbasis teks lewat Docling 2.159.1, dengan OCR mati (D-001, D-007, D-008).
- **Pascaproses delapan aturan** di atas representasi internal (IR). Setiap aturan bisa dimatikan dengan `--disable-rule` atau `ConvertOptions.disabled_rules`:
  - `unicode_norm`: normalisasi Unicode, ligatur, dan spasi;
  - `headers_footers`: membuang header, footer, nomor halaman, masthead jurnal di samping logo halaman 1, serta header berjalan yang salah label (D-011, D-012, D-035, D-038);
  - `caption_merge`: menyatukan caption yang baris keduanya terbaca sebagai heading (D-033);
  - `table_merge`: menyambung tabel yang terpotong halaman (D-013);
  - `float_order`: memindahkan tabel dan gambar ke posisi bacanya (D-015);
  - `hyphenation`: menyambung kata yang dipenggal tanpa merusak kata ulang (D-009);
  - `paragraph_merge`: menyambung paragraf yang terputus di batas kolom atau halaman;
  - `headings`: menyeragamkan level heading dan menentukan judul (D-012).
- **Renderer Markdown:**
  - front matter YAML;
  - tabel pipe, dengan header bertingkat diratakan;
  - catatan kaki `[^n]`;
  - rumus mentah bertanda `<!-- formula: raw -->`;
  - penanda halaman opsional (D-013, D-014).
- **Chunker untuk RAG**, ditulis sendiri:
  - potongan mengikuti batas bagian, dengan `section_path`, `role`, halaman, dan jumlah token (`cl100k_base`);
  - output `<nama>.chunks.json` skema 1.0;
  - opsi `exclude_references` (D-016–D-020, D-022).
- **API Python** `caecilia_scribe.convert()` dengan `ConvertOptions` dan `ConvertResult`. Output deterministik (D-003, D-004).
- **CLI** `caecilia-scribe`, dengan pesan berbahasa Indonesia (D-023–D-025):
  - `convert` untuk satu file atau satu folder, termasuk `--recursive`, `--chunks`, `--overwrite`, dan `--strict`;
  - `info` untuk versi dan lokasi model.
- **Benchmark** di `bench/` (D-026–D-038, D-041):
  - generator PDF sintetis;
  - lima metrik (`text_sim`, `heading_f1`, `table_cell_acc`, `noise_rate`, `order_score`);
  - runner untuk Scribe dan `docling_raw`, serta pembaca hasil AI eksternal;
  - alat bantu diff untuk koreksi ground truth;
  - `bench/REPORT.md`;
  - daftar 10 dokumen nyata beserta sumber dan lisensinya di `bench/manifest.yaml` (D-036).

### Keterbatasan yang diketahui

- Belum ada OCR. PDF hasil scan serta tabel dan rumus berbentuk gambar tidak terbaca.
- Rumus belum diubah ke LaTeX.
- Kata ulang berubah bunyi di luar daftar pengecualian bisa tergabung.
- Blok kode kehilangan baris baru.
- Penanda catatan kaki yang menempel pada angka tidak bisa dipisahkan.

[0.1.0]: https://github.com/yann-gamedev/caecilia-scribe/releases/tag/v0.1.0
