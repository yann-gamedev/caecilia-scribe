<p align="center">
  <img src="https://raw.githubusercontent.com/yann-gamedev/caecilia-scribe/main/docs/assets/banner.svg" alt="Caecilia Scribe: dari PDF jurnal Indonesia ke Markdown yang siap dibaca AI" width="100%">
</p>

<p align="center">
  <a href="https://pypi.org/project/caecilia-scribe/"><img src="https://img.shields.io/pypi/v/caecilia-scribe?color=1F2A37&label=PyPI" alt="Versi di PyPI"></a>
  <a href="https://github.com/yann-gamedev/caecilia-scribe/blob/main/LICENSE"><img src="https://img.shields.io/badge/lisensi-Apache_2.0-B5402A" alt="Lisensi Apache 2.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-1F2A37" alt="Python 3.10 atau lebih baru">
  <img src="https://img.shields.io/badge/berjalan-lokal,_tanpa_API_key-46505C" alt="Berjalan lokal, tanpa API key">
</p>

<p align="center">
  <a href="https://yann-gamedev.github.io/caecilia-scribe/">Halaman proyek</a> ·
  <a href="#instalasi">Instalasi</a> ·
  <a href="#pemakaian">Pemakaian</a> ·
  <a href="#contoh-sebelumsesudah">Contoh</a> ·
  <a href="#benchmark">Benchmark</a> ·
  <a href="#keterbatasan">Keterbatasan</a>
</p>

# Caecilia Scribe

**Caecilia Scribe** adalah konverter PDF → Markdown open source yang hasilnya siap dibaca AI. Fokus awalnya jurnal ilmiah dan modul kuliah berbahasa Indonesia.

```bash
pip install caecilia-scribe
caecilia-scribe convert jurnal.pdf --chunks
```

| Fitur | Artinya |
|---|---|
| **Struktur terjaga** | Judul, heading bertingkat, paragraf, tabel, dan catatan kaki tetap pada tempatnya. |
| **Noise dibuang** | Header, footer, nomor halaman, dan masthead jurnal tidak ikut ke hasil. |
| **Paham bahasa Indonesia** | `ke-giatan` disambung menjadi `kegiatan`, sedangkan `buku-buku` dibiarkan. |
| **Siap untuk RAG** | Dokumen dipotong per bagian, lengkap dengan jalur heading, peran, halaman, dan jumlah token. |

## Kenapa proyek ini ada

Model bahasa membaca PDF jauh lebih baik bila PDF itu diubah dulu menjadi Markdown yang bersih. Konverter yang ada umumnya dibuat untuk dokumen berbahasa Inggris, sehingga jurnal Indonesia sering keluar berantakan:

- kata yang dipenggal di akhir baris tetap terpotong (`ke­ giatan`);
- header jurnal muncul berulang di tengah paragraf;
- paragraf terputus di batas kolom atau halaman;
- semua heading jatuh ke level yang sama.

