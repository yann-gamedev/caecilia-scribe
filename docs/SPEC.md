# SPEC — Caecilia Scribe

> Spesifikasi teknis · v0.1 · 20 Desember 2026
> Dokumen pendamping: [PRD.md](PRD.md), [ROADMAP.md](ROADMAP.md)
> Ditulis untuk dikerjakan oleh coding agent. Bagian bertanda **ATURAN** wajib diikuti.

---

## 1. Tech stack

| Kebutuhan | Pilihan | Catatan |
|---|---|---|
| Bahasa | Python ≥ 3.10 | |
| Manajer paket & build | `uv` | `uv build`, `uv publish` |
| Parser (MVP) | `docling` | Versi di-pin di `pyproject.toml` |
| Model data | `pydantic` v2 | IR, opsi, dan skema output |
| CLI | `typer` | |
| Hitung token | `tiktoken` (`cl100k_base`) | Perkiraan. Fallback: `len(text) / 4` |
| MCP (v0.2) | SDK resmi `mcp` (FastMCP) | Extra `[mcp]` |
| Benchmark | `rapidfuzz` | Extra `[bench]` |
| Test | `pytest` | |
| Lint/format | `ruff` | |

**ATURAN lisensi:** proyek berlisensi Apache 2.0 (SPDX: `Apache-2.0`).
- File `LICENSE` berisi teks lengkap Apache License 2.0, tanpa diubah.
- File `NOTICE` di root repo **wajib ada** dan ikut masuk ke paket PyPI (sdist dan wheel).
- Setiap file sumber `.py` diawali header:
  ```python
  # Copyright 2026 Christian Bagus Prasetya
  # SPDX-License-Identifier: Apache-2.0
  ```
- `pyproject.toml`: `license = "Apache-2.0"`, `license-files = ["LICENSE", "NOTICE"]`.
- Dilarang menambah dependency AGPL/GPL, terutama `PyMuPDF`/`fitz`/`pymupdf4llm`. Cek lisensi setiap dependency baru sebelum ditambahkan.

**ATURAN Docling:** verifikasi nama kelas dan opsi Docling terhadap dokumentasi versi yang di-pin. Contoh kode di spec ini menggambarkan maksud, bukan API yang dijamin persis.

## 2. Arsitektur

```
PDF
 │
 ▼
[1] ParserBackend ──────────── docling_backend (MVP) / custom_backend (nanti)
 │   output: IR Document
 ▼
[2] Postprocess pipeline ───── daftar aturan, tiap aturan: Document → Document
 ▼
[3] Renderer ───────────────── IR → Markdown
 ▼
[4] Chunker ────────────────── IR → list[Chunk]   (opsional, --chunks)
 ▼
ConvertResult ──► CLI · API Python · MCP (v0.2) · Web (ROADMAP)
```

**ATURAN arsitektur:**
1. Hanya `parsers/` yang boleh meng-import Docling. Tahap 2–4 bekerja di atas IR saja. Ini syarat supaya parser buatan sendiri nanti bisa langsung menggantikan Docling.
2. Pascaproses bekerja di IR, **bukan** di string Markdown.
3. Logika inti (`core`) tidak boleh berisi kode CLI, print, atau I/O selain membaca PDF input. CLI, MCP, dan web adalah lapisan tipis di atas `convert()`.

## 3. Struktur folder

