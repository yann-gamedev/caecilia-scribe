# Fase 10 — MCP server (v0.2)

**Tujuan:** agent AI (Claude Code, Claude Desktop, dll.) bisa membaca PDF lokal lewat Scribe tanpa memenuhi konteks.
**Rujukan:** SPEC §9.3 · PRD F12–F13

## Tugas

- [ ] 10.1 Pelajari SDK MCP Python resmi versi terbaru (FastMCP, transport stdio). Catat versi yang di-pin di `DECISIONS.md`.
- [ ] 10.2 Cache: `~/.cache/caecilia-scribe/<sha256>/` berisi IR JSON + versi Scribe. Cache tidak dipakai bila versi berbeda atau file berubah. Gunakan direktori cache yang benar per OS (mis. `platformdirs`, bila disetujui).
- [ ] 10.3 Tool `get_pdf_outline(path)`: judul, jumlah halaman, daftar heading (level, teks, halaman, role), total token.
- [ ] 10.4 Tool `convert_pdf(path, page_markers?)`: Markdown lengkap; bila > 20.000 token, kembalikan error yang menyarankan `get_pdf_outline` + `read_pdf_section`.
- [ ] 10.5 Tool `read_pdf_section(path, section)`: cocokkan teks atau nomor heading (sebagian, tidak peka huruf besar/kecil), kembalikan bagian itu beserta sub-bagiannya. Bila cocok lebih dari satu, kembalikan daftar kandidat.
- [ ] 10.6 Keamanan: hanya file `.pdf` lokal yang ada; tidak pernah menulis file di luar cache; pesan error yang jelas untuk agent.
- [ ] 10.7 Perintah `caecilia-scribe mcp` menjalankan server.
- [ ] 10.8 Test: setiap tool dengan fake backend; perilaku cache (hit, miss, invalidasi).
- [ ] 🧑 10.9 Uji nyata di Claude Code / Claude Desktop dengan konfigurasi SPEC §9.3 pada 3 PDF jurnal.
- [ ] 10.10 README: bagian "Pakai dengan agent AI (MCP)".
- [ ] 🧑 10.11 Rilis v0.2.0 (ulangi langkah publish Fase 9).

## Selesai bila

- [ ] Agent bisa membuka outline lalu membaca satu bagian dari PDF tanpa memuat seluruh dokumen
- [ ] Pemanggilan kedua untuk PDF yang sama memakai cache
