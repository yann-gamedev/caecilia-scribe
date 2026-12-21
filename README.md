# Caecilia Scribe

**Caecilia Scribe** adalah konverter PDF → Markdown open source yang hasilnya siap dibaca AI: struktur dokumen (heading, paragraf, tabel) terjaga, noise seperti header, footer, dan nomor halaman dibuang, dan dokumen bisa dipotong menjadi *chunk* bermetadata untuk RAG. Fokus awal: jurnal ilmiah dan modul kuliah berbahasa Indonesia.

> **Status: dalam pengembangan.** Belum ada rilis yang bisa dipakai.

Lisensi: [Apache 2.0](LICENSE). Setiap distribusi wajib menyertakan file [NOTICE](NOTICE).

## Keterbatasan yang diketahui

- Penanda catatan kaki yang menempel pada angka tidak bisa dipisahkan. Contohnya, tahun `2025` dengan penanda catatan kaki `2` keluar sebagai `20252.`, karena parser tidak menandai teks superskrip.
