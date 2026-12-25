# Log Keputusan

Keputusan teknis yang tidak tertulis di SPEC. Format: lihat `AGENTS.md` §8.

## D-001 — Pin Docling ke versi 2.159.1 (2026-12-21)
- Konteks: SPEC §1 dan AGENTS.md §3.3 mewajibkan versi Docling di-pin. Per 2026-12-21, rilis stabil terbaru di PyPI adalah `docling 2.159.1` (lisensi MIT, `requires-python >=3.10,<4.0`, cocok dengan target proyek).
- Keputusan: `docling==2.159.1` di `pyproject.toml` (pin persis, tanpa extras; OCR tidak dipasang karena OCR mati di MVP). Semua contoh API Docling di SPEC diverifikasi terhadap versi ini di Fase 3. Naik versi hanya lewat keputusan baru di file ini, setelah test integrasi dan benchmark dijalankan ulang.
- Disetujui: pemilik (2026-12-21)

## D-002 — Build backend `uv_build` (2026-12-21)
- Konteks: SPEC §1 memakai `uv` untuk build dan publish, tetapi tidak menyebut build backend. `LICENSE` dan `NOTICE` wajib ikut masuk sdist dan wheel.
- Keputusan: memakai `uv_build` (lisensi MIT/Apache-2.0, hanya dipakai saat build, bukan dependency runtime). Mendukung *src layout* dan `license-files` (PEP 639), sehingga `LICENSE` dan `NOTICE` ikut ter-paket.
- Disetujui: pemilik (2026-12-21)

## D-003 — `ConvertResult` menyimpan `options` (2026-12-21)
- Konteks: SPEC §9.1 hanya menyebut `markdown`, `chunks`, `document`, `warnings`. Padahal `to_chunks_json()` wajib menulis bagian `options` dan `generator.backend` (SPEC §8.3), dan data itu tidak ada di keempat field tersebut.
- Keputusan: `ConvertResult` punya field tambahan `options: ConvertOptions` (default `ConvertOptions()`), diisi oleh `convert()`. `to_chunks_json()` menolak (`ValueError`) bila `chunks` bernilai `None`. Penyaringan chunk `references` untuk `exclude_references` belum dilakukan di `to_chunks_json()`; caranya diputuskan di Fase 6 (berkaitan dengan aturan `chunk_id` berurutan).
- Disetujui: pemilik (2026-12-21)

## D-004 — Pesan exception berbahasa Indonesia; opsi menolak field asing (2026-12-21)
- Konteks: pesan `InvalidInputError` dkk. akan diteruskan CLI ke pengguna (SPEC §9.2 mewajibkan bahasa Indonesia), sementara AGENTS.md §3.6 mewajibkan kode berbahasa Inggris.
- Keputusan: teks pesan exception yang ditujukan ke pengguna ditulis dalam bahasa Indonesia; nama kelas, docstring, dan pesan validasi internal pydantic tetap bahasa Inggris. `ConvertOptions` memakai `extra="forbid"` supaya salah ketik nama opsi langsung ketahuan.
- Disetujui: pemilik (2026-12-21)

## D-005 — Pandoc + Typst untuk membangun PDF sintetis (2026-12-21)
- Konteks: tugas 2.1 meminta pemilihan alat Markdown → PDF. Pemilik memilih memasang keduanya.
- Keputusan: Pandoc 3.15 mengubah Markdown → Typst memakai template di `bench/templates/`, lalu Typst 0.15.1 meng-compile Typst → PDF. Keduanya hanya dipanggil oleh `bench/build_synthetic.py` sebagai program eksternal. Keduanya bukan dependency Python, tidak di-import, dan tidak ikut didistribusikan. Pandoc berlisensi GPL-2.0-or-later. Karena hanya dijalankan sebagai alat terpisah, lisensinya tidak menular ke paket. Typst berlisensi Apache-2.0. Pemasangan di Windows: `winget install Typst.Typst` dan `winget install JohnMacFarlane.Pandoc`. Build dibuat deterministik dengan `--ignore-system-fonts` (hanya font bawaan Typst) dan `--creation-timestamp 0`. PDF hasil build di-commit, jadi benchmark bisa dijalankan tanpa memasang kedua alat ini. Versi lain bisa menghasilkan byte berbeda, dan skrip akan memperingatkannya.
- Disetujui: pemilik (2026-12-21, memilih memasang Typst dan Pandoc)

## D-006 — Konvensi dokumen sintetis dan ground truth (2026-12-21)
- Konteks: ground truth (GT) adalah salinan persis sumber Markdown (SPEC §10.2), jadi teks di PDF harus sama dengan sumbernya.
- Keputusan:
  - Typst tidak punya pola pemenggalan bahasa Indonesia. Template memakai `lang: "tr"` hanya untuk pemenggalan, karena pola suku kata bahasa Turki mirip bahasa Indonesia. Semua teks lokal Typst dimatikan.
  - Caption ditulis lengkap di sumber (`Gambar 1. …`, `Tabel 1. …`). Typst tidak menambahkan label atau nomor sendiri.
  - Tanda kutip pintar Pandoc dimatikan (`markdown-smart`).
  - Baris judul tabel panjang tidak diulang di halaman berikutnya.
  - Judul dokumen ditulis sebagai `# …` di isi (bukan di front matter), dan bagian memakai `##`. Dengan begitu, struktur GT sama dengan output Scribe yang diharapkan.
  - Front matter sumber (`template`, `journal`) ikut tersalin ke GT. Metrik di Fase 8 harus membuang front matter YAML. Teks `journal` adalah header berulang yang seharusnya dibuang, jadi bisa dipakai untuk `noise_rate`.
  - Tabel dengan sel gabungan (syn-006) memakai *grid table* Pandoc. Akibatnya, GT-nya bukan tabel GFM, dan pengurai tabel di `metrics.py` (Fase 8) harus menanganinya.
- Disetujui: pemilik (2026-12-21)

## D-007 — Temuan API Docling 2.159.1 (2026-12-21)
- Konteks: tugas 3.1 meminta ringkasan API Docling versi yang di-pin. Semua temuan di bawah diverifikasi langsung ke kode paket yang terpasang (`docling` 2.159.1, `docling-core` 2.110.0, `docling-parse` 7.29.1).
- Temuan:
  - **Converter:** `DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_cls=…, pipeline_options=PdfPipelineOptions(…))})`, lalu `convert(path, raises_on_error=False, max_num_pages=N)` yang mengembalikan `ConversionResult` (`status`, `errors`, `input.page_count`, `document`).
  - **Opsi:** default `do_ocr` adalah **True**, jadi harus dimatikan secara eksplisit. `do_table_structure=True` (TableFormer, mode `accurate`). `do_code_enrichment`, `do_formula_enrichment`, `do_picture_classification`, `do_picture_description`, dan `do_chart_extraction` default-nya False, tetapi tetap ditulis eksplisit.
  - **Urutan baca:** `DoclingDocument.iterate_items(included_content_layers=…)`. Header dan footer halaman ada di lapisan `ContentLayer.FURNITURE`, bukan di `BODY`, jadi tidak muncul bila lapisan tidak disebut.
  - **Label:** `title`, `section_header` (dengan `level`), `text`, `list_item` (dengan `enumerated` dan `marker`), `table`, `picture`, `caption` (anak dari tabel/gambar), `formula`, `code`, `footnote`, `page_header`, `page_footer`, dan beberapa label lain. Pada PDF sintetis, judul tidak pernah terdeteksi sebagai `title`; semuanya `section_header` level 1.
  - **Provenance:** `item.prov[i]` berisi `page_no` dan `bbox` (`l, t, r, b`) dalam pt dengan `coord_origin=BOTTOMLEFT`. Ukuran halaman ada di `doc.pages[n].size`. Satu item bisa punya beberapa prov bila Docling sendiri menyambung paragraf lintas kolom atau halaman.
  - **Tabel:** `item.data.table_cells` dengan offset baris/kolom setengah-terbuka (`start_*`/`end_*`), `column_header`, dan `row_header`. Sel gabungan di baris judul terdeteksi. *Rowspan* di badan tabel (syn-006 Tabel 2) tidak terdeteksi. Tabel yang terpotong ke halaman berikutnya (syn-005) menjadi **dua** item tabel.
  - **Rumus:** dengan enrichment mati, `text` kosong dan teks mentahnya ada di `orig`. Pada blok kode, baris baru hilang.
  - **Error:** PDF terenkripsi menghasilkan status FAILURE dengan pesan "the document is encrypted and requires a password" (`PdfPasswordError` dari docling-parse). PDF rusak menghasilkan FAILURE dengan pesan "unable to find trailer dictionary". Bila jumlah halaman melebihi `max_num_pages`, status FAILURE dan `input.page_count` tetap terisi.
  - **Pemenggalan:** `PageAssembleModel.sanitize_text` menghapus tanda hubung di akhir baris dan menyambung kata, sehingga kata ulang rusak (`buku-` + `buku` menjadi `bukubuku`). Soft hyphen dibiarkan sebagai `\xad ` (soft hyphen diikuti spasi). Perilaku ini tidak bisa diatur lewat opsi.
  - **Kinerja:** sekitar 2–30 detik per dokumen sintetis di CPU, setelah model diunduh pada pemakaian pertama.
- Disetujui: pemilik (2026-12-21)

## D-008 — Keputusan implementasi `docling_backend` (2026-12-21)
- Konteks: hal-hal yang tidak dijawab SPEC §5.2/§5.3, berdasarkan temuan D-007.
- Keputusan:
  - **Perakitan teks:** pipeline di-subclass (`_ScribePdfPipeline` mengganti `assemble_model`). Tanda hubung keras di akhir baris disimpan sebagai `-\n` untuk aturan `hyphenation` (SPEC §6.3), soft hyphen langsung disambung, dan baris lain dipisah spasi. Normalisasi karakter tetap memakai milik Docling. Cara ini dipilih pemilik pada 2026-12-21. Pada PDF sintetis, kesebelas kata ulang yang terpotong tetap terbaca.
  - **Header/footer:** lapisan `FURNITURE` ikut dibaca. Header disisipkan di awal halamannya dan footer di akhir, supaya aturan `headers_footers` dan `paragraph_merge` bisa memakainya.
  - **Rumus:** rumus memakai `orig` bila `text` kosong.
  - **Daftar bernomor:** penanda `1.`/`a.` ditaruh di depan teks (`meta.list_marker`, `meta.enumerated`). Penanda butir dibuang.
  - **Caption:** diberi `meta.caption_of` berisi id tabel/gambar induknya.
  - **Bbox:** bbox diambil dari prov pertama, dinormalisasi ke 0..1 dengan `y0` di atas, lalu dibulatkan 6 desimal. `page_end` diisi bila prov terakhir ada di halaman lain.
  - **Judul:** `Document.title` diambil dari blok `title` pertama. Bila tidak ada, nilainya `None`.
  - **Batas halaman:** batas `max_pages` diteruskan ke Docling (`max_num_pages`), jadi PDF yang terlalu panjang langsung ditolak tanpa diproses.
  - **Pesan error:** pesan Docling diterjemahkan ke `EncryptedPdfError`, `ParseError`, dan `InvalidInputError`.
  - **Baseline:** `export_raw_markdown()` memakai pipeline Docling bawaan dengan OCR mati, dan dipakai oleh `bench/runners/docling_raw.py`. Dengan begitu import Docling tetap hanya di `parsers/`.
  - **Fixture PDF:** PDF terenkripsi, rusak, dan kosong ditulis sebagai byte di `tests/pdf_bytes.py`, tanpa library tambahan. Pemilik menolak penambahan `pypdf`.
