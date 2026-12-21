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