```
caecilia-scribe/
├── pyproject.toml
├── README.md
├── LICENSE                      # Apache 2.0, teks lengkap
├── NOTICE                       # kredit pembuat, wajib ikut didistribusikan
├── AGENTS.md                    # aturan dan alur kerja untuk coding agent
├── docs/
│   ├── PRD.md
│   ├── SPEC.md
│   ├── ROADMAP.md
│   ├── DECISIONS.md             # log keputusan di luar SPEC
│   └── phases/                  # STATUS.md + PHASE-0 … PHASE-10
├── src/caecilia_scribe/
│   ├── __init__.py              # ekspor: convert, ConvertOptions, ConvertResult, __version__
│   ├── api.py                   # convert()
│   ├── models.py                # IR + opsi + skema output
│   ├── errors.py
│   ├── parsers/
│   │   ├── base.py              # Protocol ParserBackend
│   │   └── docling_backend.py
│   ├── postprocess/
│   │   ├── pipeline.py
│   │   ├── unicode_norm.py
│   │   ├── headers_footers.py
│   │   ├── hyphenation.py
│   │   ├── paragraph_merge.py
│   │   └── headings.py
│   ├── render/
│   │   └── markdown.py
│   ├── chunking/
│   │   ├── chunker.py
│   │   ├── roles.py
│   │   └── tokens.py
│   ├── cli.py
│   └── mcp_server.py            # v0.2
├── tests/
│   ├── unit/                    # test per aturan, pakai IR buatan tangan (tanpa Docling)
│   ├── integration/             # PDF sintetis kecil → cek output
│   ├── fakes.py                 # FakeBackend: IR dari JSON, tanpa Docling
│   └── fixtures/
└── bench/
    ├── manifest.yaml
    ├── datasets/
    │   ├── synthetic/           # src/*.md → pdf/*.pdf (dibangun dengan Pandoc/Typst)
    │   └── real/                # TIDAK di-commit (lihat §10.4)
    ├── gt/                      # ground truth .md
    ├── results/<sistem>/<id>.md # output tiap sistem: scribe, docling_raw, gemini, chatgpt, claude
    ├── build_synthetic.py
    ├── run.py
    ├── metrics.py
    └── report.py
```

## 4. Representasi internal (IR)

Didefinisikan di `models.py` dengan pydantic.

```python
BlockType = Literal[
    "title", "heading", "paragraph", "list_item", "table",
    "figure", "caption", "formula", "code", "footnote",
    "page_header", "page_footer", "page_number",
]

class BBox(BaseModel):
    x0: float; y0: float; x1: float; y1: float   # dinormalisasi 0..1 terhadap ukuran halaman, y0 = atas

class TableCell(BaseModel):
    row: int; col: int
    row_span: int = 1; col_span: int = 1
    text: str
    is_header: bool = False

class TableData(BaseModel):
    n_rows: int; n_cols: int
    cells: list[TableCell]

class Block(BaseModel):
    id: str                      # "b0001", stabil dan berurutan
    type: BlockType
    text: str = ""
    level: int | None = None     # heading: 1..6
    page: int                    # 1-based, halaman awal
    page_end: int | None = None  # diisi bila blok digabung lintas halaman
    bbox: BBox | None = None
    table: TableData | None = None
    meta: dict[str, Any] = {}    # catatan aturan, mis. {"merged_from": ["b0040","b0041"]}

class Document(BaseModel):
    source_name: str
    source_sha256: str
    page_count: int
    title: str | None = None
    blocks: list[Block]          # sudah dalam URUTAN BACA
    warnings: list[str] = []
```

## 5. Tahap 1 — Parser

### 5.1 Interface

```python
class ParserBackend(Protocol):
    name: str
    def parse(self, path: Path, options: ConvertOptions) -> Document: ...
```

### 5.2 `docling_backend`

- Konfigurasi pipeline PDF: **OCR mati**, struktur tabel **aktif**, enrichment rumus/gambar **mati**.
- Ambil item dokumen Docling sesuai urutan baca, lalu petakan ke `Block`:

| Docling | IR |
|---|---|
| title | `title` |
| section header | `heading` (level awal dari Docling, dinormalisasi di §6.5) |
| text / paragraph | `paragraph` |
| list item | `list_item` |
| table | `table` (isi `TableData` dari grid sel Docling) |
| picture | `figure` |
| caption | `caption` |
| formula | `formula` (teks apa adanya) |
| code | `code` |
| footnote | `footnote` |
| page header / footer | `page_header` / `page_footer` |

- Simpan nomor halaman dan bbox (dinormalisasi) dari provenance Docling.
- Tipe yang tidak dikenal → `paragraph`, ditambah `meta["source_label"]`.

### 5.3 Deteksi kasus khusus (sebelum/sesudah parse)

| Kasus | Deteksi | Perilaku |
|---|---|---|
| File tidak ada / bukan PDF | ekstensi + magic bytes `%PDF` | `InvalidInputError` |
| PDF terenkripsi | error saat membuka | `EncryptedPdfError` |
| PDF rusak | error parser | `ParseError` |
| Kemungkinan hasil scan | rata-rata < 50 karakter teks per halaman | Tetap lanjut, tambahkan warning: "PDF tampaknya hasil scan; OCR belum didukung." |
| Terlalu panjang | `page_count > options.max_pages` (default 300) | `InvalidInputError` kecuali `--max-pages` dinaikkan |

