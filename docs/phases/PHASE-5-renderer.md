# Fase 5 — Renderer Markdown

**Tujuan:** IR bersih → Markdown GFM yang rapi dan deterministik.
**Rujukan:** SPEC §7

## Tugas

- [ ] 5.1 `render/markdown.py`: title, heading, paragraph, list_item (pertahankan penomoran `1.` / `a.`), code.
- [ ] 5.2 Tabel GFM: baris header, sel gabungan diulang + `meta.complex = true`, escape `|`, baris baru di sel → spasi.
- [ ] 5.3 Figure (`![Gambar](figure-<page>-<n>)`) dan caption tabel/gambar (`*caption*` langsung di bawahnya).
- [ ] 5.4 Formula: blok `$$ … $$` + komentar `<!-- formula: raw -->`.
- [ ] 5.5 Footnote dikumpulkan di akhir di bawah `## Catatan Kaki`.
- [ ] 5.6 Opsi `page_markers` (`<!-- page: N -->`) dan `front_matter` YAML (SPEC §7). Nilai string di YAML harus di-escape dengan benar (judul bisa berisi tanda kutip).
- [ ] 5.7 Normalisasi akhir: satu baris kosong antarblok, `\n` sebagai line ending, diakhiri tepat satu newline.
- [ ] 5.8 Snapshot test: fixture IR → bandingkan dengan `tests/fixtures/expected/*.md`.
- [ ] 5.9 Test determinisme: render dua kali → byte identik.
- [ ] 5.10 Sambungkan renderer ke `convert()`. `ConvertResult.markdown` kini terisi.

## Selesai bila

- [ ] Semua snapshot test lulus
- [ ] Markdown hasil PDF sintetis lolos dibaca ulang oleh parser Markdown standar (mis. `markdown-it-py` di test, sebagai dev dependency bila disetujui)
- [ ] Cakupan `render/` ≥ 80%
