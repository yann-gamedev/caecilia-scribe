# PRD — Caecilia Scribe

> Product Requirements Document · v0.1 · 20 Desember 2026
> Pemilik: Christian Bagus Prasetya (yann-gamedev)
> Keluarga proyek: Caecilia

---

## 1. Ringkasan

**Caecilia Scribe** adalah konverter PDF → Markdown open source yang hasilnya dirancang untuk **dibaca AI**: struktur dokumen terjaga (heading, paragraf, tabel), noise dibuang (header, footer, nomor halaman), dan dokumen bisa dipotong menjadi *chunk* bermetadata yang siap dipakai untuk RAG atau dimasukkan ke konteks agent.

Fokus awal: **jurnal ilmiah dan modul kuliah berbahasa Indonesia**. Jenis dokumen ini jarang diuji oleh tool global, dan di situlah celah proyek ini.

## 2. Masalah

1. PDF menyimpan instruksi menggambar (teks di koordinat tertentu), bukan struktur dokumen. Kalau di-copy mentah, urutan kolom kacau, tabel rusak, dan kata terpotong.
2. Tool yang sudah ada umumnya berhenti di "PDF → Markdown". Hasilnya masih perlu dirapikan dan dipotong manual sebelum siap dipakai AI.
3. Jurnal Indonesia punya pola khas: dua kolom, abstrak dwibahasa, heading seperti "HASIL DAN PEMBAHASAN", header nama jurnal di tiap halaman, dan kata ulang ("buku-buku") yang sering terpotong di akhir baris.

## 3. Tujuan

| # | Tujuan | Ukuran keberhasilan |
|---|---|---|
| G1 | Markdown bersih dan terstruktur dari PDF berbasis teks | Skor benchmark lebih baik dari output Docling mentah pada dataset jurnal Indonesia |
| G2 | Output siap AI (chunk + metadata) | Setiap chunk punya `section_path`, `pages`, `types`, dan `tokens`; tidak ada tabel yang terpotong |
| G3 | Mudah dipakai | `pip install caecilia-scribe` lalu `caecilia-scribe convert file.pdf` langsung jalan |
| G4 | Bisa dipakai agent AI | MCP server bisa dipanggil dari Claude Code / Claude Desktop (milestone v0.2) |
| G5 | Terukur | Ada benchmark harness yang membandingkan Scribe, Docling mentah, dan output AI lain |
| G6 | Siap diganti mesinnya | Parser bersifat *pluggable*, sehingga parser buatan sendiri bisa menggantikan Docling tanpa mengubah tahap lain |

## 4. Bukan tujuan (MVP)

- OCR untuk PDF hasil scan → [ROADMAP](ROADMAP.md)
- Fallback ke vision model → ROADMAP
- Konversi rumus ke LaTeX → ROADMAP
- Web app → ROADMAP
- Parser dan analisis layout buatan sendiri → ROADMAP (Docling dipakai lebih dulu)
- Format input selain PDF (DOCX, HTML, gambar)
- Hasil sempurna. Targetnya **optimal dan konsisten**, bukan tanpa cacat.

## 5. Pengguna

| Persona | Kebutuhan |
|---|---|
| **Mahasiswa / peneliti** | Mengubah jurnal jadi teks rapi untuk dibaca atau diringkas AI |
| **Developer RAG** | Chunk bermetadata yang langsung bisa di-embed |
| **Pengguna agent (Claude Code, dll.)** | Agent bisa "membaca" PDF lokal lewat MCP tanpa memenuhi konteks |
| **Kontributor open source** | Kode modular, ada benchmark, dan mudah menambah aturan pascaproses |

## 6. User stories

1. Sebagai mahasiswa, saya menjalankan `caecilia-scribe convert jurnal.pdf` dan mendapat `jurnal.md` yang urutan bacanya benar dan tanpa header jurnal di setiap halaman.
2. Sebagai developer RAG, saya menjalankan `caecilia-scribe convert jurnal.pdf --chunks` dan mendapat `jurnal.chunks.json` berisi chunk per bagian dengan nomor halaman.
3. Sebagai pengguna, saya mengonversi satu folder berisi 30 PDF sekaligus, dan satu file yang rusak tidak menghentikan proses yang lain.
4. Sebagai developer Python, saya memanggil `convert("jurnal.pdf")` dari kode saya sendiri.
5. Sebagai pengguna Claude Code, agent saya melihat daftar bagian (outline) sebuah PDF lalu hanya membaca bab "Metode" (v0.2).
6. Sebagai maintainer, saya menjalankan `caecilia-scribe bench` dan melihat apakah perubahan aturan pascaproses menaikkan atau menurunkan skor.

