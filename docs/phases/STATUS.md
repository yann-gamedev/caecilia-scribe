# Status Pengerjaan

| Fase | Status | Catatan |
|---|---|---|
| 0 — Scaffolding | ✅ Selesai | Di-merge ke `main`; D-001, D-002 disetujui |
| 1 — IR & models | ✅ Selesai | Di-merge ke `main`; D-003, D-004 disetujui |
| 2 — Data sintetis | ✅ Selesai | Di-merge ke `main`; D-005, D-006 disetujui |
| 3 — Docling backend | ✅ Selesai | Di-merge ke `main`; D-007, D-008 disetujui |
| 4 — Pascaproses | ✅ Selesai | Di-merge ke `main`; D-009–D-012 disetujui |
| 5 — Renderer | ✅ Selesai | Di-merge ke `main`; D-013–D-015 disetujui |
| 6 — Chunker | ✅ Selesai | Di-merge ke `main`; D-016–D-022 disetujui |
| 7 — CLI & API | ✅ Selesai | Di-merge ke `main`; D-023–D-025 disetujui |
| 8 — Benchmark | ✅ Selesai | Di-merge ke `main`; D-026–D-035 disetujui. 8.5 selesai (10 dokumen nyata, D-036). Susulan bebas: 🧑 8.6, 8.8 |
| 9 — Rilis v0.1 | ⏳ Aktif | 9.1–9.5, 9.7, dan 9.8 selesai; berikutnya tugas 🧑 9.9 (publish ke PyPI) |
| 10 — MCP server (v0.2) | ⬜ Belum | |

Legenda: ⬜ Belum · ⏳ Aktif · 👀 Menunggu review pemilik · ✅ Selesai

**Fase aktif:** 9
**Terakhir diperbarui:** 2026-12-28

## Rencana menuju rilis v0.1.0

Urut dari atas. 🧑 = dikerjakan pemilik, 🤖 = dikerjakan agent, ❓ = butuh keputusan pemilik dulu.

| # | Langkah | Siapa | Keterangan |
|---|---|---|---|
| 1 | Perbaiki header berjalan yang lolos | ✅ 🤖 | Selesai 2026-12-24 (D-038). |
| 2 | Uji di Linux | ✅ 🤖 | Selesai 2026-12-25 lewat GitHub Actions (D-039). |
| 3 | Sesuaikan butir benchmark SPEC §13 | ✅ | Selesai 2026-12-25 (D-041). Koreksi GT (8.8) dilanjutkan setelah rilis. |
| 4 | Merge `phase-9-release` ke `main`, lalu push | ✅ | Selesai 2026-12-25. |
| 5 | Buat akun PyPI dan TestPyPI, 2FA, token (9.6) | 🧑 | Nama `caecilia-scribe` belum dipakai di PyPI per 2026-12-24. |
| 6 | Sesuaikan tanggal `CHANGELOG.md`, `uv build` ulang | ✅ 🤖 | Selesai 2026-12-25. Paket di `dist/` sudah diuji di virtualenv bersih. Sesuaikan tanggal lagi bila 9.9 jatuh di hari lain. |
| 7 | Publish ke TestPyPI (9.7) | ✅ 🧑 | Selesai 2026-12-28. |
| 8 | Uji instalasi dari TestPyPI di virtualenv baru (9.8) | ✅ 🤖 | Selesai 2026-12-28. |
| 9 | Publish ke PyPI (9.9) | 🧑 | |
| 10 | Tag `v0.1.0` dan GitHub Release (9.10) | 🧑 | Setelah ini, badge versi PyPI bisa ditambahkan ke README. |

Halaman proyek (`site/`, D-040) sudah dibuat dan diterbitkan lewat GitHub Pages di https://yann-gamedev.github.io/caecilia-scribe/. Setelah 9.9, ganti perintah instalnya ke PyPI.

Setelah v0.1.0: Fase 10 (MCP server, v0.2).
