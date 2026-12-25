# Fase 8 — Benchmark

**Tujuan:** kualitas Scribe terukur dan bisa dibandingkan dengan Docling mentah serta AI lain.
**Rujukan:** SPEC §10.3–§10.6 · PRD §9 (risiko ground truth)

## Tugas

- [x] 8.1 `bench/metrics.py`: `text_sim`, `heading_f1`, `table_cell_acc`, `noise_rate`, `order_score` (SPEC §10.5). Setiap metrik punya unit test dengan contoh kecil yang skornya sudah diketahui.
  - Catatan: pembaca Markdown ada di `bench/mdparse.py`; detail tiap metrik di D-026. Test: `tests/unit/bench/`.
- [x] 8.2 `bench/run.py --systems scribe,docling_raw`: jalankan sistem lokal untuk semua dokumen di manifest, lalu simpan hasil ke `bench/results/<sistem>/<id>.md`.
- [x] 8.3 Dukungan sistem eksternal: baca file yang sudah ada di `bench/results/gemini|chatgpt|claude/` tanpa menjalankan apa pun.
  - Catatan 8.2–8.3: manifest dan lokasi file di `bench/benchlib.py`; detail di D-027. Uji nyata: 10 PDF sintetis × 2 sistem dalam ±3 menit, hasil `docling_raw` identik dengan sebelumnya, hasil `scribe` identik dengan CLI.
- [x] 8.4 `bench/report.py` → `bench/REPORT.md`: tabel skor sistem × metrik, rata-rata per `features`, 5 dokumen dengan skor terburuk.
  - Catatan: detail di D-028. Diuji pada 10 dokumen sintetis di luar repo. `REPORT.md` pertama dibuat di 8.9.
- [x] 🧑 8.5 Pilih 10–20 PDF jurnal dari Drive dengan fitur beragam (dua kolom, tabel, rumus, abstrak dwibahasa). Letakkan di `bench/datasets/real/` dan catat di `manifest.yaml` beserta lisensinya.
  - Progres (2026-12-21): 4 PDF masuk sebagai `real-001`–`real-004` (D-031). Target 10–20 dokumen.
  - Susulan bebas (D-034): tambahan jurnal bisa masuk kapan saja dan tidak menghalangi Fase 9.
  - Selesai (2026-12-24): atas permintaan pemilik, agent menambah 6 artikel berlisensi CC sebagai `real-005`–`real-010`, sehingga totalnya 10 (D-036). `source_url` `real-001`–`real-003` juga sudah diisi.
- [ ] 🧑 8.6 Konversi PDF nyata dengan Gemini, ChatGPT, dan Claude memakai **prompt yang sama** (tulis prompt-nya di `bench/PROMPT.md`), lalu simpan hasilnya di `bench/results/<sistem>/`.
  - Progres (2026-12-21): Gemini dan ChatGPT sudah ada untuk `real-001`, `real-003`, `real-004`. Belum ada: semua hasil Claude dan `real-002`. Hasil ChatGPT tidak mengikuti format `PROMPT.md` (D-031).
  - Susulan bebas (D-034): hasil ChatGPT dan Claude dilengkapi setelah layanan normal.
- [x] 8.7 `bench/diff_helper.py`: tampilkan bagian yang berbeda di antara ketiga output AI, untuk membantu koreksi manual.
  - Catatan: detail di D-029. Prompt untuk 8.6 ada di `bench/PROMPT.md` (disetujui).
- [ ] 🧑 8.8 Koreksi manual bagian yang berbeda ke PDF asli, lalu simpan sebagai `bench/gt/real-<id>.md`.
  - Catatan: tabel yang di PDF berupa gambar (mis. `real-002`, `real-003`) tetap ditulis di GT sebagai tabel pipe (D-032).
  - Progres (2026-12-22): agent menyusun draf GT `real-001`–`real-004` (`status: draft`, catatan di `bench/gt/real-<id>.notes.md`). Pemeriksaan pemilik menjadi susulan bebas (D-034).
  - Progres (2026-12-24): `real-005`–`real-010` belum punya GT, jadi `report.py` melewatinya.
- [x] 8.9 Jalankan benchmark penuh dan buat `REPORT.md` pertama.
  - Catatan: 14 dokumen (10 sintetis, 4 nyata dengan GT draf). `report.py` kini mencantumkan GT draf di bagian atas laporan. Hasil dan bias GT draf di D-034.
- [x] 8.10 Bila Scribe kalah dari `docling_raw` pada metrik tertentu: analisis penyebabnya, usulkan perbaikan, tunggu persetujuan pemilik, lalu kerjakan.
  - Progres (2026-12-22): temuan run sementara, caption dua baris yang baris keduanya terbaca sebagai heading, sudah diperbaiki atas permintaan pemilik dengan aturan ke-8 `caption_merge` (D-033).
  - Hasil 8.9: rata-rata Scribe tidak kalah dari `docling_raw` pada metrik mana pun. Temuan masthead `real-002` dicatat sebagai usulan di D-034.
  - Susulan (2026-12-22): masthead halaman 1 dibuang oleh `headers_footers` atas permintaan pemilik (D-035). `REPORT.md` diperbarui.
  - Susulan (2026-12-24): header berjalan yang salah label di `real-006` dan `real-007` dibuang oleh `headers_footers` atas permintaan pemilik (D-038).

## Selesai bila

- [x] Benchmark berjalan pada ≥ 10 dokumen sintetis + semua dokumen nyata yang tersedia (4), dengan GT draf (disesuaikan dari "≥ 10 dokumen nyata yang sudah dikoreksi", D-034)
- [x] Rata-rata `text_sim` dan `heading_f1` Scribe lebih baik dari `docling_raw`, dan `noise_rate` Scribe tidak lebih buruk (≤) (D-030)
- [x] Tidak ada PDF nyata atau ground truth nyata yang ter-commit (cek `git status` dan `.gitignore`)