## 7. Fitur

### MVP (v0.1)

| ID | Fitur | Prioritas |
|---|---|---|
| F1 | Parsing PDF berbasis teks lewat Docling (OCR mati) | Wajib |
| F2 | Representasi internal (IR) sendiri, terlepas dari format Docling | Wajib |
| F3 | Pascaproses: buang header/footer, sambung kata terpotong, sambung paragraf lintas halaman, normalisasi heading dan unicode | Wajib |
| F4 | Render Markdown (GFM), tabel sebagai tabel Markdown, gambar sebagai placeholder + caption | Wajib |
| F5 | Chunking per heading + metadata, keluaran JSON (opsi `--chunks`). Setiap chunk diberi label `role` (`body`, `abstract`, `references`, dll.) supaya isi naskah bisa dipisahkan dari Daftar Pustaka. Daftar Pustaka tetap ikut di-chunk secara default; opsi `--exclude-references` untuk membuangnya. | Wajib |
| F6 | CLI: konversi satu file atau satu folder | Wajib |
| F7 | API Python `convert()` | Wajib |
| F8 | Deteksi PDF hasil scan / terenkripsi, dengan pesan jelas | Wajib |
| F9 | Benchmark harness + format dataset | Wajib |
| F10 | Penanda halaman opsional (`<!-- page: N -->`) dan front matter YAML | Sebaiknya |
| F11 | Publish ke PyPI (via TestPyPI dulu) | Wajib untuk rilis |

### v0.2

| ID | Fitur |
|---|---|
| F12 | MCP server: `get_pdf_outline`, `convert_pdf`, `read_pdf_section` |
| F13 | Cache hasil konversi berdasarkan hash file |

## 8. Kebutuhan non-fungsional

- **Lisensi**: Apache 2.0. Setiap distribusi wajib menyertakan file `LICENSE` dan `NOTICE` yang memuat kredit pembuat. Dilarang memakai dependency AGPL/GPL (termasuk PyMuPDF), karena tidak cocok dengan Apache 2.0.
- **Lokal dan privat**: tidak ada data yang dikirim ke internet saat konversi. Satu-satunya akses internet adalah unduhan model Docling saat pertama kali dijalankan.
- **Deterministik**: input dan opsi yang sama harus menghasilkan output yang sama.
- **Platform**: Windows, macOS, Linux. Python ≥ 3.10.
- **Performa**: diukur di benchmark. Target awal ≤ 5 detik/halaman di CPU laptop. Angka ini divalidasi saat implementasi, bukan janji.
- **Ketahanan**: dalam mode batch, kegagalan satu file tidak menghentikan file lain.

## 9. Batasan dan risiko

| Risiko | Mitigasi |
|---|---|
| Docling berat (PyTorch + model, unduhan pertama besar) | Didokumentasikan di README. Jangka panjang: parser sendiri yang lebih ringan (ROADMAP). |
| API Docling berubah antarversi | Versi di-*pin*; semua akses Docling hanya lewat `parsers/docling_backend.py` |
| Hak cipta PDF jurnal di dataset | PDF nyata tidak di-commit ke repo publik, kecuali berlisensi CC. Repo hanya menyimpan manifest + tautan. |
| Ground truth dibuat AI | Draf AI wajib dikoreksi manual. Data sintetis (Markdown → PDF) dipakai sebagai kebenaran pasti. |
| Aturan pascaproses salah untuk jurnal tertentu | Setiap aturan bisa dimatikan lewat opsi dan diuji di benchmark |

## 10. Milestone

| Versi | Isi | Selesai bila |
|---|---|---|
| v0.1.0 | F1–F11 | Lulus semua test, skor benchmark ≥ Docling mentah, sudah terbit di PyPI |
| v0.2.0 | F12–F13 | Bisa dipanggil dari Claude Code via `uvx caecilia-scribe mcp` |
| v0.3+ | Lihat ROADMAP.md | — |

## 11. Pertanyaan terbuka

Tidak ada.

**Sudah diputuskan (20 Des 2026):**
- Lisensi: Apache 2.0 dengan file `NOTICE`
- Nama proyek: Caecilia Scribe; paket PyPI `caecilia-scribe`; perintah CLI `caecilia-scribe`
- Default chunk: 800 token, tokenizer `cl100k_base`
- Daftar Pustaka ikut di-chunk dengan label `role: "references"`