## 6. Tahap 2 — Pascaproses

`pipeline.py` menjalankan aturan **berurutan** sesuai tabel di bawah. Setiap aturan:
- berupa fungsi `rule(doc: Document, opts: ConvertOptions) -> Document`;
- bisa dimatikan lewat `opts.disabled_rules`;
- mencatat perubahan di `block.meta` agar bisa dilacak;
- punya unit test sendiri.

| Urutan | Aturan | ID |
|---|---|---|
| 1 | Normalisasi unicode & spasi | `unicode_norm` |
| 2 | Buang header/footer/nomor halaman | `headers_footers` |
| 3 | Sambung kata terpotong | `hyphenation` |
| 4 | Sambung paragraf lintas kolom/halaman | `paragraph_merge` |
| 5 | Normalisasi heading | `headings` |

### 6.1 `unicode_norm`
- Normalisasi NFKC: ligatur `ﬁ ﬂ` → `fi fl`, spasi aneh → spasi biasa.
- Hapus karakter kontrol (kecuali `\n`) dan *soft hyphen* `U+00AD`.
- Rapatkan spasi ganda; trim tiap blok.
- Blok yang kosong setelah dinormalisasi dihapus.

### 6.2 `headers_footers`
1. Buang semua blok bertipe `page_header`, `page_footer`, dan `page_number`.
2. Heuristik tambahan untuk blok `paragraph` yang lolos klasifikasi Docling:
   - Blok berada di zona atas (`bbox.y1 < 0.08`) atau bawah (`bbox.y0 > 0.92`).
   - Teksnya dinormalisasi: huruf kecil, digit diganti `#`, spasi dirapatkan.
   - Bila teks normal yang sama muncul di ≥ 50% halaman (minimal 3 halaman) → buang semua kemunculannya.
   - Blok yang isinya hanya angka atau pola seperti "Halaman 3", "3 | Jurnal …", "- 3 -" di zona tersebut → buang.
3. Jumlah blok yang dibuang dicatat di `doc.warnings` hanya bila > 30% blok (indikasi aturan salah tembak).

### 6.3 `hyphenation`
Berlaku untuk teks di dalam blok, dan pada sambungan antarblok saat `paragraph_merge`.
- Pola: `(\w+)-\s*\n\s*(\w+)`, atau akhir blok berakhiran `-` dan blok berikutnya diawali huruf kecil.
- **Kata ulang Indonesia:** bila potongan kiri == potongan kanan (tanpa memperhatikan huruf besar/kecil), **pertahankan tanda hubung**: `buku-` + `buku` → `buku-buku`. Akhiran setelah kata ulang juga dikenali: `buku-` + `bukunya` → `buku-bukunya`.
- Keterbatasan yang diketahui: kata ulang berubah bunyi (`sayur-mayur`, `bolak-balik`) tidak bisa dibedakan dari pemenggalan biasa dan akan tergabung jadi `sayurmayur`. Tambahkan daftar pengecualian kecil di `hyphenation.py`; perbaikan menyeluruh masuk ROADMAP.
- Selain itu, gabungkan tanpa tanda hubung → `pengem-` + `bangan` → `pengembangan`.
- Kata dengan prefiks yang memang memakai tanda hubung (`non-`, `pra-`, `e-`, `-nya` setelah angka/singkatan) dipertahankan. Daftar ini bisa dikonfigurasi di `hyphenation.py`.

### 6.4 `paragraph_merge`
Gabungkan dua blok `paragraph` berurutan A lalu B bila **semua** syarat terpenuhi:
- A tidak diakhiri tanda baca penutup (`. ! ? : ;` atau tanda kutip penutup setelahnya);
- B diawali huruf kecil, atau A diakhiri tanda hubung;
- A dan B berbeda kolom atau berbeda halaman, **atau** A berada di dasar area teks;
- tidak ada `heading`, `table`, atau `figure` di antara keduanya. Blok yang sudah dibuang (header/footer) tidak dihitung.

Hasil gabungan: `page` = halaman A, `page_end` = halaman B, `meta.merged_from` = [id A, id B].