- Keterbatasan yang diketahui (untuk fase berikutnya):
  - Penggabungan paragraf lintas kolom bawaan Docling (`ReadingOrderModel._merge_elements`) masih menghapus tanda hubung kata ulang tepat di batas kolom atau halaman.
  - Judul tidak terdeteksi pada PDF sintetis, sehingga front matter `title` akan kosong.
  - Rentang angka yang terpotong (`45-\n58`) juga sampai ke aturan `hyphenation`.
  - SPEC §6.1 menghapus "blok yang kosong setelah dinormalisasi", padahal blok `table` dan `figure` memang ber-`text` kosong. Ini perlu diputuskan di Fase 4.
- Disetujui: pemilik (2026-12-21)

## D-009 — Penyesuaian aturan pascaproses terhadap SPEC §6 (2026-12-21)
- Konteks: tiga aturan SPEC §6 akan merusak hasil bila diterapkan apa adanya (ditemukan pada PDF sintetis dan fixture). Pemilik memilih opsi yang direkomendasikan untuk ketiganya.
- Keputusan:
  - **§6.1 `unicode_norm`:** blok kosong setelah normalisasi hanya dihapus bila tipenya berbasis teks. `table` dan `figure` tidak pernah dihapus karena teksnya memang kosong.
  - **§6.3 `hyphenation`, angka dan huruf tunggal:** tanda hubung dipertahankan bila potongan kiri berakhir angka, potongan kanan diawali angka, atau salah satu potongan hanya satu karakter (`45-58`, `uji-t`, `sinar-X`). Potongan hanya digabung tanpa tanda hubung bila kedua sisinya huruf.
  - **§6.3 `hyphenation`, kata ulang:** selain `kiri == kanan` dan `kanan = kiri + akhiran`, tanda hubung juga dipertahankan bila ada kata dasar ≥ 3 huruf yang menjadi akhir potongan kiri sekaligus awal potongan kanan (`kemerah-merahan`, `bermain-main`, `berlari-lari`). Bila kata dasarnya < 3 huruf (`me-` + `mengaruhi`), potongan digabung (`memengaruhi`). Ditambah daftar pengecualian kecil untuk kata ulang berubah bunyi (`sayur-mayur`, `bolak-balik`, `tolong-menolong`, dst.).
- Disetujui: pemilik (2026-12-21)

## D-010 — `pytest-cov` untuk mengukur cakupan test (2026-12-21)
- Konteks: kriteria selesai Fase 4 meminta cakupan `postprocess/` ≥ 80%.
- Keputusan: `pytest-cov` 7.1.0 (MIT; menarik `coverage` 7.18.0 berlisensi Apache-2.0 dan `pluggy` berlisensi MIT) ditambahkan ke extra `dev` saja. Cara menjalankan: `uv run pytest -m "not slow" --cov=caecilia_scribe.postprocess --cov-report=term-missing`.
- Disetujui: pemilik (2026-12-21)

## D-011 — Detail implementasi pascaproses dan perbaikan dari uji sintetis (2026-12-21)
- Konteks: hal-hal yang tidak dijawab SPEC §6 saat aturan diimplementasikan, ditambah dua perbaikan dari tugas 4.8 (uji pada 10 PDF sintetis).
- Keputusan:
  - **Jejak aturan:** setiap blok yang diubah sebuah aturan mendapat `meta.rules` (daftar ID aturan). Aturan `hyphenation` juga mencatat hasil sambungannya di `meta.hyphen_joins`.
  - **Pipeline:** pipeline bekerja pada salinan IR, sehingga dokumen milik pemanggil tidak pernah berubah. ID aturan yang tidak dikenal di `disabled_rules` langsung ditolak dengan `InvalidInputError` sebelum PDF diparse.
  - **`unicode_norm`:** spasi di dalam blok `code` tidak dirapatkan. Baris baru (`\n`) dipertahankan, karena dipakai aturan `hyphenation`.
  - **`headers_footers`:** sebuah teks dianggap berulang bila muncul di ≥ 50% halaman dan minimal di 3 halaman; angka diabaikan saat membandingkan. Paragraf di zona atas/bawah yang tidak berisi huruf maupun angka juga dibuang. Contohnya sisa `·` dari footer `- 1 -` yang dipecah Docling (ditemukan di syn-005).
  - **`hyphenation` lintas blok:** pemenggalan antarblok ditangani `paragraph_merge` memakai fungsi yang sama (`join_across`).
  - **`paragraph_merge`:**
    - Header, footer, dan catatan kaki di antara dua paragraf tidak menghalangi penggabungan. Semua blok lain menghalangi: heading, tabel, gambar, butir daftar, caption, rumus, dan kode.
    - "Beda kolom" berarti tumpang-tindih horizontalnya < 50% dari kotak yang lebih sempit.
    - "Dasar area teks" berarti tepi bawah paragraf berjarak ≤ 0,02 dari blok isi terbawah di dokumen.
  - **`headings`:**
    - Heading tanpa nomor memakai level Docling + 1, karena level 1 dipakai `title`. Bila level Docling tidak ada, levelnya 2.
    - Huruf `I`, `V`, `X` dibaca sebagai angka Romawi, kecuali melanjutkan urutan huruf (…`H.` → `I.`).
    - Heading huruf (`A.`, `B.`) berada satu level di bawah heading terakhir yang bukan heading huruf, sehingga `A.` dan `B.` sejajar.
    - Bila tidak ada `title` di halaman 1, `title` pertama di halaman lain yang dipakai.
  - **Parser:** opsi `do_char_normalization` di docling-parse dimatikan untuk pipeline Scribe. Opsi ini mengubah en-dash, em-dash, dan tanda minus menjadi `-`, sehingga rentang halaman `45–58` di semua daftar pustaka sintetis rusak. Normalisasi karakter tetap dikerjakan `unicode_norm`. Pipeline bawaan untuk baseline `docling_raw` tidak diubah.
  - **Parser:** en-dash atau em-dash yang menempel di akhir baris disambung tanpa spasi (`45–` + `58.` → `45–58.`).
- Disetujui: pemilik (2026-12-21)

## D-012 — Penambahan aturan dari uji sintetis Fase 4 (2026-12-21)
- Konteks: tugas 4.8 menemukan tiga perilaku yang mengikuti SPEC, tetapi hasilnya salah pada PDF sintetis. Pemilik menyetujui usulan perbaikannya. SPEC tidak diubah; keputusan ini melengkapi SPEC §6.2 dan §6.5.
- Keputusan:
  - **§6.5 judul (4.8c):** bila dokumen tidak punya blok `title`, heading pertama di halaman 1 dijadikan `title`. Syaratnya, heading itu bukan heading bernomor, Romawi, huruf, atau kata kunci bagian, dan tidak ada heading semacam itu sebelumnya. Docling tidak pernah memberi label `title` pada PDF sintetis.
  - **§6.5 lampiran (4.8d):** heading `Lampiran <huruf/angka>` atau `Appendix <huruf/angka>` berada satu level di bawah heading `LAMPIRAN`/`APPENDIX` terdekat. Bila tidak ada heading induk seperti itu, aturan biasa yang berlaku.
  - **§6.2 peringatan (4.8f):** ambang ">30% blok terbuang" hanya menghitung blok yang dibuang lewat heuristik zona. Blok yang sudah berlabel `page_header`/`page_footer`/`page_number` dari parser tetap dibuang, tetapi tidak dihitung. Tanpa ini, dokumen pendek dengan header/footer asli memicu alarm palsu.
- Hasil: heading F1 di kesepuluh PDF sintetis naik dari 0,67–0,95 menjadi 1,00, dan peringatan palsu di syn-005 hilang.
- Disetujui: pemilik (2026-12-21)

## D-013 — Keputusan Fase 5: tabel panjang, catatan kaki, header tabel, `markdown-it-py` (2026-12-21)
- Konteks: SPEC §7 tidak menjawab empat hal berikut. Dua di antaranya berasal dari temuan 4.8e dan 4.8g. Pemilik memilih opsi yang direkomendasikan untuk keempatnya.
- Keputusan:
  - **Aturan ke-6 `table_merge`:** aturan pascaproses baru yang berjalan setelah `headers_footers` dan bisa dimatikan lewat `disabled_rules`. Ini menambah SPEC §6, yang menyebut lima aturan. Tabel B disatukan ke tabel A bila semua syarat ini terpenuhi:
    - B ada di halaman tepat setelah halaman terakhir A dan menjadi blok isi teratas di halamannya;
    - A menjadi blok isi terbawah di halamannya;
    - jumlah kolom A dan B sama;
    - B tidak punya caption sendiri.

    Baris pertama B dibuang bila sama dengan baris header A (header yang diulang). Blok B dihapus dari posisinya, sehingga urutan baca syn-005 ikut benar. Hasil gabungannya mendapat `page_end` dan `meta.merged_from`.
  - **Catatan kaki:** ditulis sebagai footnote GFM (`[^1]: teks`) di bawah `## Catatan Kaki`. Nomornya diambil dari angka di awal teks catatan kaki. Di teks isi pada halaman yang sama, kemunculan pertama nomor itu yang menempel pada huruf (`daerah1.`) diganti `daerah[^1].`. Bila tidak ketemu, teks isi dibiarkan.
  - **Header tabel bertingkat:** semua baris header di bagian atas tabel diratakan menjadi satu baris header GFM. Teks yang bertumpuk digabung per kolom (`Tahun 2025 Negeri`), dan tabel ditandai `meta.complex = true`.
  - **`markdown-it-py` 4.4.0 (MIT):** ditambahkan ke extra `dev` saja, untuk test yang mem-parse ulang Markdown hasil konversi. Paket ini sudah terpasang sebagai dependency tak langsung Docling.
