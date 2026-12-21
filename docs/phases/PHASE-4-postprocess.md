# Fase 4 — Pascaproses

**Tujuan:** lima aturan pembersih IR, masing-masing teruji dan bisa dimatikan.
**Rujukan:** SPEC §6.1–§6.5, §11

Kerjakan satu aturan per commit. Test ditulis **sebelum** implementasi, memakai fixture IR (tanpa Docling).

## Tugas

- [x] 4.1 `postprocess/pipeline.py`: jalankan aturan berurutan sesuai SPEC §6; lewati aturan di `opts.disabled_rules`; validasi bahwa ID aturan yang diberikan ada.
- [x] 4.2 `unicode_norm` (SPEC §6.1). Test: ligatur, soft hyphen, spasi ganda, blok kosong terhapus.
- [x] 4.3 `headers_footers` (SPEC §6.2). Test wajib:
  - header jurnal di 10 dari 12 halaman terbuang
  - kalimat isi yang kebetulan berada di zona atas di 1 halaman **tidak** terbuang
  - pola nomor halaman ("Halaman 3", "- 3 -", "3 | Jurnal …") terbuang
  - warning muncul bila > 30% blok terbuang
- [x] 4.4 `hyphenation` (SPEC §6.3). Test wajib:
  - `buku-\nbuku` → `buku-buku`; `buku-` + `bukunya` → `buku-bukunya`
  - `pengem-\nbangan` → `pengembangan`
  - `non-\nformal` → `non-formal`
  - daftar pengecualian (`sayur-mayur`, `bolak-balik`) dipertahankan
- [x] 4.5 `paragraph_merge` (SPEC §6.4). Test: paragraf lintas halaman tergabung dengan `page_end` dan `meta.merged_from`; tidak menggabung melewati heading/tabel; tidak menggabung bila A diakhiri titik.
- [x] 4.6 `headings` (SPEC §6.5). Test: `2.1 Data` → level 3; `HASIL DAN PEMBAHASAN` → level 2; angka Romawi; tidak ada lompatan level; hanya satu `title`; teks huruf besar tidak diubah.
- [x] 4.7 Sambungkan pipeline ke `convert()`.
- [x] 4.8 Jalankan semua PDF sintetis, lalu bandingkan manual 3 hasil dengan ground truth. Catat masalah yang ditemukan sebagai tugas perbaikan di file ini.

### Hasil 4.8 (2026-12-21)

Kesepuluh PDF sintetis dikonversi lewat `convert()`. Tiga di antaranya dibandingkan kata demi kata dengan ground truth:

- syn-002: kemiripan kata 0,988
- syn-003: kemiripan kata 1,000
- syn-008: kemiripan kata 0,993

Selisih yang tersisa ada di bagian yang memang baru dikerjakan renderer di Fase 5 (tabel, butir daftar, catatan kaki) dan di rumus, yang menurut SPEC ditulis apa adanya. Level heading dicek di kesepuluh dokumen: setelah 4.8c/4.8d, heading F1 = 1,00 di semuanya. Kata ulang, pemenggalan, header/footer, dan urutan dua kolom sudah benar.

Tugas perbaikan:

- [x] 4.8a En-dash dan tanda minus berubah menjadi `-` karena normalisasi karakter docling-parse. Normalisasi itu dimatikan, dan dash di akhir baris disambung tanpa spasi (D-011).
- [x] 4.8b Footer `- N -` pecah menjadi `·` + `N -`. Sisa `·` lolos dari `headers_footers` pada dokumen 2 halaman. Perbaikan: paragraf di zona atas/bawah tanpa huruf/angka dibuang (D-011).
- [x] 4.8c **Disetujui pemilik, dikerjakan (D-012).** Docling tidak pernah memberi label `title` pada PDF sintetis, sehingga judul dokumen menjadi heading level 2 di kesepuluh dokumen (heading F1 0,67–0,95). Usulan: bila dokumen tidak punya `title`, aturan `headings` menjadikan heading pertama di halaman 1 sebagai `title`, asalkan heading itu muncul sebelum heading bernomor/kata kunci pertama dan bukan heading bernomor atau kata kunci. Ini menambah SPEC §6.5.
- [x] 4.8d **Disetujui pemilik, dikerjakan (D-012).** Di syn-009, `Lampiran A. …` dan `Lampiran B. …` di bawah `LAMPIRAN` menjadi level 2. Ground truth-nya level 3. Usulan: heading `Lampiran <huruf/angka>` berada satu level di bawah heading `LAMPIRAN`/`APPENDIX` terdekat.
- [ ] 4.8e **Dipindah ke Fase 5 / keterbatasan.** Di syn-005, lanjutan tabel panjang di halaman 2 diletakkan Docling *setelah* heading `2. Catatan`, padahal posisinya di atas heading itu. Tabelnya juga terbelah dua (D-007).
- [x] 4.8f **Disetujui pemilik, dikerjakan (D-012).** syn-005 (2 halaman) memicu peringatan ">30% blok terbuang", padahal yang terbuang hanya header/footer asli: 6 dari 14 blok. Perilaku ini sesuai SPEC §6.2, tetapi menjadi alarm palsu untuk dokumen pendek. Usulan: hitung hanya blok yang dibuang lewat heuristik zona, bukan blok yang sudah berlabel `page_header`/`page_footer`.
- [ ] 4.8g **Dipindah ke Fase 5 / keterbatasan.** Nomor catatan kaki menempel pada kata (`daerah1.`, syn-004/syn-009). Docling tidak menandai superskrip. Dicatat untuk Fase 5 (renderer catatan kaki).

## Selesai bila

- [x] Kelima aturan lulus semua test wajib
- [x] Setiap aturan bisa dimatikan lewat `disabled_rules`
- [x] Cakupan test `postprocess/` ≥ 80% (99%, diukur dengan `pytest-cov`, D-010)