### 6.5 `headings`
Tujuan: level heading konsisten. Docling sering memberi level yang sama untuk semua heading.
1. `title` → level 1 (hanya satu; bila Docling menemukan beberapa, ambil yang pertama di halaman 1 dan sisanya jadi `heading`).
2. Heading bernomor: `^(\d+(\.\d+)*)\.?\s` → level = jumlah segmen + 1. Contoh: `2.` → 2, `2.1` → 3, `2.1.1` → 4.
3. Heading berangka Romawi (`I.`, `II.`) → level 2. Huruf (`A.`, `B.`) → satu level di bawah heading terakhir.
4. Kata kunci bagian jurnal (huruf besar/kecil diabaikan, boleh diawali nomor) → level 2:
   `ABSTRAK, ABSTRACT, PENDAHULUAN, INTRODUCTION, TINJAUAN PUSTAKA, LANDASAN TEORI, METODE, METODOLOGI, METODE PENELITIAN, HASIL, PEMBAHASAN, HASIL DAN PEMBAHASAN, KESIMPULAN, KESIMPULAN DAN SARAN, SARAN, UCAPAN TERIMA KASIH, DAFTAR PUSTAKA, REFERENSI, REFERENCES`
5. Heading tanpa nomor/kata kunci → mengikuti level dari Docling, dibatasi ke `last_level + 1`.
6. Tidak boleh ada lompatan level (mis. 2 → 4); bila ada, turunkan ke `last_level + 1`.
7. Teks heading yang semuanya huruf besar **tidak diubah** (dipertahankan seperti di PDF).

## 7. Tahap 3 — Renderer Markdown

- `title` → `# Judul`; `heading` → `#` × level.
- `paragraph` → teks, dipisah satu baris kosong.
- `list_item` → `- teks`; bila diawali `1.`/`a.` pertahankan penomorannya.
- `table` → tabel GFM:
  - Baris header = baris dengan sel `is_header`, atau baris pertama bila tidak ada.
  - Sel gabungan: isi diulang di setiap sel yang dicakup; tabel ditandai `meta.complex = true`.
  - Karakter `|` di dalam sel di-escape menjadi `\|`, dan baris baru di dalam sel diganti spasi.
- `figure` → `![Gambar](figure-<page>-<n>)` diikuti caption bila ada. MVP tidak mengekspor file gambar.
- `caption` yang terhubung ke tabel/gambar diletakkan langsung di bawahnya sebagai `*caption*`.
- `formula` → blok `$$ … $$` berisi teks mentah, ditandai komentar `<!-- formula: raw -->`.
- `code` → blok kode berpagar.
- `footnote` → dikumpulkan di akhir dokumen di bawah `## Catatan Kaki`.
- Opsi `page_markers`: sisipkan `<!-- page: N -->` sebelum blok pertama tiap halaman.
- Opsi `front_matter` (default **aktif**):
  ```yaml
  ---
  title: "<judul>"
  source: "<nama file>"
  pages: <jumlah>
  generator: "caecilia-scribe <versi> (backend: docling)"
  ---
  ```
- Output diakhiri tepat satu newline. Line ending selalu `\n`.

## 8. Tahap 4 — Chunker

**ATURAN:** chunker ditulis sendiri di atas IR. **Jangan** memakai chunker bawaan Docling, supaya chunker tetap berfungsi setelah parser diganti.

### 8.1 Opsi

| Opsi | Default | Arti |
|---|---|---|
| `max_tokens` | 800 | Batas atas token per chunk |
| `min_tokens` | 64 | Chunk lebih kecil dari ini digabung ke chunk berikutnya dalam bagian induk yang sama, atau ke sub-bagiannya (§8.2 langkah 5) |
| `tokenizer` | `cl100k_base` | Nama encoding tiktoken |
| `exclude_references` | `false` | Bila aktif, chunk `role: "references"` tidak dimasukkan ke JSON |

### 8.2 Algoritma

1. Telusuri blok sesuai urutan, sambil menyimpan **stack heading** → `section_path` (list judul dari level teratas sampai saat ini; `title` tidak masuk).
2. Setiap `heading` membuka **bagian** baru. Bagian = heading itu + blok-blok setelahnya sampai heading berikutnya (level apa pun).
3. Untuk setiap bagian:
   - Bila total token ≤ `max_tokens` → satu chunk.
   - Bila lebih → pecah secara rakus (*greedy*) **di batas blok**.
   - Satu `paragraph` yang sendirian sudah > `max_tokens` → pecah di batas kalimat (regex `(?<=[.!?])\s+(?=[A-Z0-9"“(])`, dengan pengecualian singkatan umum seperti `dkk.`, `et al.`, `No.`, `hlm.`, `Tbk.`).
   - `table`, `formula`, `code` **tidak pernah dipecah**. Bila sendirian sudah > `max_tokens` → jadi chunk sendiri dengan `oversized: true`.