- Disetujui: pemilik (2026-12-21)

## D-014 — Detail implementasi renderer (2026-12-21)
- Konteks: hal-hal yang tidak dijawab SPEC §7 saat renderer diimplementasikan.
- Keputusan:
  - **Renderer murni:** `render_markdown(doc, opts, version=…)` tidak mengubah IR. Penanda `meta.complex` dipasang di `convert()` lewat `mark_complex_tables()`. Parameter `version` membuat snapshot test tidak bergantung pada versi paket.
  - **Judul:** aturan `headings` mengisi `Document.title` dengan teks blok `title` yang dipilihnya, termasuk judul yang ditetapkan lewat D-012. Bila tidak ada judul, front matter berisi `title: ""`.
  - **YAML:** semua string di front matter ditulis sebagai string JSON. String JSON sah sebagai skalar YAML ber-kutip-ganda, jadi tanda kutip, backslash, dan karakter kontrol ter-escape dengan benar.
  - **Escape:** di dalam paragraf, hanya awal baris yang mengubah struktur yang di-escape: `#` heading, `>` kutipan, dan baris berisi `---`/`===` (garis atau heading setext). Teks lain ditulis apa adanya supaya tetap mudah dibaca AI.
  - **Butir daftar:** baris baru di dalam butir diganti spasi. Butir bernomor (`meta.enumerated` atau diawali `1.`/`a.`) ditulis apa adanya, sedangkan butir lain diberi `- `.
  - **Gambar:** `n` pada `figure-<page>-<n>` adalah urutan gambar di halaman itu, mulai dari 1.
  - **Caption:** caption yang terhubung (`meta.caption_of`) selalu ditulis di bawah tabel/gambarnya, walaupun Docling menaruhnya di atas. Caption yatim ditulis di tempatnya. Tanda `*` di dalam caption di-escape.
  - **Catatan kaki:** label diambil dari nomor catatan kaki. Bila nomor yang sama muncul lagi di halaman lain, labelnya menjadi `<n>-p<halaman>`. Penanda halaman `<!-- page: N -->` tidak ditulis untuk catatan kaki, karena catatan kaki dipindah ke akhir dokumen.
  - **Header dan footer:** bila aturan `headers_footers` dimatikan, header/footer dirender sebagai paragraf biasa.
  - **Kode:** pagar kode minimal tiga backtick, dan selalu lebih panjang dari deretan backtick terpanjang di dalam kode.
- Disetujui: pemilik (2026-12-21)

## D-015 — Aturan ke-7 `float_order` dan keterbatasan penanda catatan kaki (2026-12-21)
- Konteks: dua temuan uji PDF sintetis Fase 5 (tugas 5.13 dan 5.14). SPEC §6 dan §7 tidak menjawabnya.
- Keputusan:
  - **Aturan ke-7 `float_order`:** aturan pascaproses baru yang berjalan setelah `table_merge` dan sebelum `hyphenation`, dan bisa dimatikan lewat `disabled_rules`. Ini menambah SPEC §6. Docling meletakkan tabel yang lebih sempit dari kolom teks (tabel di tengah halaman) di akhir alur halamannya. Untuk setiap `table` atau `figure` yang punya bbox:
    - dicari blok *sebelumnya* dalam urutan baca, di halaman yang sama, yang sekolom dan bagian atasnya berada di bawah tepi bawah tabel/gambar (toleransi 0,005);
    - bila ada, tabel/gambar beserta caption yang terhubung (`meta.caption_of`) dipindah tepat sebelum blok pertama semacam itu;
    - header, footer, nomor halaman, dan catatan kaki tidak pernah dipakai sebagai patokan;
    - blok yang dipindah mendapat `meta.moved_before` (ID patokan) dan `meta.rules`.
  - **Arti "sekolom" di aturan ini:** kolom adalah belahan halaman, bukan lebar teks. Sebuah kotak termasuk setiap belahan yang dicapainya melewati garis tengah halaman (toleransi selokan 0,02). Dua kotak sekolom bila punya belahan yang sama. Alasannya: bbox heading pendek hanya selebar teksnya, sehingga tidak bertumpang-tindih dengan tabel di tengah (syn-001: `4. Latihan` pada x 0,12–0,25, tabel pada x 0,35–0,65). Ukuran tumpang-tindih yang dipakai `paragraph_merge` tidak cocok di sini.
  - **Keterbatasan (5.14):** penanda catatan kaki yang menempel pada angka (`2025` + `2` → `20252.`, syn-004) dibiarkan, karena Docling tidak menandai superskrip dan pemisahannya tidak bisa dilakukan dengan aman. Dicatat di README.
- Hasil: dari 10 PDF sintetis, hanya dua tabel yang dipindah, yaitu tabel `3. Ringkasan` di syn-001 dan tabel `3. Jadwal Penyusunan` di syn-009. Keduanya kini berada tepat di bawah headingnya. Delapan PDF lain tidak berubah.
- Disetujui: pemilik (2026-12-21)

## D-016 — Detail penghitung token (2026-12-21)
- Konteks: SPEC §8.1 hanya menyebut tiktoken `cl100k_base` dengan fallback `len(text) / 4`. Tugas 6.1 memunculkan tiga hal yang tidak dijawab SPEC.
- Keputusan:
  - **Kapan fallback dipakai:** setiap kegagalan memuat encoding memicu fallback `ceil(len(text) / 4)`. Ini termasuk tiktoken tidak terpasang, tidak ada jaringan untuk mengunduh file BPE saat pertama dipakai, dan nama encoding yang tidak dikenal. Kegagalan juga di-cache, jadi pemuatan tidak dicoba ulang di setiap panggilan.
  - **Pelaporan:** fungsi `uses_fallback()` menandai bahwa hitungan hanya perkiraan. `convert()` akan memakainya untuk menambah peringatan saat chunker disambungkan (tugas 6.10).
  - **Token khusus:** teks seperti `<|endoftext|>` di dalam PDF dihitung sebagai teks biasa (`disallowed_special=()`), tidak memicu error.
- Disetujui: pemilik (2026-12-21)

## D-017 — Pencocokan kata kunci `role` (2026-12-21)
- Konteks: SPEC §8.2a memberi daftar kata kunci dan menyebut pencocokan tidak peka huruf besar/kecil dan boleh diawali nomor. SPEC tidak menjawab seberapa longgar pencocokannya dan bentuk ejaan lain yang diterima (tugas 6.2).
- Keputusan:
  - **Pencocokan penuh:** setelah label di depan dibuang, sisa teks heading harus *sama persis* dengan kata kunci. Jadi `Tinjauan Pustaka` dan `Referensi Silang Antarbab` tetap `body`.
  - **Yang diabaikan:** huruf besar/kecil, spasi berulang, `:` atau `.` di akhir, dan label di depan. Label yang dikenali: `5.`, `5`, `6.1`, angka Romawi (`V.`), dan satu huruf (`E.`).
  - **Lampiran berlabel:** `Lampiran A`, `Appendix 2: Kuesioner`, dan sejenisnya dianggap `appendix`, walaupun tidak ada heading `LAMPIRAN` di atasnya. `Lampiran yang Perlu Disiapkan` tetap `body`.
  - **Kata kunci tambahan di luar tabel SPEC:**
    - `acknowledgments`, `acknowledgement`, `acknowledgements` (ejaan lain);
    - `appendices` dan `lampiran-lampiran` (bentuk jamak; sama seperti yang sudah dipakai aturan `headings`).
  - **Satu sumber:** semua kata kunci ada di `ROLE_KEYWORDS` di `chunking/roles.py`. Modul ini tidak meng-import `postprocess`, supaya chunker hanya bergantung pada IR.
- Disetujui: pemilik (2026-12-21)

## D-018 — Penulisan `role` ke blok IR (2026-12-21)
- Konteks: tugas 6.3. SPEC §8.2a menyebut role diturunkan dari heading level teratas dalam `section_path` dan sub-bagian mewarisi role induknya. SPEC tidak menjawab beberapa detail berikut.
- Keputusan:
  - **Fungsi:** `assign_roles(doc)` di `chunking/roles.py` menulis `block.meta["role"]` ke semua blok, langsung pada dokumen yang diberikan (seperti `mark_complex_tables()`).
  - **"Heading level teratas"** berarti heading yang tidak punya heading terbuka di atasnya dalam `section_path`. Heading berikutnya dengan level sama atau lebih tinggi menutupnya dan membuka role baru.
  - **`front_matter`:** semua blok sebelum heading pertama, termasuk blok `title`. `title` tidak dihitung sebagai heading. Dokumen tanpa heading seluruhnya `front_matter`.
  - **Heading tanpa level** (mis. bila aturan `headings` dimatikan) dihitung level 2, sama dengan level bagian dari aturan `headings`.
  - **Blok lain** (catatan kaki, caption, tabel, gambar) mendapat role bagian tempat blok itu berada.
  - **Kata kunci bersarang:** heading kata kunci di bawah bagian isi (mis. `Daftar Pustaka` di bawah `BAB V PENUTUP`) tetap mewarisi role induknya, `body`, sesuai bunyi SPEC. Di 10 PDF sintetis kasus ini tidak muncul: semua heading kata kunci berada di level teratas.
- Disetujui: pemilik (2026-12-21)

