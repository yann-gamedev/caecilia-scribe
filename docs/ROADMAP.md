# ROADMAP — Caecilia Scribe

> Daftar pengembangan lanjutan setelah v0.1 (MVP) dan v0.2 (MCP).
> Urutan fase adalah usulan dan bisa berubah berdasarkan hasil benchmark.
> Dokumen pendamping: [PRD.md](PRD.md), [SPEC.md](SPEC.md)

---

## Fase 3 — Parser & analisis layout buatan sendiri

**Tujuan:** mengurangi ketergantungan pada Docling, membuat instalasi lebih ringan, dan menyesuaikan parser dengan dokumen Indonesia. Targetnya optimal dan konsisten, bukan sempurna.

- **3.1 Ekstraksi mentah:** ambil karakter beserta posisi (x, y), font, dan ukurannya memakai library berlisensi permisif (kandidat: `pypdfium2`, `pdfminer.six`, `pdfplumber`; cek lisensi terbaru, **bukan PyMuPDF**).
- **3.2 Pengelompokan:** karakter → kata → baris → blok, berdasarkan jarak dan kesamaan font.
- **3.3 Deteksi kolom:** analisis celah vertikal (*whitespace gap*) untuk layout satu dan dua kolom.
- **3.4 Klasifikasi blok:** heuristik (ukuran font relatif, posisi, pola teks) untuk heading, paragraf, caption, header/footer. Opsi berikutnya: model layout ringan.
- **3.5 Urutan baca:** urut per kolom, atas ke bawah, dengan penanganan blok yang melintasi dua kolom (judul, tabel lebar).
- **3.6 Deteksi tabel:** mulai dari tabel bergaris (deteksi garis), lalu tabel tanpa garis (perataan kolom teks).
- **3.7 Integrasi:** implementasikan sebagai `parsers/custom_backend.py` di belakang interface `ParserBackend` yang sama. Pilih lewat `--backend custom`.
- **3.8 Keputusan berbasis data:** custom backend menjadi default hanya bila skornya ≥ Docling di benchmark untuk jenis dokumen target. Sampai saat itu, keduanya tetap tersedia.

## Fase 4 — OCR

- Deteksi halaman tanpa lapisan teks per halaman (bukan per dokumen), karena PDF bisa campuran.
- Kandidat engine: RapidOCR, Tesseract (`ind` + `eng`). Pilih berdasarkan akurasi teks Indonesia di benchmark.
- Hasil OCR masuk ke IR yang sama; blok diberi `meta.ocr = true` dan nilai *confidence*.
- Jadikan extra terpisah (`caecilia-scribe[ocr]`) supaya instalasi dasar tetap ringan.

## Fase 5 — Fallback vision model

- Halaman "sulit" dideteksi otomatis, misalnya: tabel kompleks (`meta.complex`), skor kepercayaan rendah, atau banyak rumus.
- Halaman tersebut dirender jadi gambar lalu dikirim ke vision model (Claude / Gemini / OpenAI) dengan prompt keluaran Markdown yang terstandar.
- Prinsip:
  - **Opt-in** (`--vision-fallback`), dengan API key milik pengguna sendiri
  - Peringatan jelas bahwa halaman dikirim ke layanan eksternal
  - Estimasi biaya ditampilkan sebelum jalan
  - Hasil di-cache per halaman
- Benchmark membandingkan: lokal saja vs lokal + fallback.

## Fase 6 — Konten ilmiah

- **Rumus → LaTeX:** lewat enrichment Docling atau model khusus rumus; validasi dengan render ulang.
- **Gambar:** ekspor file gambar (`--export-images`) dan, opsional, deskripsi otomatis via vision model.
- **Daftar pustaka:** deteksi bagian referensi, parsing per entri (penulis, tahun, judul), dan opsi `--exclude-references` pada chunking.
- **Abstrak dwibahasa:** tandai bahasa tiap blok abstrak (`meta.lang = "id" | "en"`).
- **Metadata jurnal:** ekstraksi penulis, afiliasi, DOI, volume/nomor, dan kata kunci ke front matter.
- **Kata ulang berubah bunyi:** kamus kata ulang (`sayur-mayur`, `bolak-balik`, dll.) untuk aturan `hyphenation`.

## Fase 7 — Chunking lanjutan

- *Overlap* antar-chunk (mis. 1–2 kalimat terakhir chunk sebelumnya), bisa diatur.
- Ringkasan otomatis per chunk (opsional, via LLM).
- Tokenizer lain yang bisa dipilih (Hugging Face tokenizer sesuai model embedding).
- Format ekspor khusus: JSONL, serta format siap pakai untuk LangChain, LlamaIndex, dan database vektor umum.
- Chunk *parent–child* (chunk kecil untuk pencarian, bagian induk untuk konteks).

## Fase 8 — Web app

**Tujuan:** memudahkan pengguna non-teknis lewat antarmuka yang fungsional.

- **Arsitektur:**
  - Backend: FastAPI di atas `caecilia_scribe.convert()`, tanpa logika konversi baru
  - Antrian job untuk file besar (mis. dengan worker terpisah)
  - Frontend web terpisah
- **Fitur inti:**
  - Upload satu atau banyak PDF (drag & drop)
  - Pratinjau berdampingan: halaman PDF ↔ Markdown hasil
  - Tampilan chunk beserta metadata, dengan sorotan area asalnya di halaman PDF (memakai `bbox`)
  - Pengaturan opsi (max tokens, page markers, aturan aktif)
  - Unduh `.md`, `.chunks.json`, atau ZIP untuk batch
- **Privasi** (wajib dipikirkan sebelum membangun):
  - Kebijakan retensi: file dihapus otomatis setelah X jam
  - Batas ukuran dan jumlah halaman per upload
  - Opsi **mode lokal**: web app dijalankan di komputer sendiri (`caecilia-scribe serve`), sehingga dokumen tidak pernah meninggalkan perangkat
- **Deploy:** container Docker. Ingat bahwa Docling butuh RAM dan CPU cukup besar, jadi hosting gratis kemungkinan tidak cukup.

## Fase 9 — Ekosistem & otomasi

- GitHub Actions: test + lint di setiap PR; publish ke PyPI otomatis saat membuat tag (Trusted Publishing).
- Benchmark otomatis di CI pada dataset sintetis, dengan peringatan bila skor turun.
- Dokumentasi situs (mis. MkDocs) dan contoh notebook.
- Agent skill untuk paket skill Caecilia: instruksi agar agent memakai Scribe saat bertemu file PDF.
- Panduan kontributor: cara menambah aturan pascaproses dan cara menambah dokumen ke benchmark.
- Publikasi dataset benchmark dokumen Indonesia berlisensi CC sebagai kontribusi komunitas.

## Fase 10 — Format input lain (opsional)

- DOCX, PPTX, HTML, EPUB, memakai IR dan pascaproses yang sama.
- Dikerjakan hanya bila ada permintaan nyata dari pengguna.

---

## Backlog ide (belum diprioritaskan)

- Mode `--watch` untuk folder (konversi otomatis saat ada PDF baru)
- Deteksi bahasa per dokumen
- Perbandingan dua versi PDF (diff Markdown)
- Plugin Obsidian / VS Code