Caecilia Scribe memakai [Docling](https://github.com/docling-project/docling) untuk membaca tata letak PDF, lalu merapikan hasilnya dengan aturan yang dibuat untuk jurnal Indonesia. Hasilnya Markdown yang bisa langsung dimasukkan ke LLM atau ke pipeline RAG.

<p align="center">
  <img src="https://raw.githubusercontent.com/yann-gamedev/caecilia-scribe/main/docs/assets/alur.svg" alt="Alur kerja: PDF dibaca Docling, dirapikan delapan aturan pascaproses, lalu ditulis sebagai Markdown dan chunks.json" width="100%">
</p>

## Instalasi

Butuh Python 3.10 atau lebih baru.

```bash
pip install caecilia-scribe
```

> **Catatan:** pada pemakaian pertama, Docling mengunduh model tata letak dan tabel (beberapa ratus MB) ke folder cache. Konversi pertama karena itu lebih lama, dan butuh koneksi internet. Lokasi cache bisa dilihat dengan `caecilia-scribe info`.

## Pemakaian

### CLI

```bash
# satu file -> jurnal.md di folder yang sama
caecilia-scribe convert jurnal.pdf

# ke folder lain, sekaligus menulis jurnal.chunks.json
caecilia-scribe convert jurnal.pdf -o hasil/ --chunks

# semua PDF di folder dan subfolder; tanpa chunk Daftar Pustaka
caecilia-scribe convert koleksi/ -o hasil/ --recursive --chunks --exclude-references
```

Opsi penting:

| Opsi | Fungsi |
|---|---|
| `-o, --out DIR` | Folder output (default: sama dengan input) |
| `--chunks` | Tulis juga `<nama>.chunks.json` |
| `--max-tokens N` / `--min-tokens N` | Batas ukuran chunk (default 800 / 64) |
| `--exclude-references` | Jangan masukkan chunk Daftar Pustaka ke JSON |
| `--page-markers` | Sisipkan `<!-- page: N -->` di Markdown |
| `--no-front-matter` | Jangan tulis front matter YAML |
| `--recursive` | Untuk folder: termasuk subfolder |
| `--overwrite` | Timpa output yang sudah ada (default: dilewati) |
| `--disable-rule ID` | Matikan satu aturan pascaproses (bisa diulang) |
| `--max-pages N` | Batas jumlah halaman PDF (default 300) |
| `--strict` | Peringatan dianggap gagal |

Kode keluar: `0` semua berhasil, `1` sebagian gagal (mode folder), `2` input tidak valid, `3` error internal. Lihat semua opsi dengan `caecilia-scribe convert --help`.

### API Python

```python
from caecilia_scribe import ConvertOptions, convert

result = convert("jurnal.pdf", ConvertOptions(chunks=True, max_tokens=800))

result.markdown          # str: Markdown lengkap
result.chunks            # list[Chunk] | None
result.document          # representasi internal dokumen (blok, halaman, bbox)
result.warnings          # list[str]
result.to_chunks_json()  # str: isi <nama>.chunks.json
```

Output API dan CLI deterministik: PDF dan opsi yang sama selalu menghasilkan byte yang sama.

## Contoh sebelum/sesudah

Potongan halaman pertama PDF sintetis `syn-002` (dua kolom, abstrak dwibahasa). Di bawah ini Markdown bawaan Docling, tanpa pascaproses:

```markdown
## Pengaruh Membaca Buku-Buku Cerita terhadap Kemampuan Menulis Siswa Sekolah Dasar

Program Studi Pendidikan Guru Sekolah Dasar, Universi­ tas Nusantara Raya

## ABSTRAK

Penelitian ini bertujuan untuk mengetahui pengaruh ke­ giatan membaca buku-buku cerita …

## 2. METODE PENELITIAN

## 2.1 Desain dan Partisipan
```

Hasil Caecilia Scribe untuk dokumen yang sama:

```markdown
---
title: "Pengaruh Membaca Buku-Buku Cerita terhadap Kemampuan Menulis Siswa Sekolah Dasar"
source: "syn-002.pdf"
pages: 2
generator: "caecilia-scribe 0.1.0 (backend: docling)"
---

# Pengaruh Membaca Buku-Buku Cerita terhadap Kemampuan Menulis Siswa Sekolah Dasar

Program Studi Pendidikan Guru Sekolah Dasar, Universitas Nusantara Raya

## ABSTRAK

Penelitian ini bertujuan untuk mengetahui pengaruh kegiatan membaca buku-buku cerita …

## 2. METODE PENELITIAN

### 2.1 Desain dan Partisipan
```

Yang berubah:

- judul menjadi `#`;
- kata yang dipenggal (`Universi­ tas`, `ke­ giatan`) disambung, sedangkan kata ulang (`buku-buku`) tetap;
- sub-bab `2.1` turun satu level di bawah `2.`;
- ditambah front matter berisi metadata.

### Contoh `chunks.json`

Dengan `--chunks`, setiap dokumen juga menghasilkan JSON.

<details>
<summary>Lihat contoh ringkas <code>syn-002.chunks.json</code></summary>

```json
{
  "schema_version": "1.0",
  "generator": { "name": "caecilia-scribe", "version": "0.1.0", "backend": "docling" },
  "source": { "filename": "syn-002.pdf", "sha256": "2fedb85d…", "pages": 2 },
  "document": { "title": "Pengaruh Membaca Buku-Buku Cerita terhadap Kemampuan Menulis Siswa Sekolah Dasar" },
  "options": { "max_tokens": 800, "min_tokens": 64, "tokenizer": "cl100k_base", "exclude_references": false },
  "warnings": [],
  "chunks": [
    {
      "chunk_id": 3,
      "section_path": ["1. PENDAHULUAN"],
      "role": "body",
      "pages": [1],
      "types": ["heading", "paragraph"],
      "tokens": 316,
      "oversized": false,
      "block_ids": ["b0011", "b0012", "b0013", "b0014"],
      "text": "## 1. PENDAHULUAN\n\nKemampuan menulis merupakan salah satu keterampilan …"
    }
  ]
}
```

</details>

Chunk dipotong mengikuti batas bagian dokumen. Setiap chunk membawa `section_path` (jalur heading) dan `role`, sehingga pipeline RAG bisa menyaring bagian pendukung. Nilai `role` yang mungkin:

| `role` | Bagian |
|---|---|
| `front_matter` | sebelum heading pertama (judul, penulis, afiliasi) |
| `abstract` | ABSTRAK / ABSTRACT / INTISARI |
| `body` | isi naskah |
| `acknowledgment` | UCAPAN TERIMA KASIH / ACKNOWLEDGMENT |
| `references` | DAFTAR PUSTAKA / REFERENSI / REFERENCES |
| `appendix` | LAMPIRAN / APPENDIX |

## Benchmark

Benchmark membandingkan Caecilia Scribe dengan Markdown bawaan Docling (`docling_raw`) pada 14 dokumen:

- 10 PDF sintetis dengan ground truth pasti;
- 4 jurnal nyata dengan ground truth draf, yang belum diperiksa pemilik.

Laporan lengkap ada di [`bench/REPORT.md`](https://github.com/yann-gamedev/caecilia-scribe/blob/main/bench/REPORT.md).

| Sistem | Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|---|
| **caecilia-scribe** | 14 | **0.961** | **0.925** | **0.782** | **0.000** | **0.992** |
| docling_raw | 14 | 0.873 | 0.535 | 0.741 | 0.002 | 0.960 |

Dipisah menurut jenis dokumen:

| Jenis | Sistem | text_sim | heading_f1 | table_cell_acc | noise_rate | order_score |
|---|---|---|---|---|---|---|
| sintetis (10) | caecilia-scribe | 0.987 | 0.992 | 0.969 | 0.000 | 1.000 |
| | docling_raw | 0.870 | 0.610 | 0.916 | 0.000 | 0.961 |
| nyata (4) | caecilia-scribe | 0.896 | 0.756 | 0.282 | 0.000 | 0.972 |
| | docling_raw | 0.881 | 0.350 | 0.276 | 0.009 | 0.956 |

Skor `table_cell_acc` dokumen nyata rendah karena dua dari tiga dokumen bertabel menyimpan tabelnya sebagai gambar, dan OCR belum didukung.

Cara menjalankan benchmark sendiri ada di [`bench/`](https://github.com/yann-gamedev/caecilia-scribe/tree/main/bench). PDF jurnal nyata tidak disertakan. Sumber dan lisensi tiap dokumen tercatat di [`bench/manifest.yaml`](https://github.com/yann-gamedev/caecilia-scribe/blob/main/bench/manifest.yaml).

Dataset nyata kini berisi 10 dokumen. Enam yang terbaru (`real-005`–`real-010`, semuanya berlisensi Creative Commons) belum punya ground truth, jadi belum masuk tabel di atas.

## Keterbatasan

- **Belum ada OCR.** PDF hasil scan, serta tabel dan rumus yang disimpan sebagai gambar, tidak terbaca. Untuk PDF yang tampaknya hasil scan, Scribe memberi peringatan.
- **Rumus masih mentah.** Rumus ditulis apa adanya dari lapisan teks PDF di dalam blok `$$` bertanda `<!-- formula: raw -->`, belum diubah ke LaTeX. Contoh: `x̄ = 1n ∑n i=1 xi`.
- **Kata ulang berubah bunyi.** Kata ulang dengan perubahan bunyi (`sayur-mayur`, `bolak-balik`) yang terpenggal di akhir baris sulit dibedakan dari pemenggalan biasa. Ada daftar pengecualian kecil untuk kata-kata umum, tetapi kata di luar daftar bisa tergabung (`sayurmayur`).
- **Blok kode kehilangan baris baru**, karena Docling tidak menyimpannya.
- **Penanda catatan kaki yang menempel pada angka** tidak bisa dipisahkan. Contohnya, tahun `2025` dengan penanda catatan kaki `2` keluar sebagai `20252.`, karena parser tidak menandai teks superskrip.

## Lisensi & Kredit

Caecilia Scribe dirilis di bawah [Apache License 2.0](https://github.com/yann-gamedev/caecilia-scribe/blob/main/LICENSE). Hak cipta © 2026 Christian Bagus Prasetya.

Setiap distribusi ulang, baik dalam bentuk asli maupun hasil modifikasi, **wajib menyertakan file [NOTICE](https://github.com/yann-gamedev/caecilia-scribe/blob/main/NOTICE)** sesuai ketentuan Apache 2.0.

Caecilia Scribe dibangun di atas [Docling](https://github.com/docling-project/docling) (MIT) untuk membaca tata letak PDF. Proyek ini sengaja tidak memakai dependency berlisensi GPL/AGPL, supaya tetap bisa dipakai di proyek apa pun.