## D-019 — Detail implementasi chunker, langkah 1–4 (2026-12-21)
- Konteks: tugas 6.4–6.6. SPEC §8.2 tidak menjawab hal-hal berikut.
- Keputusan:
  - **Teks chunk dari renderer:** renderer kini punya `render_pieces()`, yang merender satu blok per potongan. `render_markdown()` dan chunker sama-sama memakainya, jadi teks blok di chunk sama persis dengan file `.md`, termasuk tautan catatan kaki dan nomor gambar. Output Markdown tidak berubah (snapshot test lulus).
  - **Baris heading chunk:** selalu `## <teks heading>`, apa pun level headingnya, mengikuti bunyi SPEC §8.2 langkah 4 dan contoh JSON di §8.3 (`"## 3.2 Pengumpulan Data"`). Hierarki tetap tersimpan di `section_path`. Akibatnya, heading level 3 di file `.md` tertulis `###`, tetapi di chunk tertulis `##`.
  - **Blok heading di metadata:** blok heading hanya dicatat di chunk *pertama* bagiannya (`block_ids`, `types`, `pages`). Di chunk lanjutan, baris heading hanya konteks, dan bagiannya tetap terlihat dari `section_path`.
  - **Bagian yang hanya berisi heading** (mis. `2. Metode` yang langsung diikuti `2.1 Data`) menjadi chunk tersendiri berisi baris heading saja. Penggabungannya diatur langkah 5 (tugas 6.7).
  - **Caption** yang terhubung ikut chunk tabel/gambarnya dan tidak pernah terpisah. **Catatan kaki** ditulis sebagai `[^n]: teks` di chunk bagian tempat catatan kaki itu berada.
  - **Batas dihitung dari teks final:** sebuah blok masuk ke chunk selama teks akhir chunk (termasuk baris heading) ≤ `max_tokens`.
  - **Oversized:** selain `table`, `formula`, dan `code`, setiap blok lain yang sendirian tidak muat (mis. butir daftar yang sangat panjang) dan setiap *kalimat* yang sendirian tidak muat juga menjadi chunk sendiri dengan `oversized: true`. Paragraf yang dipecah per kalimat bisa muncul di beberapa chunk. Kalimat-kalimat dari satu paragraf yang masuk ke chunk yang sama digabung kembali dengan satu spasi.
  - **Pemecahan kalimat:** memakai regex SPEC apa adanya. Akibatnya, tidak ada pemotongan setelah tanda kutip atau kurung penutup (`"Selesai." Lalu`). Singkatan yang dikecualikan:
    - dari SPEC: `dkk.`, `et al.`, `No.`, `hlm.`, `Tbk.`;
    - tambahan: `dll.`, `dsb.`, `Dr.`, `Prof.`, `Vol.`, `Hal.`, `Ed.`, `Eds.`, dan inisial satu huruf kapital (`J. Doe`).

    Pencocokannya tidak peka huruf besar/kecil.
  - **Role:** chunker membaca `block.meta["role"]`. Bila IR belum punya role, role dihitung pada salinan dokumen, sehingga dokumen pemanggil tidak berubah.
  - **Sudah ikut dikerjakan:** bagian `["_front"]`, `chunk_id` berurutan, serta `pages` dan `types` sudah terisi, karena dibutuhkan untuk membentuk `Chunk`. Test khusus untuk itu tetap dikerjakan di tugas 6.8–6.9.
- Hasil: dari 10 PDF sintetis, dengan `max_tokens` 800 maupun 120, tidak ada chunk yang melewati batas tanpa tanda `oversized`. Di batas 800, satu-satunya chunk oversized adalah tabel 41 baris syn-005 (861 token).
- Disetujui: pemilik (2026-12-21)

## D-020 — Penggabungan chunk kecil, `exclude_references`, dan perbaikan pengisian kalimat (2026-12-21)
- Konteks: tugas 6.7–6.8. SPEC §8.2 langkah 5–8 tidak menjawab hal-hal berikut.
- Keputusan:
  - **Penggabungan berantai:** chunk < `min_tokens` menyerap chunk berikutnya bila `section_path[:-1]` dan `role` sama, dan hasilnya ≤ `max_tokens`. Penggabungan diulang selama hasilnya masih < `min_tokens`. Chunk kecil terakhir di dokumen dibiarkan apa adanya.
  - **Hasil gabungan:**
    - `section_path` diambil dari chunk pertama;
    - teksnya adalah kedua teks yang disambung dengan satu baris kosong, jadi setiap bagian tetap punya baris headingnya;
    - `pages`, `types`, dan `block_ids` digabung tanpa duplikat;
    - `tokens` dihitung ulang dari teks gabungan.
  - **`exclude_references`:** chunk ber-role `references` dibuang setelah penggabungan, lalu `chunk_id` dinomori ulang dari 0. Penggabungan tidak pernah melintasi role, jadi urutan ini tidak mengubah chunk lain. File `.md` tetap dirender dari IR yang lengkap.
  - **Perbaikan langkah 3 (D-019):** paragraf yang terlalu panjang sekarang dipecah per kalimat *sebelum* chunk berjalan ditutup. Akibatnya, kalimat-kalimat pertamanya mengisi sisa ruang chunk tersebut. Sebelumnya, chunk ditutup lebih dulu, sehingga tersisa chunk kecil. Dengan perbaikan ini, dua chunk dari bagian yang sama tidak pernah memenuhi syarat untuk digabung.
- Temuan pada 10 PDF sintetis (opsi bawaan 800/64):
  - Langkah 5 hanya menggabungkan satu pasang chunk (syn-001).
  - Masih ada **11 chunk berisi baris heading saja**, mis. `## 2. METODE PENELITIAN` (syn-002), `## II. METODOLOGI` (syn-004), dan `## LAMPIRAN` (syn-009). Penyebabnya, heading induk dan sub-bagian pertamanya tidak pernah punya `section_path[:-1]` yang sama.
- Perubahan SPEC (disetujui pemilik, dikerjakan): chunk kecil juga boleh menyerap chunk berikutnya bila chunk berikutnya adalah sub-bagiannya (`section_path` chunk berikutnya diawali `section_path` chunk kecil). Hasil gabungannya memakai `section_path` sub-bagian itu, karena jalur itu sudah memuat heading induk. Gabungan bagian sejajar tetap memakai `section_path` chunk pertama. SPEC §8.1 (`min_tokens`) dan §8.2 langkah 5 diperbarui.
  - Hasil pada 10 PDF sintetis: chunk berisi baris heading saja turun dari 11 menjadi 0, dan jumlah chunk turun di 5 PDF (mis. syn-008: 20 → 17).
- Disetujui: pemilik (2026-12-21)

## D-021 — Folder skill agent dikecualikan dari ruff (2026-12-21)
- Konteks: folder `.claude/` dan `.agents/` (paket skill agent dari `caecilia-engineering`) dipasang di root repo. Skrip Python di dalamnya membuat `uv run ruff check .` (AGENTS.md §4, §6) gagal dengan 39 error, dan `ruff format .` ikut memformat ulang skrip tersebut.
- Keputusan: `extend-exclude = [".claude", ".agents"]` ditambahkan ke `[tool.ruff]` di `pyproject.toml`. Kode di folder itu bukan kode proyek. Perintah lint dan format di AGENTS.md tetap sama.
- Catatan: atas keputusan pemilik, kedua folder dimasukkan ke `.gitignore` dan tidak di-commit.
- Disetujui: pemilik (2026-12-21)

## D-022 — Chunker di `convert()` (2026-12-21)
- Konteks: tugas 6.9–6.10. SPEC §8.2a dan §9.1 tidak menjawab hal-hal berikut.
- Keputusan:
  - **`meta.role` hanya bila `chunks=True`:** role dihitung dan ditulis ke blok IR saat chunk dibuat. Tanpa `chunks=True`, IR tidak berubah, sehingga `convert()` dengan semua aturan dimatikan tetap mengembalikan IR backend apa adanya. MCP server (Fase 10) dapat memanggil `assign_roles()` sendiri bila membutuhkannya.
  - **Peringatan fallback token:** bila tiktoken gagal memuat encoding, `convert(chunks=True)` menambah peringatan berbahasa Indonesia ke `document.warnings` dan `result.warnings`. Contoh: "Encoding tiktoken 'cl100k_base' tidak bisa dimuat; jumlah token chunk hanya perkiraan (panjang teks / 4)." Tanpa `chunks=True` tidak ada peringatan, karena token tidak dihitung.
  - **`to_chunks_json()`** sudah ada sejak Fase 1. Test kini memastikan urutan kunci, isi, dan indentasinya sesuai SPEC §8.3, serta hasilnya lolos validasi `ChunksFile`.
  - **Metadata (6.9)** tidak butuh perubahan kode. Test baru memastikan:
    - `chunk_id` berurutan dari 0, juga setelah `exclude_references`;
    - `pages` unik, terurut, dan mencakup `page_end`;
    - `types` dan `block_ids` unik dan mengikuti urutan baca;
    - setiap blok IR muncul di salah satu chunk.
- Hasil: kesepuluh PDF sintetis dikonversi dengan `chunks=True`. JSON-nya lolos validasi `ChunksFile`, dan konversi kedua menghasilkan byte yang identik.
- Disetujui: pemilik (2026-12-21)

## D-023 — Perilaku perintah `convert` di CLI (2026-12-21)
- Konteks: tugas 7.2–7.4. SPEC §9.2 tidak menjawab hal-hal berikut.
- Keputusan:
  - **Folder output di mode folder:** dengan `--out`, struktur subfolder input dipertahankan (`masuk/x/dok.pdf` → `keluar/x/dok.md`). Dengan begitu, dua PDF bernama sama di subfolder berbeda tidak saling timpa. Tanpa `--out`, output ditulis di samping setiap PDF. Folder output dibuat bila belum ada.
  - **"Lewati":** tanpa `--overwrite`, file yang sudah ada tidak pernah ditimpa.
    - PDF dilewati (bahkan tidak diparse) bila semua output yang diminta sudah ada.
    - Bila hanya sebagian yang ada (mis. `.md` ada, lalu `--chunks` baru diminta), PDF tetap dikonversi, tetapi hanya output yang belum ada yang ditulis.
  - **Pencarian PDF:** ekstensi `.pdf` tidak peka huruf besar/kecil. File diproses dalam urutan path relatif, supaya urutannya sama di setiap OS.
  - **`--strict`:** PDF yang menghasilkan peringatan dihitung gagal, dan tidak ada output yang ditulis untuknya.
  - **Opsi diperiksa sebelum PDF mana pun diparse:** nilai `--max-tokens`/`--min-tokens`/`--max-pages` dan ID `--disable-rule`. Pesan kesalahannya berbahasa Indonesia (mis. "--min-tokens harus lebih kecil dari --max-tokens.").
  - **Exit code** (dikerjakan sekarang karena dibutuhkan mode folder; test lengkapnya di tugas 7.5/7.8):
    - `0`: semua berhasil atau dilewati.
    - `1`: minimal satu PDF gagal di mode folder, atau satu PDF ditolak `--strict`.
    - `2`: input atau opsi tidak valid, folder tanpa PDF, atau satu PDF yang tidak bisa dibaca (`ScribeError`: rusak, terenkripsi, terlalu panjang).
    - `3`: kesalahan internal pada satu PDF. Di mode folder, kesalahan internal dihitung sebagai "gagal" dan file lain tetap diproses.
  - **Pesan:** peringatan dan kegagalan ditulis ke stderr dengan awalan `Peringatan:` / `Gagal:`. Traceback kesalahan internal hanya ditampilkan dengan `--verbose`. `--verbose` juga menampilkan path lengkap output.
  - **JSON chunk** ditulis dengan satu newline di akhir. Markdown dan JSON byte-identik dengan `ConvertResult.markdown` dan `to_chunks_json()`.