4. Teks setiap chunk diawali baris heading bagiannya (`## Judul Bagian`), supaya chunk bisa dipahami tanpa konteks lain. Chunk lanjutan dari bagian yang sama juga diberi heading yang sama.
5. Gabungkan chunk < `min_tokens` dengan chunk berikutnya bila `role` sama, hasil gabungannya ≤ `max_tokens`, dan chunk berikutnya adalah bagian sejajar (`section_path[:-1]` sama) **atau sub-bagiannya** (`section_path` chunk berikutnya diawali `section_path` chunk kecil). Gabungan ke sub-bagian memakai `section_path` sub-bagian itu, sedangkan gabungan bagian sejajar memakai `section_path` chunk pertama. **Chunk dengan `role` berbeda tidak pernah digabung.** (D-020)
6. Konten sebelum heading pertama (judul, penulis, afiliasi) → chunk dengan `section_path: ["_front"]`.
7. Hitung token dari **teks final chunk** (termasuk baris heading).
8. Bila `exclude_references` aktif, chunk dengan `role: "references"` tidak ditulis ke JSON. File `.md` tetap lengkap.

### 8.2a Label `role`

Setiap chunk diberi `role` agar pengguna RAG bisa memisahkan isi naskah dari bagian pendukung.

| `role` | Kapan | Cara deteksi |
|---|---|---|
| `front_matter` | Sebelum heading pertama (judul, penulis, afiliasi) | Posisi |
| `abstract` | Bagian ABSTRAK / ABSTRACT / INTISARI | Kata kunci heading |
| `body` | Semua bagian isi naskah | Default |
| `acknowledgment` | UCAPAN TERIMA KASIH / ACKNOWLEDGMENT | Kata kunci heading |
| `references` | DAFTAR PUSTAKA / REFERENSI / REFERENCES / BIBLIOGRAPHY | Kata kunci heading |
| `appendix` | LAMPIRAN / APPENDIX | Kata kunci heading |

- `role` diturunkan dari heading level teratas dalam `section_path`. Sub-bagian mewarisi role induknya.
- Pencocokan kata kunci tidak memperhatikan huruf besar/kecil dan boleh diawali nomor (`5. DAFTAR PUSTAKA`).
- Role yang sama juga ditulis ke blok IR di `block.meta["role"]`, supaya renderer dan MCP bisa memakainya.
- Daftar kata kunci disimpan di satu tempat (`chunking/roles.py`) agar mudah ditambah.

### 8.3 Skema output `<nama>.chunks.json`

```json
{
  "schema_version": "1.0",
  "generator": { "name": "caecilia-scribe", "version": "0.1.0", "backend": "docling" },
  "source": { "filename": "jurnal.pdf", "sha256": "…", "pages": 12 },
  "document": { "title": "Analisis …" },
  "options": { "max_tokens": 800, "min_tokens": 64, "tokenizer": "cl100k_base", "exclude_references": false },
  "chunks": [
    {
      "chunk_id": 7,
      "section_path": ["3. Metode", "3.2 Pengumpulan Data"],
      "role": "body",
      "pages": [5, 6],
      "types": ["heading", "paragraph", "table"],
      "tokens": 412,
      "oversized": false,
      "block_ids": ["b0101", "b0102", "b0103"],
      "text": "## 3.2 Pengumpulan Data\n\nData dikumpulkan …"
    }
  ],
  "warnings": []
}
```

- `chunk_id` mulai dari 0 dan berurutan.
- `pages` = daftar halaman unik yang tercakup, terurut.
- JSON ditulis dengan `ensure_ascii=False`, indentasi 2.

## 9. Antarmuka

### 9.1 API Python

```python
from caecilia_scribe import convert, ConvertOptions

result = convert("jurnal.pdf", ConvertOptions(chunks=True, max_tokens=800))
result.markdown      # str
result.chunks        # list[Chunk] | None
result.document      # Document (IR)
result.warnings      # list[str]
result.to_chunks_json()  # str
```

`ConvertOptions`: `chunks`, `max_tokens`, `min_tokens`, `tokenizer`, `exclude_references`, `page_markers`, `front_matter`, `max_pages`, `disabled_rules`, `backend` (default `"docling"`).

