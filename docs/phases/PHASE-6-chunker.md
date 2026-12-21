# Fase 6 — Chunker, role, dan metadata

**Tujuan:** dokumen dipotong per bagian, setiap chunk berlabel `role` dan bermetadata, keluaran JSON sesuai skema.
**Rujukan:** SPEC §8.1, §8.2, §8.2a, §8.3 · AGENTS.md §3.2 (chunker ditulis sendiri)

## Tugas

- [x] 6.1 `chunking/tokens.py`: penghitung token dengan tiktoken (`cl100k_base`). Fallback `ceil(len(text) / 4)` bila tiktoken gagal dimuat. Encoding di-cache.
  - Dikerjakan (D-016): semua kegagalan pemuatan memicu fallback, `uses_fallback()` menandai hitungan perkiraan, dan `<|endoftext|>` dihitung sebagai teks biasa.
- [x] 6.2 `chunking/roles.py`: kata kunci per role (SPEC §8.2a); fungsi `detect_role(heading_text)`; pencocokan tidak peka huruf besar/kecil dan boleh diawali nomor.
  - Dikerjakan (D-017): sisa teks heading harus sama persis dengan kata kunci; `Lampiran A`/`Appendix 2` juga `appendix`; ditambah ejaan lain *acknowledgment* dan bentuk jamak lampiran.
- [x] 6.3 Tulis role ke `block.meta["role"]` untuk semua blok (sub-bagian mewarisi role induk; sebelum heading pertama → `front_matter`).
  - Dikerjakan (D-018): `assign_roles(doc)`; `title` tidak dihitung sebagai heading; heading tanpa level dihitung level 2; heading kata kunci yang bersarang di bawah bagian isi tetap mewarisi role induk.
- [x] 6.4 `chunking/chunker.py` langkah 1–2: stack heading → `section_path`, pembagian per bagian.
- [x] 6.5 Langkah 3: pemecahan greedy di batas blok; pemecahan per kalimat untuk paragraf yang terlalu panjang (regex + pengecualian singkatan: `dkk.`, `et al.`, `No.`, `hlm.`, `Tbk.`); `table`/`formula`/`code` tidak pernah dipecah → `oversized: true` bila perlu.
- [x] 6.6 Langkah 4: setiap chunk diawali baris heading bagiannya, termasuk chunk lanjutan.
  - Dikerjakan (D-019): teks chunk diambil dari `render_pieces()` milik renderer; baris heading selalu `##`; blok heading hanya dicatat di chunk pertama bagiannya; kalimat atau blok lain yang sendirian tidak muat juga `oversized`.
- [x] 6.7 Langkah 5: penggabungan chunk < `min_tokens` (hanya bila `section_path[:-1]` sama **dan** `role` sama).
- [x] 6.8 Langkah 6–8: chunk `_front`, hitung token dari teks final, `exclude_references`.
  - Dikerjakan (D-020): penggabungan berantai sesuai SPEC; `exclude_references` dibuang setelah penggabungan lalu `chunk_id` dinomori ulang; paragraf panjang dipecah per kalimat sebelum chunk berjalan ditutup.
  - Temuan: 11 chunk berisi baris heading saja di PDF sintetis, karena heading induk tidak bisa bergabung dengan sub-bagiannya. Pemilik menyetujui perubahan SPEC §8.2 langkah 5 (D-020): chunk kecil kini juga bergabung ke sub-bagiannya. Hasilnya, tidak ada lagi chunk berisi heading saja.
- [x] 6.9 Isi field metadata: `chunk_id` berurutan dari 0, `pages` unik dan terurut, `types`, `block_ids`.
- [x] 6.10 Sambungkan ke `convert()` dan `to_chunks_json()` sesuai SPEC §8.3.
  - Dikerjakan (D-022): `meta.role` ditulis ke IR hanya bila `chunks=True`; peringatan ditambahkan bila token hanya perkiraan. Kesepuluh PDF sintetis menghasilkan JSON yang valid dan deterministik.
- [x] 6.11 Test wajib:
  - tabel tidak pernah terpotong
  - `section_path` benar untuk heading bertingkat
  - token ≤ `max_tokens` kecuali `oversized`
  - `DAFTAR PUSTAKA` dan `5. Referensi` → `references`; sub-bagian mewarisi role
  - chunk Kesimpulan tidak pernah digabung dengan chunk referensi
  - `exclude_references` menghapus chunk referensi dari JSON, tapi Markdown tetap lengkap
  - output deterministik
  - JSON lolos validasi terhadap model `ChunksFile`
  - Dikerjakan: setiap butir punya test unit tersendiri (`tests/unit/chunking/`). Selain itu, `tests/chunkcheck.py` memeriksa semua sifat wajib pada satu hasil `convert()`. Pemeriksaan itu dijalankan pada:
    - kedelapan fixture IR, masing-masing dengan 4 set opsi (`test_required.py`);
    - ketiga fixture PDF lewat Docling (`tests/integration/test_chunks_pdf.py`, `slow`).

    Pemeriksanya sudah diuji dengan hasil yang sengaja dirusak (tanda `oversized` dihapus, tabel muncul di dua chunk), dan keduanya tertangkap.

## Selesai bila

- [x] Semua test wajib lulus (458 test, termasuk `slow`)
- [x] Contoh `chunks.json` dari satu PDF sintetis dilampirkan ke laporan untuk direview pemilik (syn-003)
- [x] Cakupan `chunking/` ≥ 80% (100%)