- Temuan untuk tugas 7.6: progress bar Docling (`Loading weights …`) masih tampil di konsol tanpa `--verbose`.
- Disetujui: pemilik (2026-12-21)

## D-024 — Keluaran CLI dan perintah `info` (2026-12-21)
- Konteks: tugas 7.5–7.7. SPEC §9.2 meminta pesan pengguna berbahasa Indonesia dan detail teknis hanya dengan `--verbose`. Uji 7.2–7.4 menemukan progress bar `Loading weights …` dari `transformers` yang tetap tampil.
- Keputusan:
  - **Mode senyap (bawaan):** selama perintah `convert` berjalan, CLI:
    - mematikan log pustaka (`logging.disable`);
    - mengabaikan Python `warnings`;
    - mengisi `HF_HUB_DISABLE_PROGRESS_BARS=1`, kecuali pengguna sudah mengisinya sendiri;
    - mematikan progress bar `transformers` bila pustaka itu sudah ter-import.

    Env var cukup karena Docling (beserta `huggingface_hub` dan `transformers`) baru di-import saat konversi pertama. Semua pengaturan dikembalikan setelah perintah selesai, supaya program yang memanggil CLI dan test lain tidak terpengaruh. Hasilnya, tanpa `-v` satu PDF hanya menghasilkan satu baris: `Berhasil: syn-003.pdf -> syn-003.md`.
  - **`--verbose`:** log pustaka (format `nama.logger: pesan`), `warnings`, progress bar, traceback kesalahan internal, path output lengkap, dan durasi per PDF (`(22,4 dtk)`, dengan koma desimal).
  - **Batasan:** pesan bawaan Click/Typer tetap berbahasa Inggris. Ini mencakup kesalahan pemakaian seperti `Invalid value for '--max-tokens': 'abc' is not a valid int.` dan teks bantuan bawaan seperti `Show this message and exit.`. Exit code-nya tetap 2 sesuai SPEC. Semua pesan buatan Scribe berbahasa Indonesia, termasuk teks bantuan setiap opsi.
  - **Exit code (7.5):** sesuai D-023. Test kini mencakup:
    - satu PDF: berhasil, terenkripsi, melebihi `--max-pages`, rusak, peringatan dengan dan tanpa `--strict`, opsi tak dikenal;
    - folder: tidak ada, semua file gagal, hanya berisi file yang dilewati;
    - kesalahan internal (3).
  - **`info` (7.7):** menampilkan versi Scribe, backend, versi Docling, dan lokasi model Docling:
    - lokasi model adalah `DOCLING_ARTIFACTS_PATH` bila diisi (pengaturan `artifacts_path` Docling), selain itu cache hub Hugging Face tempat Docling mengunduh modelnya;
    - `(belum ada)` ditambahkan bila folder itu belum ada.

    Pengetahuan soal Docling ini ada di `parsers/docling_info.py`, yang tidak meng-import Docling. Dengan begitu `info` tetap cepat, dan aturan "hanya `parsers/` yang mengenal Docling" tetap terjaga. Sebuah test di proses terpisah memastikan `info` tidak meng-import Docling.
- Disetujui: pemilik (2026-12-21)

## D-025 — Output CLI di konsol Windows dengan encoding lama (2026-12-21)
- Konteks: uji manual 7.9 di Windows 11 menemukan crash. Tanpa mode UTF-8, Python menulis output yang dialihkan atau di-pipe (`> log.txt`, skrip batch, CI) dengan code page ANSI (cp1252). Nama PDF berisi karakter di luar cp1252 (mis. `Jurnal Ilmiah – Edisi 2 (Ğüç 日本).pdf`) membuat `convert` gagal dengan `UnicodeEncodeError`: exit 3 di mode folder, atau traceback dari Typer, sebelum konversi dimulai. Uji sebelumnya lolos hanya karena shell agent mengisi `PYTHONIOENCODING=utf-8`.
- Keputusan:
  - Callback utama CLI memanggil `reconfigure(errors="replace")` pada stdout dan stderr. Karakter yang tidak bisa ditulis encoding konsol dicetak sebagai `?`.
  - Encoding stream **tidak** diubah ke UTF-8. PowerShell 5.1 membaca output program dengan code page konsol, jadi output UTF-8 justru merusak karakter umum seperti `–`.
  - Di konsol atau terminal yang mendukung Unicode (dan di macOS/Linux), tidak ada yang berubah. Nama file output di disk selalu benar, karena `pathlib` memakai API Unicode Windows.
- Hasil uji manual (Windows 11, PowerShell, Docling sungguhan; folder dan file dengan spasi, `–`, `Ä`, `ç`, `Ğ`, `日本`):
  - file tunggal dan mode folder `--recursive` berhasil (exit 0), baik dengan output ke layar maupun dialihkan ke file;
  - `.md` dan `.chunks.json` tertulis dengan nama yang benar;
  - di log yang dialihkan, `Ğ` dan `日本` menjadi `?`.

  Test otomatis menjalankan CLI di proses terpisah dengan `PYTHONIOENCODING=cp1252`, sehingga skenario ini juga teruji di macOS/Linux.
- Disetujui: pemilik (2026-12-21)

## D-026 — Detail metrik benchmark (2026-12-21)
- Konteks: SPEC §10.5 menyebut lima metrik dan cara singkatnya, tetapi belum menjawab cara membaca Markdown dari berbagai sistem, cara memasangkan tabel, sumber header/footer GT untuk `noise_rate`, dan nilai saat metrik tidak berlaku. GT sintetis memakai Markdown ala Pandoc (front matter YAML, grid table dengan sel gabungan, caption `: Tabel …`, `$$…$$`, `[^1]`).
- Keputusan:
  - **Pembaca Markdown sendiri** (`bench/mdparse.py`), tanpa dependency baru. Dibaca per baris: front matter YAML, heading ATX, tabel pipe dan grid table Pandoc, blok kode berpagar, paragraf. Isi sel gabungan diulang di setiap posisi yang ditutupinya, sama seperti renderer Scribe. Markdown inline dibuang: tebal/miring, tautan, gambar (alt teks dipertahankan), penanda catatan kaki, HTML/komentar, backtick, tanda `$`. Penanda daftar, kutipan, caption `: ` dan definisi `[^n]: ` di awal baris juga dibuang. Teks dinormalisasi NFC dan spasinya dirapatkan. Soft hyphen dan karakter aneh lain **tidak** dibersihkan, supaya kesalahan sistem tetap terhitung.
  - **`text_sim`**: `rapidfuzz` `Levenshtein.normalized_similarity` (dibagi panjang teks terpanjang) atas teks polos seluruh dokumen. `rapidfuzz` (MIT) dan `pyyaml` (MIT) sudah tercantum di extra `bench` sejak Fase 0.
  - **`heading_f1`**: multiset pasangan (level, teks tanpa Markdown inline, huruf kecil). Dua dokumen tanpa heading = 1,0.
  - **`table_cell_acc`**: tabel GT dipasangkan satu-satu dengan tabel output secara greedy berdasarkan `fuzz.ratio` teks tabel yang diratakan, minimal 50. Sel dibandingkan per kolom setelah baris-baris kedua tabel disejajarkan berurutan (seperti penyejajaran urutan: tiap baris dipakai sekali, tidak bersilang, celah tanpa biaya) supaya sel yang cocok paling banyak. Dengan begitu satu baris yang hilang atau header dua baris yang diratakan (D-013) hanya mengurangi sel di baris itu, tidak menggeser seluruh tabel. Pada syn-006, perbandingan per posisi murni memberi 0,636 dan penyejajaran memberi 0,836. Hasilnya rata-rata proporsi per tabel yang berpasangan. `None` bila GT tidak punya tabel; 0,0 bila GT punya tabel tetapi tidak ada yang berpasangan. Hanya tabel pipe dan grid yang dikenali; tabel HTML dianggap tidak ada.
  - **`noise_rate`**: header/footer dibaca dari front matter GT. Header: `journal` dan `header` (teks atau daftar teks). Footer: `footer` (regex atau daftar regex) ditambah footer bawaan template sintetis (`single-column` → nomor halaman, `two-column-journal` → `Halaman N`, `long-table` → `- N -`). Baris dihitung noise bila sama dengan, diawali, diakhiri, atau mirip ≥ 90 (`fuzz.ratio`, tanpa beda huruf besar/kecil) dengan header; atau bila seluruh barisnya cocok dengan regex footer. Baris di dalam tabel dan blok kode tidak dihitung. `None` bila front matter GT tidak menyebut header maupun footer. Untuk GT nyata (8.8), pemilik cukup menambahkan `header:` dan `footer:` di front matter.
  - **`order_score`**: paragraf GT, berurutan, dipasangkan dengan paragraf output yang belum terpakai dengan `fuzz.ratio` tertinggi (≥ 80; seri → yang lebih awal). Nilainya Kendall tau-a urutan pasangan itu. `None` bila pasangan kurang dari dua.
  - Nilai `None` ditampilkan "—" di laporan dan tidak ikut dirata-rata.
  - Modul benchmark saling meng-import sebagai modul sejajar (`import metrics`), karena skrip dijalankan dengan `uv run python bench/<skrip>.py`. Untuk test, folder `bench` ditambahkan ke `pythonpath` pytest.
- Disetujui: pemilik (2026-12-21)

