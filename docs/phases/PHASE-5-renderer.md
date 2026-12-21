# Fase 5 — Renderer Markdown

**Tujuan:** IR bersih → Markdown GFM yang rapi dan deterministik.
**Rujukan:** SPEC §7

## Tugas

- [x] 5.1 `render/markdown.py`: title, heading, paragraph, list_item (pertahankan penomoran `1.` / `a.`), code.
- [x] 5.2 Tabel GFM: baris header, sel gabungan diulang + `meta.complex = true`, escape `|`, baris baru di sel → spasi.
- [x] 5.3 Figure (`![Gambar](figure-<page>-<n>)`) dan caption tabel/gambar (`*caption*` langsung di bawahnya).
- [x] 5.4 Formula: blok `$$ … $$` + komentar `<!-- formula: raw -->`.
- [x] 5.5 Footnote dikumpulkan di akhir di bawah `## Catatan Kaki`.
- [x] 5.6 Opsi `page_markers` (`<!-- page: N -->`) dan `front_matter` YAML (SPEC §7). Nilai string di YAML harus di-escape dengan benar (judul bisa berisi tanda kutip).
- [x] 5.7 Normalisasi akhir: satu baris kosong antarblok, `\n` sebagai line ending, diakhiri tepat satu newline.
- [x] 5.8 Snapshot test: fixture IR → bandingkan dengan `tests/fixtures/expected/*.md`.
- [x] 5.9 Test determinisme: render dua kali → byte identik.
- [x] 5.10 Sambungkan renderer ke `convert()`. `ConvertResult.markdown` kini terisi.
- [x] 5.11 Aturan pascaproses `table_merge` untuk tabel yang terpotong halaman (temuan 4.8e, D-013).
- [x] 5.12 Catatan kaki GFM dengan tautan `daerah[^1]` (temuan 4.8g, D-013).

### Hasil uji PDF sintetis (2026-12-21)

Kesepuluh PDF sintetis dikonversi lewat `convert()`. Semua hasil Markdown lolos dibaca ulang `markdown-it-py`, dan strukturnya (heading, tabel, kode, rumus, gambar) cocok dengan IR.

Kemiripan kata dengan ground truth:

- 1,000: syn-003 dan syn-008
- 0,998–0,999: syn-002, syn-005 (tabel 41 baris sekarang utuh), dan syn-010

Selisih yang tersisa:

- **Format yang berbeda dari ground truth:** rumus ditulis mentah (sesuai SPEC), grid table Pandoc di ground truth syn-006, dan judul `## Catatan Kaki`.
- **Dua temuan di bawah ini.**

- [x] 5.13 **Aturan `float_order` (D-015).** Docling meletakkan tabel yang tidak selebar halaman (posisinya di tengah) di akhir alur halaman.
  - syn-001: tabel `3. Ringkasan` keluar sesudah `4. Latihan`.
  - syn-009: tabel `3. Jadwal Penyusunan` keluar sesudah `LAMPIRAN`.
  - Usulan: langkah koreksi urutan untuk tabel dan gambar (beserta captionnya). Bila di halaman yang sama ada blok sebelumnya dalam urutan baca yang sekolom dan letaknya seluruhnya *di bawah* tabel, tabel dipindah tepat sebelum blok pertama semacam itu.
  - Dikerjakan sebagai aturan pascaproses ke-7 `float_order`, setelah `table_merge`. "Sekolom" diukur per belahan halaman, karena bbox heading pendek tidak bertumpang-tindih dengan tabel di tengah. Hasil: hanya tabel syn-001 dan syn-009 yang dipindah, dan keduanya kini tepat di bawah headingnya.
- [x] 5.14 **Keterbatasan (D-015).** Penanda catatan kaki yang menempel pada angka (`2025` + `2` → `20252.`, syn-004) tidak bisa dipisahkan dengan aman, karena Docling tidak menandai superskrip. Dibiarkan dan dicatat di README.

## Selesai bila

- [x] Semua snapshot test lulus
- [x] Markdown hasil PDF sintetis lolos dibaca ulang oleh parser Markdown standar (mis. `markdown-it-py` di test, sebagai dev dependency bila disetujui)
- [x] Cakupan `render/` ≥ 80% (99%)