### 9.2 CLI

Nama perintah: `caecilia-scribe`.

```
caecilia-scribe convert INPUT [opsi]
  INPUT                 file .pdf atau folder
  -o, --out DIR         folder output (default: sama dengan input)
  --chunks              tulis juga <nama>.chunks.json
  --max-tokens INT      default 800
  --min-tokens INT      default 64
  --exclude-references  jangan masukkan chunk Daftar Pustaka ke JSON
  --page-markers        sisipkan <!-- page: N -->
  --no-front-matter
  --recursive           untuk folder: termasuk subfolder
  --overwrite           timpa output yang sudah ada (default: lewati)
  --disable-rule ID     bisa diulang
  --max-pages INT       default 300
  --strict              warning dianggap error
  -v, --verbose

caecilia-scribe info              versi, backend, lokasi cache model
caecilia-scribe mcp               (v0.2) jalankan MCP server via stdio
```

- Output: `<nama>.md` dan, bila `--chunks`, `<nama>.chunks.json`.
- Mode folder: tampilkan progres per file dan ringkasan di akhir (berhasil / dilewati / gagal).
- Exit code: `0` semua berhasil · `1` sebagian gagal (batch) · `2` input tidak valid · `3` error internal.
- Pesan untuk pengguna ditulis dalam bahasa Indonesia; pesan teknis di log `--verbose` boleh berbahasa Inggris.

### 9.3 MCP server (v0.2)

Transport stdio. Konfigurasi pengguna:

```json
{ "mcpServers": { "scribe": { "command": "uvx", "args": ["caecilia-scribe[mcp]", "mcp"] } } }
```

Tools:

| Tool | Input | Output |
|---|---|---|
| `get_pdf_outline` | `path` | Judul, jumlah halaman, daftar heading (level, teks, halaman), jumlah token total |
| `convert_pdf` | `path`, `page_markers?` | Markdown lengkap. Bila > 20.000 token, kembalikan error yang menyarankan `get_pdf_outline` + `read_pdf_section`. |
| `read_pdf_section` | `path`, `section` (teks heading atau nomor, cocok sebagian, tanpa memperhatikan huruf besar/kecil) | Markdown bagian itu beserta sub-bagiannya |

- Hanya membaca file lokal yang ada dan berekstensi `.pdf`; tidak pernah menulis file.
- Cache hasil konversi di `~/.cache/caecilia-scribe/<sha256>/` (IR dalam JSON), sehingga pemanggilan kedua instan.

## 10. Benchmark

### 10.1 Manifest

```yaml
# bench/manifest.yaml
- id: syn-001
  kind: synthetic
  features: [two_column, table]
- id: real-jurnal-007
  kind: real
  source_url: "https://…"
  license: "CC BY-SA 4.0"     # atau "private"
  features: [two_column, table, formula, bilingual_abstract]
```

### 10.2 Data sintetis

`build_synthetic.py` mengubah `datasets/synthetic/src/<id>.md` → `pdf/<id>.pdf` lewat Pandoc atau Typst, dengan variasi template (satu kolom, dua kolom, header/footer berulang, tabel, kata terpotong). File `.md` sumber otomatis disalin ke `gt/<id>.md`.

### 10.3 Data nyata
1. Pilih 10–20 PDF jurnal dari Drive dengan fitur yang beragam (lihat `features`).
2. Konversi dengan Gemini, ChatGPT, dan Claude; simpan di `results/<sistem>/<id>.md`.
3. Bandingkan ketiganya. Bagian yang berbeda dicek manual ke PDF aslinya.
4. Simpan hasil koreksi manual sebagai `gt/<id>.md`. **Ground truth wajib sudah dikoreksi manusia.**

### 10.4 Hak cipta
- `datasets/real/` dan `gt/real-*` masuk `.gitignore`, kecuali dokumen berlisensi CC yang mengizinkan distribusi ulang.
- Yang di-commit hanya `manifest.yaml` beserta `source_url`.

### 10.5 Metrik (`metrics.py`)