## D-027 — Runner benchmark dan sistem eksternal (2026-12-21)
- Konteks: SPEC §10.6 hanya menyebut `bench/run.py --systems scribe,docling_raw` dan bahwa sistem eksternal "cukup dibaca dari `results/`". Lokasi PDF per `kind`, perilaku saat PDF tidak ada, dan format file AI belum diatur.
- Keputusan:
  - Bagian bersama ada di `bench/benchlib.py`: pemuat dan pemeriksa `manifest.yaml` (id unik, `kind` = `synthetic`/`real`, `features` berupa daftar), lokasi file, dan daftar sistem. PDF sintetis dibaca dari `datasets/synthetic/pdf/<id>.pdf`, PDF nyata dari `datasets/real/<id>.pdf`.
  - `run.py` punya opsi `--systems` (bawaan `scribe,docling_raw`), `--ids`, dan `--root` (folder benchmark lain, untuk test). `scribe` = `convert()` dengan opsi bawaan, jadi hasilnya sama byte-per-byte dengan CLI. `docling_raw` = `export_raw_markdown()` yang sudah ada sejak Fase 3. Hasil selalu ditimpa dan ditulis UTF-8 dengan akhir baris `\n`.
  - Dokumen yang PDF-nya tidak ada (PDF nyata tidak ada di git) dilewati dengan pesan `LEWATI`, bukan dianggap gagal. Kegagalan satu dokumen dicatat `GAGAL` dan dokumen lain tetap dikerjakan. Kode keluar: 0 berhasil, 1 ada yang gagal, 2 argumen atau manifest salah.
  - Sistem eksternal (`gemini`, `chatgpt`, `claude`) tidak pernah dijalankan. `run.py --systems gemini,…` hanya menghitung dokumen yang sudah punya hasil dan menyebut yang belum.
  - File hasil dibaca dengan toleran (`read_markdown`): BOM UTF-8 dan akhir baris Windows diterima. Bila seluruh file hanya satu blok berpagar berlabel `markdown`/`md` atau tanpa label (kebiasaan asisten AI), pagarnya dibuang. Blok berlabel bahasa lain tidak disentuh.
  - `bench/results/` tetap di `.gitignore`, jadi hasil runner tidak ikut ter-commit.
- Disetujui: pemilik (2026-12-21)

