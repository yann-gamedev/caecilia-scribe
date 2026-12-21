# Fase 3 — Docling backend

**Tujuan:** PDF berbasis teks bisa diubah menjadi IR yang benar urutan dan tipenya.
**Rujukan:** SPEC §5.2, §5.3 · AGENTS.md §3.3

## Tugas

- [x] 3.1 Pelajari dokumentasi Docling versi yang di-pin: cara membuat converter PDF, opsi pipeline (OCR, struktur tabel), struktur dokumen hasil, urutan baca, provenance (halaman + bbox), dan data sel tabel. Ringkas temuannya di `DECISIONS.md` (D-00x).
- [x] 3.2 `parsers/docling_backend.py`: konfigurasi pipeline dengan OCR **mati**, struktur tabel **aktif**, enrichment **mati**. Converter dibuat sekali lalu dipakai ulang (lazy singleton).
- [x] 3.3 Pemetaan item Docling → `Block` sesuai tabel SPEC §5.2, termasuk tipe tak dikenal → `paragraph` + `meta.source_label`.
- [x] 3.4 Ambil `page` dan `bbox`, lalu normalisasi bbox ke 0..1 dengan `y0` = atas. **Perhatikan perbedaan titik asal koordinat** (PDF umumnya dari bawah).
- [x] 3.5 Petakan tabel ke `TableData` (baris, kolom, span, header).
- [x] 3.6 Isi `Document`: `source_name`, `source_sha256`, `page_count`, `title`. ID blok berurutan `b0001`, `b0002`, ….
- [x] 3.7 Deteksi kasus khusus SPEC §5.3: terenkripsi, rusak, terlalu panjang (`max_pages`), dan kemungkinan hasil scan (< 50 karakter/halaman → warning).
- [x] 3.8 `bench/runners/docling_raw.py`: export Markdown **bawaan** Docling tanpa pascaproses Scribe, untuk baseline benchmark.
- [x] 3.9 Test integrasi (`@pytest.mark.slow`) pada 3 fixture PDF: jumlah halaman benar, heading terdeteksi, minimal satu tabel terpetakan, urutan baca dua kolom benar pada fixture dua kolom.
- [x] 3.10 Test untuk PDF terenkripsi dan PDF rusak. Buat fixture kecilnya dengan library berlisensi permisif, misalnya `pypdf` sebagai dev dependency (minta izin dulu sesuai AGENTS.md §3.1).

## Selesai bila

- [x] `convert()` dengan backend Docling menghasilkan IR untuk semua PDF sintetis
- [x] Tidak ada import `docling` di luar `parsers/` (cek: `grep -r "import docling\|from docling" src/ | grep -v parsers/` kosong)
- [x] Baseline `docling_raw` tersimpan di `bench/results/docling_raw/`
- [x] Test lulus
