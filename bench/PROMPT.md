# Prompt konversi PDF untuk sistem AI eksternal

Status: **disetujui** pemilik (D-029). Tugas 8.6, SPEC §10.3.

Prompt ini dipakai **apa adanya dan sama persis** untuk Gemini, ChatGPT, dan Claude. Ketiga
hasilnya dibandingkan dengan `bench/diff_helper.py` (tugas 8.7), lalu dikoreksi manual menjadi
ground truth (8.8). Karena itu, aturan di prompt dibuat sama dengan cara metrik membaca
Markdown (D-026). Bila prompt diubah setelah ada hasil, semua dokumen harus dikonversi ulang.

## Cara memakai

1. Buka **percakapan baru** untuk setiap dokumen, supaya dokumen sebelumnya tidak memengaruhi
   hasil.
2. Lampirkan satu PDF, lalu tempel prompt di bawah ini tanpa perubahan.
3. Bila jawaban terpotong karena terlalu panjang, kirim `Lanjutkan tepat dari kata terakhir,
   tanpa mengulang.` lalu sambungkan jawabannya di file yang sama.
4. Simpan jawaban sebagai `bench/results/<sistem>/<id>.md` (UTF-8), dengan `<sistem>` salah
   satu dari `gemini`, `chatgpt`, `claude` dan `<id>` sesuai `manifest.yaml`. Bila jawaban
   terbungkus satu blok ```` ```markdown ````, tidak apa-apa: pembungkusnya dibuang otomatis.
5. Isi tabel **Catatan run** di bawah. Model yang berbeda bisa memberi hasil yang berbeda.

Folder `bench/results/` tidak ikut ter-commit (`.gitignore`), jadi teks jurnal tetap di
komputer pemilik.

## Prompt

```text
Ubah PDF terlampir menjadi Markdown. Tugasmu menyalin, bukan meringkas: setiap kata di badan
dokumen harus ada, sama persis dengan PDF, dalam urutan baca yang benar.

Aturan:

1. Tulis hanya Markdown dokumennya. Jangan menambah pengantar, komentar, penjelasan, atau
   kesimpulan, dan jangan membungkus jawaban dengan blok kode.
2. Jangan memperbaiki, menerjemahkan, atau mengubah ejaan, angka, maupun istilah. Salin
   apa adanya, termasuk salah ketik di PDF.
3. Urutan baca: pada halaman dua kolom, baca kolom kiri sampai habis, lalu kolom kanan.
   Paragraf yang terpotong antarkolom atau antarhalaman ditulis sebagai satu paragraf utuh.
4. Kata yang dipenggal di akhir baris dengan tanda hubung disambung kembali
   ("pene-" + "litian" → "penelitian"). Tanda hubung yang memang bagian kata tetap ditulis
   ("buku-buku", "uji-t").
5. Buang semua yang bukan isi dokumen: header berjalan (nama jurnal, volume, judul singkat),
   footer, nomor halaman, watermark, dan teks yang berulang di setiap halaman.
6. Judul dan heading:
   - judul artikel memakai `#`;
   - bagian utama memakai `##` (termasuk ABSTRAK, ABSTRACT, PENDAHULUAN, METODE, HASIL,
     PEMBAHASAN, KESIMPULAN, UCAPAN TERIMA KASIH, DAFTAR PUSTAKA, LAMPIRAN);
   - subbagian memakai `###`, sub-subbagian memakai `####`;
   - tulis teks heading persis seperti di PDF, termasuk nomornya ("2.1 Desain Penelitian")
     dan huruf besar-kecilnya.
7. Nama penulis, afiliasi, email, dan "Kata kunci"/"Keywords" ditulis sebagai paragraf
   biasa, bukan heading.
8. Paragraf dipisahkan satu baris kosong. Jangan memotong satu paragraf menjadi beberapa
   baris.
9. Tabel ditulis sebagai tabel Markdown dengan garis tegak (`| a | b |`), baris pertama
   sebagai header, diikuti baris `|---|---|`. Bila ada sel gabungan, tulis isinya di setiap
   sel yang tertutup sel gabungan itu. Tabel yang terpotong antarhalaman ditulis sebagai satu
   tabel. Caption tabel ("Tabel 1. …") ditulis sebagai paragraf tersendiri tepat di atas
   tabelnya.
10. Gambar, grafik, dan diagram: tulis hanya caption-nya ("Gambar 1. …") sebagai paragraf
    tersendiri, di tempat gambar itu berada. Jangan mendeskripsikan isi gambar dan jangan
    menyalin teks di dalam gambar.
11. Rumus ditulis dalam LaTeX: rumus baris tersendiri dengan `$$ … $$`, rumus di dalam
    kalimat dengan `$ … $`. Nomor rumus seperti "(1)" ditulis setelah rumusnya.
12. Daftar berbutir memakai `- `, daftar bernomor memakai `1. ` sesuai nomor di PDF.
13. Catatan kaki: penanda di teks ditulis `[^1]`, `[^2]`, dan seterusnya, dan isinya
    ditulis di akhir dokumen sebagai `[^1]: isi catatan`.
14. Daftar pustaka: setiap entri satu paragraf, sama persis dengan PDF.
15. Jangan menambahkan apa pun yang tidak ada di PDF, termasuk daftar isi, ringkasan,
    tautan, atau teks pengganti untuk bagian yang tidak terbaca. Bila ada bagian yang
    benar-benar tidak terbaca, tulis `[tidak terbaca]` di tempatnya.
```

## Catatan run

| Sistem | Model / versi | Tanggal | Catatan |
|---|---|---|---|
| gemini | | | |
| chatgpt | | | |
| claude | | | |

## Catatan untuk ground truth (8.8)

Saat menyimpan `bench/gt/real-<id>.md`, tambahkan front matter supaya `noise_rate` tahu header
dan footer yang seharusnya dibuang (D-026), misalnya:

```yaml
---
header:
  - "Jurnal Pendidikan Nusantara, Vol. 7, No. 2, Desember 2026"
footer:
  - 'Halaman \d+'
  - '\d+'
---
```

`header` berisi teks header berjalan apa adanya. `footer` berisi pola regex yang harus cocok
dengan **seluruh** baris footer.

Draf GT yang belum diperiksa pemilik diberi `status: draft` di front matter. `report.py` tetap
menilainya, tetapi mencantumkannya di bagian atas `REPORT.md` (D-034). Setelah memeriksa draf,
hapus baris itu. Catatan koreksi draf ada di `bench/gt/real-<id>.notes.md` (ikut di-gitignore).