## D-028 — Isi dan bentuk `bench/REPORT.md` (2026-12-21)
- Konteks: SPEC §10.6 meminta tabel skor sistem × metrik, rata-rata per `features`, dan 5 dokumen terburuk. Dasar pengurutan "terburuk", sistem yang dilaporkan, dan perlakuan dokumen tanpa GT atau tanpa hasil belum diatur.
- Keputusan:
  - `report.py` tidak menjalankan apa pun. Ia hanya membaca `results/<sistem>/<id>.md` dan `gt/<id>.md`. Sistem bawaan adalah semua sistem yang dikenal dan punya folder hasil, dengan urutan tetap `scribe, docling_raw, gemini, chatgpt, claude`. Opsi: `--systems`, `--root`, `--out`.
  - Isi laporan:
    1. ringkasan (jumlah dokumen sintetis dan nyata, dokumen tanpa GT yang dilewati, sistem);
    2. tabel sistem × metrik berisi rata-rata dan jumlah dokumen per sistem, ditambah daftar dokumen yang belum punya hasil per sistem;
    3. rata-rata per fitur, satu tabel per metrik (baris = jenis *sintetis*/*nyata* lalu fitur menurut abjad, kolom = sistem);
    4. 5 dokumen terburuk per sistem, diurutkan dari `text_sim` terendah karena metrik ini mencakup seluruh isi dokumen (seri → id);
    5. lampiran berisi semua skor per dokumen.
  - Angka ditulis 3 desimal. Nilai `None` ditulis "—" dan tidak ikut dirata-rata. Panah ↑/↓ menunjukkan arah yang lebih baik.
  - Laporan tidak memuat tanggal atau waktu, jadi input yang sama menghasilkan byte yang sama.
  - Bila tidak ada satu pun skor, laporan tidak ditulis dan skrip keluar dengan kode 2.
  - `REPORT.md` pertama dibuat dan di-commit di tugas 8.9. Pada 8.4 laporan hanya diuji di luar repo. Hasil uji pada 10 dokumen sintetis:

    | Sistem | text_sim | heading_f1 | table_cell_acc | noise_rate | order_score |
    |---|---|---|---|---|---|
    | scribe | 0,987 | 0,992 | 0,969 | 0,000 | 1,000 |
    | docling_raw | 0,870 | 0,610 | 0,916 | 0,000 | 0,961 |

    `noise_rate` keduanya 0, karena ekspor bawaan Docling juga membuang header dan footer halaman.
- Disetujui: pemilik (2026-12-21)

## D-029 — `diff_helper.py` dan draf prompt AI (2026-12-21)
- Konteks: tugas 8.7 meminta alat yang menampilkan bagian yang berbeda di antara ketiga output AI. Tugas 8.6 meminta prompt yang sama untuk ketiga AI, ditulis di `bench/PROMPT.md`. Pemilik meminta drafnya sekarang.
- Keputusan:
  - **Satuan perbandingan:**
    - setiap output dipotong menjadi heading (dengan tanda `#`, jadi beda level ikut terlihat), paragraf, blok kode, dan **baris** tabel;
    - pemotongan memakai pembaca Markdown benchmark (`mdparse`), jadi teksnya sudah dinormalisasi sama seperti di metrik.
  - **Penyejajaran:**
    - sistem pertama yang punya file menjadi acuan;
    - satuan sistem lain disejajarkan berurutan ke satuan acuan dengan pemrograman dinamis yang memaksimalkan total `fuzz.ratio` pasangan;
    - dua satuan hanya dipasangkan bila skornya ≥ 60. Batas ini sengaja lebih longgar dari batas 80 pada metrik, supaya versi yang sedikit berbeda tetap tampil berdampingan.
  - **Isi laporan (hanya yang perlu dicek):**
    - bagian acuan yang ditulis berbeda atau tidak ada di sistem lain: versi acuan ditampilkan utuh, versi sistem lain ditampilkan sebagai diff kata (`[-…-]` dan `{+…+}`);
    - bagian yang hanya ada di sistem lain, beserta letaknya;
    - setiap bagian diberi nomor dan heading terdekat di atasnya, supaya mudah dicari di PDF;
    - bagian yang ditulis sama oleh semua sistem tidak ditampilkan.
  - **Perintah:** `uv run python bench/diff_helper.py [id …] [--systems …] [--out-dir …]`.
    - Bawaannya semua dokumen `real` dan sistem `gemini,chatgpt,claude`.
    - Dokumen dengan hasil kurang dari dua sistem dilewati.
    - Hasil ditulis ke `results/_diff/<id>.md`, yang ikut di-`.gitignore` karena berisi teks jurnal.
    - Alat ini tidak pernah menulis ke `gt/`.
  - **Uji coba:** dijalankan pada output `scribe` dan `docling_raw` untuk syn-002 dan syn-005. Selesai dalam < 1 detik, dan perbedaannya (soft hyphen, level heading) terbaca jelas.
  - **Draf `bench/PROMPT.md`:**
    - prompt berbahasa Indonesia, dengan satu percakapan baru per dokumen;
    - aturan prompt disamakan dengan cara metrik membaca Markdown: `#` untuk judul, `##`/`###`/`####` untuk heading, tabel pipe dengan isi sel gabungan diulang, caption sebagai paragraf, gambar hanya caption, rumus LaTeX `$$`, catatan kaki `[^n]`;
    - header, footer, dan nomor halaman dibuang, dan kata yang dipenggal disambung;
    - ada tabel "Catatan run" untuk mencatat model dan tanggal;
    - ada contoh front matter `header:`/`footer:` untuk GT nyata.
- Disetujui: pemilik (2026-12-21)

## D-030 — Kriteria `noise_rate` di "Selesai bila" Fase 8 (2026-12-21)
- Konteks: kriteria selesai Fase 8 meminta rata-rata `noise_rate` Scribe **lebih baik** dari `docling_raw`. Pada 10 dokumen sintetis keduanya 0,000, karena ekspor bawaan Docling juga membuang header dan footer halaman. Bila hasil di data nyata juga seri, kriteria "lebih baik" tidak bisa dipenuhi walaupun Scribe tidak lebih buruk.
- Keputusan: untuk `noise_rate`, kriteria dianggap terpenuhi bila Scribe **tidak lebih buruk** dari `docling_raw` (≤). `text_sim` dan `heading_f1` tetap harus lebih baik.
- Disetujui: pemilik (2026-12-21)

## D-031 — Data nyata awal dan perbaikan pembaca tabel (2026-12-21)
- Konteks: pemilik memasukkan 4 PDF nyata, beserta hasil Gemini dan ChatGPT untuk 3 di antaranya. Nama filenya belum sesuai id manifest. Pemeriksaan juga menemukan bug di `mdparse`.
- Keputusan (disetujui pemilik saat pemeriksaan):
  - **Id dokumen.** PDF dan hasil AI diganti namanya menjadi id tetap. Keempatnya dicatat di `manifest.yaml`:

    | Id | Dokumen |
    |---|---|
    | `real-001` | Karimah Tauhid 3(2) 2024 |
    | `real-002` | Jar's 1(2) 2023, C4.5 |
    | `real-003` | Makalah IF2120 ITB, Minesweeper |
    | `real-004` | *Attention Is All You Need*, arXiv v7 |
  - **Lisensi.** Tidak satu pun PDF mencantumkan lisensi CC. `real-004` hanya mengizinkan reproduksi tabel dan gambarnya. Karena itu keempatnya dicatat `license: "private"`, dan PDF serta GT-nya tidak boleh di-commit. `source_url` artikel yang belum diketahui ditulis `null` dengan TODO untuk pemilik.
  - **Fitur.** Fitur diisi dari pemeriksaan halaman PDF. Ditambahkan tiga tag baru ke daftar di `manifest.yaml`:
    - `running_footer`: footer berulang yang bukan nomor halaman;
    - `watermark`: misalnya cap arXiv di tepi halaman;
    - `english`: dokumen berbahasa Inggris. Dokumen berbahasa Indonesia tidak diberi tag bahasa.
  - **Perbaikan `mdparse`.** Baris yang diawali `|` baru dibaca sebagai tabel pipe bila baris kedua adalah pemisah `|---|`, sesuai GFM.
    - Sebelumnya, keterangan rumus `|S| : Jumlah kasus dalam S` di hasil Gemini `real-001` terbaca sebagai tabel.
    - Grid table Pandoc tidak terpengaruh.
    - Ini melengkapi aturan pembacaan Markdown di D-026.
  - **Catatan untuk pemilik.** Hasil ChatGPT tidak mengikuti format `PROMPT.md`: baris dipotong-potong, tabel ditulis dalam format "simple table" Pandoc, dan rumus memakai `\(…\)`.
    - Pembaca benchmark sengaja tidak ditambah dukungan untuk format itu, karena prompt meminta tabel pipe. Akibatnya, tabel ChatGPT tidak terbaca sebagai tabel.
    - Pemilik akan memutuskan apakah ChatGPT dijalankan ulang.
- Disetujui: pemilik (2026-12-21)

## D-032 — Tabel berbentuk gambar tetap masuk GT (2026-12-22)
- Konteks: run sementara pada 4 PDF nyata menunjukkan tabel di `real-002` (Tabel 1) dan `real-003` (tabel Minesweeper) hanya ada sebagai gambar, tanpa lapisan teks. Karena OCR mati di MVP (AGENTS §3.3), Scribe dan `docling_raw` tidak bisa membacanya. Gemini bisa, karena membaca gambar halaman. Akibatnya `table_cell_acc` kedua sistem lokal 0 pada dokumen itu.
- Keputusan:
  - GT nyata **setia pada PDF**. Tabel yang di PDF berupa gambar tetap ditulis di GT sebagai tabel pipe, sama seperti tabel biasa.
  - Skor rendah Scribe pada tabel semacam itu diterima sebagai batasan MVP (tanpa OCR). Ini bukan bug yang dikerjakan di 8.10.
  - `REPORT.md` cukup menyebut batasan ini saat membahas `table_cell_acc` dokumen nyata.
- Disetujui: pemilik (2026-12-22)

## D-033 — Aturan ke-8 `caption_merge` (2026-12-22)
- Konteks: run sementara pada data nyata menunjukkan Docling kadang memecah caption dua baris. Baris pertama (label, mis. `Tabel 1.`) menjadi `caption`, baris kedua (keterangan) menjadi `section_header`. Scribe lalu menulisnya sebagai `*Tabel 1.*` diikuti heading `## Hasil perhitungan …`, sehingga outline dokumen rusak dan `heading_f1` turun. Di `real-002` ini terjadi dua kali (Gambar 3 dan Tabel 1). Pemilik meminta bug ini diperbaiki.
- Keputusan:
  - **Aturan pascaproses baru `caption_merge`.** Aturan ini berjalan setelah `headers_footers` dan sebelum `table_merge`, dan bisa dimatikan lewat `disabled_rules`. Ini menambah SPEC §6, yang menyebut lima aturan.
  - Heading B disatukan ke caption A bila semua syarat ini terpenuhi:
    - seluruh teks A hanya label: `Tabel`/`Table`/`Gambar`/`Figure`/`Fig.`/`Grafik`, lalu nomor Arab (boleh bertingkat, mis. `3.1`) atau Romawi, boleh diakhiri `.` atau `:`, tanpa membedakan huruf besar/kecil;
    - B tepat setelah A dan ada di halaman yang sama;
    - keduanya punya bbox, B dimulai paling jauh 0,02 tinggi halaman di bawah tepi bawah A, dan keduanya bertumpang-tindih secara horizontal.
  - **Hasil.** A tetap memakai id dan tipenya. Teksnya menjadi `"<A> <B>"`, bbox-nya menjadi gabungan bbox A dan B, dan `meta.merged_from` mencatat kedua id. B dibuang.
  - **Sengaja tidak dikerjakan.** Caption yang sudah berisi keterangan dibiarkan. Label yang diikuti paragraf (bukan heading) juga dibiarkan. Caption yang tidak terhubung ke tabel/gambar tetap tidak dihubungkan.
  - **Hasil uji.**
    - Semua dokumen sintetis dan `real-001`, `real-003`, `real-004` menghasilkan byte yang sama seperti sebelumnya. Hanya `real-002` yang berubah, tepat di dua caption itu.
    - Perkiraan `heading_f1` `real-002` terhadap hasil Gemini yang belum dikoreksi naik dari 0,595 ke 0,629.
    - Test lengkap: 607 lulus.
- Disetujui: pemilik (2026-12-22)

## D-034 — Fase 8 ditutup dengan data nyata terbatas (2026-12-22)
- Konteks: kriteria selesai Fase 8 meminta ≥ 10 dokumen nyata dengan GT yang sudah dikoreksi. Baru ada 4 PDF nyata dan belum ada GT-nya, karena 8.5, 8.6, dan 8.8 adalah tugas pemilik dan ChatGPT sedang terganggu. Pemilik meminta Fase 8 diselesaikan dengan keterbatasan ini dan memilih dua hal: draf GT disusun oleh agent, dan sisa tugas pemilik menjadi pekerjaan susulan bebas yang tidak menghalangi rilis v0.1.
- Keputusan (disetujui pemilik saat ditanya):
  - **Draf GT oleh agent.** Untuk `real-001`–`real-004`, `bench/gt/real-<id>.md` disusun dengan cara berikut:
    - titik awalnya hasil Gemini, karena hanya Gemini yang punya hasil untuk keempat dokumen dan mengikuti format `PROMPT.md`;
    - setiap paragraf dicocokkan otomatis ke lapisan teks PDF, dan baris PDF yang tidak ada di draf dicari;
    - bagian yang tidak punya lapisan teks (tabel dan rumus berbentuk gambar, caption di dalam gambar) dicocokkan ke gambar halaman yang dirender;
    - semua penggantian dicatat per dokumen di `bench/gt/real-<id>.notes.md`, ikut di-gitignore lewat `bench/gt/real-*`. Jumlah koreksinya: `real-001` 1, `real-002` 22, `real-003` 11, `real-004` 5.
  - **Prinsip koreksi.** GT setia pada tampilan PDF (D-032):
    - kesalahan asli PDF dibiarkan, misalnya referensi [1] yang rusak di `real-003` dan rumus Gain dengan salah ketik di `real-001`;
    - label run-in seperti `ABSTRACT -` di `real-002` ditulis sebagai paragraf, bukan heading;
    - teks yang tidak tercetak, seperti lapisan teks tersembunyi di halaman 8 `real-002`, tidak dimasukkan;
    - header, footer, dan masthead dicatat di front matter untuk `noise_rate`.
  - **Penanda draf.** Draf diberi `status: draft` di front matter. `report.py` tetap menilainya dan mencantumkan daftar dokumen draf di bagian atas `REPORT.md`. Pemilik menghapus baris itu setelah memeriksa.
  - **Bias yang diketahui.** Karena berangkat dari hasil Gemini, skor Gemini terhadap draf ini terlalu tinggi (`text_sim` 0,996). Perbandingan Scribe dengan `docling_raw` tidak terpengaruh, karena keduanya tidak dipakai menyusun GT.
  - **Kriteria selesai disesuaikan.** "≥ 10 dokumen sintetis + ≥ 10 dokumen nyata yang sudah dikoreksi" menjadi "≥ 10 dokumen sintetis + semua dokumen nyata yang tersedia (4), dengan GT draf". Tugas 🧑 8.5 (10–20 jurnal), 8.6 (hasil ChatGPT/Claude), dan 8.8 (pemeriksaan GT oleh pemilik) menjadi pekerjaan susulan bebas: bisa dilengkapi kapan saja dan tidak menghalangi Fase 9.
  - **Hasil `REPORT.md` pertama (8.9), 14 dokumen:**

    | Sistem | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
    |---|---|---|---|---|---|
    | scribe | 0,961 | 0,919 | 0,782 | 0,002 | 0,992 |
    | docling_raw | 0,873 | 0,535 | 0,741 | 0,002 | 0,960 |

    Kriteria D-030 terpenuhi: `text_sim` dan `heading_f1` Scribe lebih baik, dan `noise_rate` tidak lebih buruk (data nyata: 0,008 berbanding 0,009).
  - **8.10.** Rata-rata Scribe tidak kalah dari `docling_raw` pada metrik mana pun, jadi tidak ada perbaikan yang dikerjakan. Temuan untuk pemilik, belum dikerjakan:
    - `real-002`: masthead jurnal (`Jurnal Advance Research Informatika`) dipilih sebagai judul dokumen oleh aturan judul D-012, dan judul artikel menjadi heading. Masthead juga masih keluar sebagai teks (noise 0,032; `docling_raw` 0,035). Usulan: aturan `headers_footers` mengenali masthead halaman 1. Perlu keputusan terpisah.
    - `real-003`: `text_sim` Scribe 0,960, sedikit di bawah `docling_raw` 0,963. Selisihnya 0,003 dan belum dianalisis.
    - `table_cell_acc` dokumen nyata rendah (0,282) karena tabel di `real-002` dan `real-003` berbentuk gambar. Ini batasan tanpa OCR (D-032).
- Disetujui: pemilik (2026-12-22). Usulan perbaikan masthead dikerjakan atas permintaan pemilik sebagai D-035.

## D-035 — Masthead jurnal di halaman 1 dibuang oleh `headers_footers` (2026-12-22)
- Konteks: temuan 8.10 di D-034. Di `real-002`, nama jurnal di masthead halaman 1 (`Jurnal Advance Research Informatika`) diberi label heading oleh Docling. Akibatnya aturan judul D-012 memilihnya sebagai judul dokumen, dan judul artikel turun menjadi heading level 2. Subjudul jurnal, URL, baris `Jar's 1(2) …`, dan dua logo juga ikut keluar sebagai isi. Pemilik meminta perbaikan ini dikerjakan sekarang.
- Keputusan: aturan `headers_footers` mendapat langkah tambahan. Ini menambah SPEC §6.2, seperti tambahan D-011 dan D-012.
  - **Logo:** `figure` di halaman 1 dengan tepi bawah di 30% teratas halaman, lebar ≤ 0,25, dan tinggi ≤ 0,15.
  - **Masthead:** setiap blok halaman 1 yang seluruhnya berada di pita vertikal logo, dilebarkan 0,02 ke atas dan ke bawah. Blok ini dibuang bersama logonya.
  - **Pengaman:** langkah ini tidak berjalan bila tidak ada `heading` atau `title` yang dimulai di bawah pita. Dengan begitu, judul yang berada di samping logo tidak ikut terbuang.
  - **Peringatan:** blok masthead tidak dihitung dalam peringatan "> 30% blok dibuang".
- Hasil uji:
  - Hanya output `real-002` yang berubah. Semua dokumen sintetis dan `real-001`, `real-003`, `real-004` menghasilkan byte yang sama.
  - Judul `real-002` kini judul artikel, dan masthead serta logo hilang dari output.
  - Skor `real-002` Scribe (GT draf): `heading_f1` 0,667 → 0,750, `noise_rate` 0,032 → 0,000, `text_sim` 0,709 → 0,717.
  - Rata-rata 14 dokumen: `heading_f1` 0,919 → 0,925, dan `noise_rate` 0,002 → 0,000, kini lebih baik dari `docling_raw` (0,002).
  - Test lengkap: 612 lulus.
- Disetujui: pemilik (2026-12-22)

## D-036 — Dataset nyata menjadi 10 dokumen (2026-12-24)
- Konteks: pemilik kesulitan mengumpulkan jurnal (8.5) dan meminta agent melengkapinya sampai 10 dokumen. Sebelumnya baru ada 4, semuanya `private`.
- Keputusan:
  - **Syarat pemilihan.** Artikel berbahasa Indonesia, punya lapisan teks, lisensi Creative Commons-nya tertulis di halaman artikel, bidang dan tata letaknya beragam. Kandidat dicari lewat OpenAlex dan DOAJ. Situs yang menolak akses otomatis (HTTP 403) dilewati.
  - **Dokumen baru:**

    | Id | Sumber | Lisensi | Yang diuji |
    |---|---|---|---|
    | `real-005` | Lex Renaissance 4(2) 2019 (hukum) | CC BY-SA 4.0 | catatan kaki di hampir setiap halaman, header ganjil/genap |
    | `real-006` | Jurnal Matematika UNAND 8(1) 2019 (statistika) | CC BY-SA 4.0 | banyak rumus, tabel berupa gambar, pemenggalan kata |
    | `real-007` | TEKNIK 45(3) 2024 (teknik sipil) | CC BY-SA 4.0 | dua kolom dengan tabel selebar halaman |
    | `real-008` | Wistara 3(2) 2020 (sastra) | CC BY 4.0 | dua kolom, tanda hubung nyasar di tengah baris |
    | `real-009` | MALCOM 5(2) 2025 (informatika) | CC BY-SA 4.0 | heading tiga tingkat, enam tabel, masthead |
    | `real-010` | ALCHEMY 21(2) 2025 (kimia) | CC BY-NC 4.0 | abstrak dengan kolom samping, sel gabungan |
  - **Lisensi `real-005`.** Halaman jurnalnya menulis "CC BY 4.0", tetapi tautannya ke CC BY-SA 4.0. Yang dicatat adalah yang lebih ketat.
  - **PDF tetap tidak di-commit**, walaupun SPEC §10.4 membolehkannya untuk lisensi CC. Yang di-commit hanya `manifest.yaml`.
  - **`source_url` `real-001`–`real-003`** diisi. Lisensinya tetap `private`, karena halaman lisensinya belum diperiksa.
  - **Test manifest** kini meminta 10 dokumen nyata, dan setiap dokumen nyata wajib punya `source_url`.
  - **Belum ada GT** untuk enam dokumen baru, jadi skor di `REPORT.md` tidak berubah dan kriteria "≥ 10 dokumen nyata yang sudah dikoreksi" di SPEC §13 belum terpenuhi.
- Temuan pada run pertama (header yang lolos diperbaiki di D-038):
  - `real-006`: header halaman genap (`10 Ainun Mardiah Siregar dkk.`) lolos di 4 dari 8 halaman; satu di antaranya menjadi heading, tiga menjadi butir daftar. Identitas jurnal di halaman 1 juga lolos.
  - `real-007`: header `TEKNIK, 45 (3), 2024, 248` lolos satu kali dan menjadi heading.
  - Penyebab: heuristik SPEC §6.2 hanya memeriksa blok `paragraph` yang berada di 8% teratas halaman. Di `real-006`, header berada di 17–18% tinggi halaman (artikelnya dicetak di tengah kertas yang lebih besar), jadi di luar zona. Di `real-007`, header berada di dalam zona (6–7%), tetapi blok yang lolos berlabel heading.
  - Perbaikannya dikerjakan sebagai D-038.
  - `real-005`, `real-008`, `real-009`, `real-010`: tidak ada header atau footer yang lolos pada pola yang dicari.
- Disetujui: menunggu

## D-037 — Tampilan README (2026-12-24)
- Konteks: pemilik meminta README dipercantik sebelum rilis.
- Keputusan:
  - Dua gambar SVG buatan sendiri di `docs/assets/`: `banner.svg` dan `alur.svg`. Tidak ada font atau gambar pihak ketiga. Latarnya solid, jadi terbaca di mode terang dan gelap.
  - Gambar dirujuk dengan URL absolut ke branch `main`, karena README juga tampil di PyPI.
  - Badge hanya berisi fakta tetap (lisensi, versi Python, berjalan lokal). Badge versi PyPI ditambahkan setelah paket terbit.
  - Isi teknis dan angka benchmark tidak diubah.
- Disetujui: menunggu

## D-038 — Header berjalan yang salah label dibuang oleh `headers_footers` (2026-12-24)
- Konteks: temuan di D-036. Header berjalan di `real-006` (halaman genap) dan `real-007` (halaman 4) dilabeli Docling sebagai heading atau butir daftar, sehingga ikut keluar sebagai isi. Pemilik meminta aturannya diperbaiki.
- Keputusan: aturan `headers_footers` mendapat langkah tambahan. Ini menambah SPEC §6.2, seperti D-011, D-012, dan D-035.
  - **Baris furnitur:** ketinggian tempat Docling mengenali `page_header` atau `page_footer` di halaman mana pun. Letaknya bebas, tidak harus di 8% tepi halaman.
  - Sebuah `paragraph`, `heading`, atau `list_item` dibuang bila semua syarat ini terpenuhi:
    - tepi atas dan bawahnya berselisih ≤ 0,01 dari baris furnitur itu;
    - tidak ada isi lain di atasnya (untuk header) atau di bawahnya (untuk footer) pada halaman yang sama;
    - teks ternormalisasinya muncul di baris itu pada ≥ 1/3 halaman dan minimal 3 halaman. Salinan yang sudah berlabel `page_header`/`page_footer` ikut dihitung.
  - **Batas 1/3, bukan 1/2**, karena halaman ganjil dan genap sering memakai header berbeda, sehingga masing-masing muncul di kurang dari separuh halaman.
  - **Usulan awal di D-036 tidak dipakai.** Memperluas zona ke area cetak dan memeriksa semua heading berisiko membuang isi, misalnya modul yang setiap halamannya diawali heading `Latihan n`. Tanpa header berlabel di baris yang sama, tidak ada yang dibuang.
  - **Peringatan:** blok ini ikut dihitung dalam peringatan "> 30% blok dibuang".
- Batasan: identitas jurnal di halaman 1 `real-006` (`Jurnal Matematika UNAND Vol. VIII …`) masih keluar sebagai teks. Bagian itu hanya muncul sekali dan tidak punya logo, jadi tidak terjangkau langkah ini maupun D-035.
- Hasil uji:
  - Hanya output `real-006` dan `real-007` yang berubah. Aturan lama dan baru dibandingkan pada hasil parse yang sama; 18 dokumen lain menghasilkan byte yang sama.
  - `real-006`: keempat header hilang, dan satu paragraf yang terbelah oleh header kini tersambung. `real-007`: heading palsu hilang.
  - Skor `REPORT.md` tidak berubah, karena kedua dokumen itu belum punya GT.
  - Test: 9 kasus baru, termasuk kasus yang tidak boleh terbuang. Test lengkap: 621 lulus.
- Disetujui: pemilik meminta perbaikan ini (2026-12-24); rincian aturannya menunggu persetujuan

## D-039 — GitHub Actions untuk Windows dan Linux (2026-12-25)
- Konteks: SPEC §13 meminta `convert` berjalan di Windows dan Linux, tetapi Linux belum pernah diuji. ROADMAP Fase 9 memuat CI; pemilik meminta bagian uji ini dikerjakan sekarang. Publish otomatis tetap di ROADMAP.
- Keputusan:
  - `.github/workflows/ci.yml` berjalan pada push ke `main` dan `phase-*`, pada pull request, dan secara manual.
  - Job `lint`: `ruff check` dengan versi ruff dari `uv.lock`.
  - Job `test`: Windows dan Linux, masing-masing Python 3.10 (versi terendah yang didukung) dan 3.13. Isinya semua test, termasuk test Docling, lalu CLI pada satu file dan satu folder.
  - Dependency dipasang persis dari `uv.lock`. Model Docling di-cache, sedangkan paket Python tidak, karena torch dan CUDA di Linux terlalu besar untuk cache.
  - Setiap action dikunci ke SHA commit, dan token workflow hanya bisa membaca isi repo.
- Hasil: run pertama lulus di semua kombinasi.
- Disetujui: pemilik (2026-12-25)

## D-040 — Halaman proyek di `site/` (2026-12-25)
- Konteks: pemilik ingin web yang enak dilihat. PRD menaruh web app di ROADMAP, jadi yang dibuat sekarang hanya halaman statis. Tidak ada unggah PDF dan tidak ada server.
- Keputusan:
  - `site/` berisi HTML, CSS, dan sedikit JavaScript tanpa framework dan tanpa dependency baru. Font Plus Jakarta Sans dimuat dari Google Fonts, dengan font sistem sebagai cadangan.
  - Demo memakai `syn-002`, dokumen sintetis milik proyek, supaya tidak ada masalah hak cipta. `site/build_demo.py` mengisi demo dari hasil konversi sungguhan. Jalankan ulang bila aturan atau renderer berubah.
  - Skor benchmark di halaman disalin manual dari `bench/REPORT.md` dan harus ikut diperbarui bila laporan berubah. Halaman hanya membandingkan dengan Docling, karena hasil Gemini dan ChatGPT baru ada untuk 3 sampai 4 dokumen.
  - `.github/workflows/pages.yml` menerbitkan `site/` ke GitHub Pages saat `main` berubah. Pages perlu diaktifkan sekali di pengaturan repo, dengan sumber GitHub Actions.
  - Perintah instal memakai GitHub. Ganti menjadi `pip install caecilia-scribe` setelah terbit di PyPI (9.9).
- Disetujui: pemilik (2026-12-25), termasuk penerbitannya

## D-041 — Syarat benchmark v0.1 di SPEC §13 disesuaikan (2026-12-25)
- Konteks: SPEC §13 meminta ≥ 10 dokumen nyata yang sudah dikoreksi. PDF-nya sudah 10 (D-036), tetapi baru 4 yang punya ground truth dan semuanya masih draf. D-034 sudah melonggarkan kriteria Fase 8, tetapi SPEC belum ikut diubah.
- Keputusan:
  - Untuk v0.1 cukup ≥ 10 dokumen sintetis dan ≥ 4 dokumen nyata. Ground truth dokumen nyata boleh berstatus draf asalkan ditandai di `bench/REPORT.md`.
  - Target 10 dokumen nyata yang sudah dikoreksi tidak dihapus. Pengerjaannya (8.8, termasuk GT `real-005`–`real-010`) dilanjutkan setelah rilis dan tidak menahan v0.1.0.
- Disetujui: pemilik (2026-12-25)
