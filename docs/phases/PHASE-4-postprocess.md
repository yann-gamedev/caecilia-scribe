# Fase 4 — Pascaproses

**Tujuan:** lima aturan pembersih IR, masing-masing teruji dan bisa dimatikan.
**Rujukan:** SPEC §6.1–§6.5, §11

Kerjakan satu aturan per commit. Test ditulis **sebelum** implementasi, memakai fixture IR (tanpa Docling).

## Tugas

- [ ] 4.1 `postprocess/pipeline.py`: jalankan aturan berurutan sesuai SPEC §6; lewati aturan di `opts.disabled_rules`; validasi bahwa ID aturan yang diberikan ada.
- [ ] 4.2 `unicode_norm` (SPEC §6.1). Test: ligatur, soft hyphen, spasi ganda, blok kosong terhapus.
- [ ] 4.3 `headers_footers` (SPEC §6.2). Test wajib:
  - header jurnal di 10 dari 12 halaman terbuang
  - kalimat isi yang kebetulan berada di zona atas di 1 halaman **tidak** terbuang
  - pola nomor halaman ("Halaman 3", "- 3 -", "3 | Jurnal …") terbuang
  - warning muncul bila > 30% blok terbuang
- [ ] 4.4 `hyphenation` (SPEC §6.3). Test wajib:
  - `buku-\nbuku` → `buku-buku`; `buku-` + `bukunya` → `buku-bukunya`
  - `pengem-\nbangan` → `pengembangan`
  - `non-\nformal` → `non-formal`
  - daftar pengecualian (`sayur-mayur`, `bolak-balik`) dipertahankan
- [ ] 4.5 `paragraph_merge` (SPEC §6.4). Test: paragraf lintas halaman tergabung dengan `page_end` dan `meta.merged_from`; tidak menggabung melewati heading/tabel; tidak menggabung bila A diakhiri titik.
- [ ] 4.6 `headings` (SPEC §6.5). Test: `2.1 Data` → level 3; `HASIL DAN PEMBAHASAN` → level 2; angka Romawi; tidak ada lompatan level; hanya satu `title`; teks huruf besar tidak diubah.
- [ ] 4.7 Sambungkan pipeline ke `convert()`.
- [ ] 4.8 Jalankan semua PDF sintetis, lalu bandingkan manual 3 hasil dengan ground truth. Catat masalah yang ditemukan sebagai tugas perbaikan di file ini.

## Selesai bila

- [ ] Kelima aturan lulus semua test wajib
- [ ] Setiap aturan bisa dimatikan lewat `disabled_rules`
- [ ] Cakupan test `postprocess/` ≥ 80%
