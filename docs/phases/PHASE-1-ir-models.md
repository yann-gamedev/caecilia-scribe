# Fase 1 — IR, opsi, error, dan kerangka API

**Tujuan:** semua model data dan interface terdefinisi, supaya fase berikutnya bisa dikerjakan terpisah.
**Rujukan:** SPEC §4, §5.1, §5.3, §8.3, §9.1

## Tugas

- [x] 1.1 `models.py`: `BlockType`, `BBox`, `TableCell`, `TableData`, `Block`, `Document` persis sesuai SPEC §4.
- [x] 1.2 `models.py`: `ConvertOptions` dengan semua field dan default dari SPEC §8.1 dan §9.1 (`chunks`, `max_tokens=800`, `min_tokens=64`, `tokenizer="cl100k_base"`, `exclude_references=False`, `page_markers=False`, `front_matter=True`, `max_pages=300`, `disabled_rules=[]`, `backend="docling"`). Tambahkan validasi, misalnya `min_tokens < max_tokens` dan nilai > 0.
- [x] 1.3 `models.py`: `Chunk` dan `ChunksFile` sesuai skema SPEC §8.3 (termasuk `role`, `oversized`, `block_ids`).
- [x] 1.4 `models.py`: `ConvertResult` (`markdown`, `chunks`, `document`, `warnings`) dengan method `to_chunks_json()` (output `ensure_ascii=False`, indentasi 2).
- [x] 1.5 `errors.py`: `ScribeError` (dasar), `InvalidInputError`, `EncryptedPdfError`, `ParseError`.
- [x] 1.6 `parsers/base.py`: `Protocol ParserBackend` + registry sederhana `get_backend(name)`.
- [x] 1.7 `tests/fakes.py`: `FakeBackend` (khusus test, bukan bagian paket), yaitu backend yang mengembalikan `Document` dari file JSON fixture. Ini memungkinkan test fase 4–6 berjalan tanpa Docling.
- [x] 1.8 `api.py`: `convert(path, options=None) -> ConvertResult` sebagai kerangka. Isinya validasi input (file ada, ekstensi `.pdf`, magic bytes `%PDF`), panggil backend, lalu tahap lain sementara berupa pass-through.
- [x] 1.9 Test: serialisasi bolak-balik IR ↔ JSON identik; validasi opsi; `convert()` menolak file non-PDF dengan `InvalidInputError`.

## Selesai bila

- [x] Semua model bisa diserialisasi ke JSON dan dibaca kembali tanpa kehilangan data
- [x] `convert()` dengan fake backend mengembalikan `ConvertResult`
- [x] Test dan lint bersih