| Metrik | Cara | Rentang |
|---|---|---|
| `text_sim` | 1 − normalized Levenshtein pada teks polos (Markdown di-strip, spasi dirapatkan) | 0–1 |
| `heading_f1` | F1 dari pasangan (level, teks dinormalisasi) | 0–1 |
| `table_cell_acc` | Untuk tiap tabel GT yang berhasil dipasangkan, proporsi sel yang teksnya cocok | 0–1 |
| `noise_rate` | Proporsi baris output yang cocok dengan header/footer GT yang seharusnya dibuang | 0–1, makin kecil makin baik |
| `order_score` | Kendall tau antara urutan paragraf output dan GT (paragraf dipasangkan dengan fuzzy match ≥ 0.8) | −1–1 |

### 10.6 Runner & laporan
- `bench/run.py --systems scribe,docling_raw` menjalankan sistem lokal. `docling_raw` = export Markdown bawaan Docling tanpa pascaproses Scribe (baseline wajib).
- Sistem eksternal (gemini, chatgpt, claude) cukup dibaca dari `results/`.
- `report.py` menghasilkan `bench/REPORT.md`: tabel skor per sistem × metrik, rata-rata per `features`, dan 5 dokumen dengan skor terburuk.

## 11. Testing

- **Unit:** satu file test per aturan pascaproses, renderer, dan chunker, memakai IR buatan tangan. Tidak perlu Docling, jadi cepat.
- Kasus wajib:
  - `hyphenation`: `buku-\nbuku` → `buku-buku`; `pengem-\nbangan` → `pengembangan`; `non-\nformal` → `non-formal`
  - `headers_footers`: header jurnal di 10 dari 12 halaman terbuang; kalimat isi yang kebetulan berada di zona atas di 1 halaman tidak terbuang
  - `headings`: `2.1 Data` → level 3; `HASIL DAN PEMBAHASAN` → level 2; tidak ada lompatan level
  - `roles`: `DAFTAR PUSTAKA` dan `5. Referensi` → `references`; sub-bagian mewarisi role induk; chunk Kesimpulan tidak pernah digabung dengan chunk referensi
  - `chunker`: tabel tidak pernah terpotong; `section_path` benar; token per chunk ≤ `max_tokens` kecuali `oversized`; output deterministik
- **Integration:** 3 PDF sintetis kecil di `tests/fixtures/`, dijalankan end-to-end lewat Docling (ditandai `@pytest.mark.slow`).
- **Snapshot:** output Markdown fixture dibandingkan dengan file `.expected.md`.
- Target cakupan: ≥ 80% untuk `postprocess/`, `render/`, dan `chunking/`.

## 12. Packaging & rilis

- `pyproject.toml`:
  - `name = "caecilia-scribe"`, paket `caecilia_scribe`
  - `[project.scripts]`: `caecilia-scribe` → `caecilia_scribe.cli:app`
  - Extras: `mcp = ["mcp"]`, `bench = ["rapidfuzz", "pyyaml"]`, `dev = ["pytest", "ruff"]`
- Versi mengikuti SemVer, dimulai `0.1.0`.
- Alur rilis v0.1 (manual):
  1. `uv run pytest` dan `uv run ruff check` bersih
  2. `uv build`
  3. `uv publish --publish-url https://test.pypi.org/legacy/` → uji `pip install` dari TestPyPI di virtualenv baru
  4. `uv publish` ke PyPI
  5. Buat tag `v0.1.0` dan GitHub Release berisi ringkasan + cuplikan `REPORT.md`

## 13. Definition of Done — v0.1

- [ ] `caecilia-scribe convert` berjalan untuk file tunggal dan folder di Windows dan Linux
- [ ] Kelima aturan pascaproses + unit test lulus
- [ ] `--chunks` menghasilkan JSON sesuai §8.3
- [ ] PDF terenkripsi, rusak, dan hasil scan ditangani dengan pesan jelas
- [ ] Benchmark berjalan pada ≥ 10 dokumen sintetis + ≥ 4 dokumen nyata; ground truth dokumen nyata boleh berstatus draf asalkan ditandai di `bench/REPORT.md` (D-041)
- [ ] Rata-rata `text_sim`, `heading_f1`, dan `noise_rate` Scribe lebih baik dari `docling_raw`
- [ ] File `LICENSE` dan `NOTICE` ada di repo dan ikut masuk wheel/sdist
- [ ] Tidak ada dependency AGPL/GPL (dicek dengan `pip-licenses` atau sejenisnya)
- [ ] README: instalasi, contoh sebelum/sesudah, keterbatasan (belum ada OCR), tabel benchmark, bagian Lisensi & Kredit (Apache 2.0, wajib sertakan NOTICE)
- [ ] Terbit di PyPI
