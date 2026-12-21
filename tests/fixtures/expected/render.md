---
title: "Model Prediksi \"Debit\" Sungai"
source: "render.pdf"
pages: 2
generator: "caecilia-scribe 0.0.0-test (backend: docling)"
---

# Model Prediksi "Debit" Sungai

Rina Kusuma, Universitas Lembah Hijau

## 1. PENDAHULUAN

Data dikumpulkan oleh pengelola daerah[^1]. Pengukuran memakai alat otomatis.

1. Mengumpulkan data debit.

2. Menyusun model | regresi.

- curah hujan harian;

<!-- formula: raw -->
$$
Q = β0 + β1P + ε
$$

```python
model = fit(data)
```

| Variabel | Koefisien |
| --- | --- |
| Konstanta | 12,40 |
| Curah hujan | 0,63 |

*Tabel 1. Hasil estimasi*

## 2. HASIL

| Jenjang | Tahun 2025 Negeri | Tahun 2025 Swasta |
| --- | --- | --- |
| SD | 120 | 45 |

![Gambar](figure-2-1)

*Gambar 1. Debit \*harian\**

\# 3 stasiun dipakai sebagai acuan.

## Catatan Kaki

[^1]: Pengelola adalah balai wilayah sungai.
