# Laporan Benchmark Caecilia Scribe

Dibuat oleh `uv run python bench/report.py` dari `bench/results/` dan `bench/gt/`.
Metrik: SPEC §10.5, detail perhitungan di `docs/DECISIONS.md` D-026.
↑ makin besar makin baik, ↓ makin kecil makin baik, — tidak berlaku atau tidak ada data.

- Dokumen dinilai: 14 (sintetis 10, nyata 4)
- Dokumen tanpa ground truth (dilewati): real-005, real-006, real-007, real-008, real-009, real-010
- Sistem: scribe, docling_raw, gemini, chatgpt
- Ground truth draf, belum diperiksa pemilik: real-001, real-002, real-003, real-004

## Skor per sistem

Rata-rata atas dokumen yang punya hasil sistem itu (kolom *Dokumen*).

| Sistem | Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|---|
| scribe | 14 | 0.961 | 0.925 | 0.782 | 0.000 | 0.992 |
| docling_raw | 14 | 0.873 | 0.535 | 0.741 | 0.002 | 0.960 |
| gemini | 4 | 0.996 | 0.981 | 0.900 | 0.000 | 1.000 |
| chatgpt | 3 | 0.934 | 0.947 | 0.376 | 0.002 | 0.987 |

- gemini: belum ada hasil untuk syn-001, syn-002, syn-003, syn-004, syn-005, syn-006, syn-007, syn-008, syn-009, syn-010
- chatgpt: belum ada hasil untuk syn-001, syn-002, syn-003, syn-004, syn-005, syn-006, syn-007, syn-008, syn-009, syn-010, real-002

## Rata-rata per fitur

Fitur diambil dari `manifest.yaml`. Baris bercetak miring mengelompokkan menurut jenis.

### text_sim ↑

| Fitur | Dokumen | scribe | docling_raw | gemini | chatgpt |
|---|---|---|---|---|---|
| *sintetis* | 10 | 0.987 | 0.870 | — | — |
| *nyata* | 4 | 0.896 | 0.881 | 0.996 | 0.934 |
| acknowledgment | 3 | 0.985 | 0.894 | 0.997 | 0.973 |
| appendix | 1 | 0.995 | 0.740 | — | — |
| bilingual_abstract | 4 | 0.929 | 0.900 | 0.998 | — |
| code | 2 | 0.967 | 0.963 | 0.997 | 0.998 |
| cross_column_paragraph | 3 | 1.000 | 0.981 | — | — |
| cross_page_paragraph | 2 | 1.000 | 0.976 | — | — |
| deep_numbering | 3 | 0.975 | 0.905 | 0.991 | 0.829 |
| english | 1 | 0.925 | 0.898 | 0.991 | 0.829 |
| figure | 5 | 0.907 | 0.893 | 0.996 | 0.934 |
| footnote | 3 | 0.962 | 0.807 | 0.991 | 0.829 |
| formula | 4 | 0.957 | 0.902 | 0.994 | 0.914 |
| hyphenation | 5 | 0.993 | 0.939 | — | — |
| keyword_headings | 8 | 0.958 | 0.887 | 0.998 | 0.998 |
| letter_headings | 3 | 0.970 | 0.910 | 0.997 | 0.986 |
| list | 4 | 0.918 | 0.809 | 0.998 | 0.973 |
| long_table | 1 | 1.000 | 0.717 | — | — |
| merged_cells | 1 | 0.959 | 0.755 | — | — |
| numbered_headings | 10 | 0.955 | 0.850 | 0.995 | 0.829 |
| numbered_list | 5 | 0.924 | 0.835 | 0.998 | 0.973 |
| page_numbers | 13 | 0.961 | 0.866 | 0.995 | 0.914 |
| reduplication | 4 | 1.000 | 0.978 | — | — |
| references | 10 | 0.955 | 0.896 | 0.996 | 0.934 |
| roman_headings | 3 | 0.881 | 0.809 | 0.998 | 0.973 |
| running_footer | 2 | 0.838 | 0.822 | 0.998 | 0.973 |
| running_header | 8 | 0.959 | 0.884 | 0.998 | 0.998 |
| single_column | 7 | 0.973 | 0.841 | 0.994 | 0.914 |
| table | 11 | 0.957 | 0.846 | 0.995 | 0.901 |
| two_column | 7 | 0.949 | 0.905 | 0.998 | 0.973 |
| watermark | 1 | 0.925 | 0.898 | 0.991 | 0.829 |

### heading_f1 ↑

| Fitur | Dokumen | scribe | docling_raw | gemini | chatgpt |
|---|---|---|---|---|---|
| *sintetis* | 10 | 0.992 | 0.610 | — | — |
| *nyata* | 4 | 0.756 | 0.350 | 0.981 | 0.947 |
| acknowledgment | 3 | 0.887 | 0.450 | 1.000 | 0.970 |
| appendix | 1 | 0.960 | 0.500 | — | — |
| bilingual_abstract | 4 | 0.938 | 0.467 | 0.923 | — |
| code | 2 | 0.842 | 0.575 | 1.000 | 0.909 |
| cross_column_paragraph | 3 | 1.000 | 0.621 | — | — |
| cross_page_paragraph | 2 | 1.000 | 0.494 | — | — |
| deep_numbering | 3 | 0.963 | 0.441 | 1.000 | 0.962 |
| english | 1 | 0.889 | 0.340 | 1.000 | 0.962 |
| figure | 5 | 0.805 | 0.446 | 0.981 | 0.947 |
| footnote | 3 | 0.936 | 0.447 | 1.000 | 0.962 |
| formula | 4 | 0.883 | 0.497 | 1.000 | 0.935 |
| hyphenation | 5 | 0.992 | 0.580 | — | — |
| keyword_headings | 8 | 0.919 | 0.508 | 0.962 | 0.909 |
| letter_headings | 3 | 0.781 | 0.405 | 1.000 | 0.939 |
| list | 4 | 0.853 | 0.422 | 0.962 | 0.970 |
| long_table | 1 | 1.000 | 0.667 | — | — |
| merged_cells | 1 | 1.000 | 0.750 | — | — |
| numbered_headings | 10 | 0.960 | 0.540 | 0.962 | 0.962 |
| numbered_list | 5 | 0.882 | 0.504 | 0.962 | 0.970 |
| page_numbers | 13 | 0.942 | 0.546 | 0.974 | 0.935 |
| reduplication | 4 | 1.000 | 0.600 | — | — |
| references | 10 | 0.894 | 0.480 | 0.981 | 0.947 |
| roman_headings | 3 | 0.803 | 0.414 | 0.962 | 0.970 |
| running_footer | 2 | 0.725 | 0.371 | 0.962 | 0.970 |
| running_header | 8 | 0.924 | 0.528 | 0.962 | 0.909 |
| single_column | 7 | 0.933 | 0.550 | 1.000 | 0.935 |
| table | 11 | 0.933 | 0.497 | 0.974 | 0.966 |
| two_column | 7 | 0.916 | 0.521 | 0.962 | 0.970 |
| watermark | 1 | 0.889 | 0.340 | 1.000 | 0.962 |

### table_cell_acc ↑

| Fitur | Dokumen | scribe | docling_raw | gemini | chatgpt |
|---|---|---|---|---|---|
| *sintetis* | 10 | 0.969 | 0.916 | — | — |
| *nyata* | 4 | 0.282 | 0.276 | 0.900 | 0.376 |
| acknowledgment | 3 | 0.667 | 0.603 | 0.745 | 0.000 |
| appendix | 1 | 1.000 | 0.810 | — | — |
| bilingual_abstract | 4 | 0.750 | 0.750 | 0.967 | — |
| code | 2 | — | — | — | — |
| cross_column_paragraph | 3 | 1.000 | 1.000 | — | — |
| cross_page_paragraph | 2 | 1.000 | 1.000 | — | — |
| deep_numbering | 3 | 0.949 | 0.942 | 0.990 | 0.752 |
| english | 1 | 0.846 | 0.827 | 0.990 | 0.752 |
| figure | 5 | 0.282 | 0.276 | 0.900 | 0.376 |
| footnote | 3 | 0.921 | 0.879 | 0.990 | 0.752 |
| formula | 4 | 0.881 | 0.914 | 0.990 | 0.752 |
| hyphenation | 5 | 0.979 | 1.000 | — | — |
| keyword_headings | 8 | 0.819 | 0.802 | 0.967 | — |
| letter_headings | 3 | 0.458 | 0.500 | 0.745 | 0.000 |
| list | 4 | 0.500 | 0.452 | 0.856 | 0.000 |
| long_table | 1 | 1.000 | 0.683 | — | — |
| merged_cells | 1 | 0.836 | 0.836 | — | — |
| numbered_headings | 10 | 0.853 | 0.795 | 0.978 | 0.752 |
| numbered_list | 5 | 0.500 | 0.452 | 0.856 | 0.000 |
| page_numbers | 13 | 0.860 | 0.816 | 0.978 | 0.752 |
| reduplication | 4 | 1.000 | 1.000 | — | — |
| references | 10 | 0.720 | 0.705 | 0.900 | 0.376 |
| roman_headings | 3 | 0.306 | 0.333 | 0.856 | 0.000 |
| running_footer | 2 | 0.000 | 0.000 | 0.856 | 0.000 |
| running_header | 8 | 0.819 | 0.780 | 0.967 | — |
| single_column | 7 | 0.936 | 0.831 | 0.990 | 0.752 |
| table | 11 | 0.782 | 0.741 | 0.900 | 0.376 |
| two_column | 7 | 0.653 | 0.667 | 0.856 | 0.000 |
| watermark | 1 | 0.846 | 0.827 | 0.990 | 0.752 |

### noise_rate ↓

| Fitur | Dokumen | scribe | docling_raw | gemini | chatgpt |
|---|---|---|---|---|---|
| *sintetis* | 10 | 0.000 | 0.000 | — | — |
| *nyata* | 4 | 0.000 | 0.009 | 0.000 | 0.002 |
| acknowledgment | 3 | 0.000 | 0.000 | 0.000 | 0.000 |
| appendix | 1 | 0.000 | 0.000 | — | — |
| bilingual_abstract | 4 | 0.000 | 0.009 | 0.000 | — |
| code | 2 | 0.000 | 0.000 | 0.000 | 0.000 |
| cross_column_paragraph | 3 | 0.000 | 0.000 | — | — |
| cross_page_paragraph | 2 | 0.000 | 0.000 | — | — |
| deep_numbering | 3 | 0.000 | 0.000 | 0.000 | 0.005 |
| english | 1 | 0.000 | 0.000 | 0.000 | 0.005 |
| figure | 5 | 0.000 | 0.007 | 0.000 | 0.002 |
| footnote | 3 | 0.000 | 0.000 | 0.000 | 0.005 |
| formula | 4 | 0.000 | 0.000 | 0.000 | 0.003 |
| hyphenation | 5 | 0.000 | 0.000 | — | — |
| keyword_headings | 8 | 0.000 | 0.004 | 0.000 | 0.000 |
| letter_headings | 3 | 0.000 | 0.000 | 0.000 | 0.000 |
| list | 4 | 0.000 | 0.009 | 0.000 | 0.000 |
| long_table | 1 | 0.000 | 0.000 | — | — |
| merged_cells | 1 | 0.000 | 0.000 | — | — |
| numbered_headings | 10 | 0.000 | 0.003 | 0.000 | 0.005 |
| numbered_list | 5 | 0.000 | 0.007 | 0.000 | 0.000 |
| page_numbers | 13 | 0.000 | 0.003 | 0.000 | 0.003 |
| reduplication | 4 | 0.000 | 0.000 | — | — |
| references | 10 | 0.000 | 0.003 | 0.000 | 0.002 |
| roman_headings | 3 | 0.000 | 0.012 | 0.000 | 0.000 |
| running_footer | 2 | 0.000 | 0.017 | 0.000 | 0.000 |
| running_header | 8 | 0.000 | 0.004 | 0.000 | 0.000 |
| single_column | 7 | 0.000 | 0.000 | 0.000 | 0.003 |
| table | 11 | 0.000 | 0.003 | 0.000 | 0.003 |
| two_column | 7 | 0.000 | 0.005 | 0.000 | 0.000 |
| watermark | 1 | 0.000 | 0.000 | 0.000 | 0.005 |

### order_score ↑

| Fitur | Dokumen | scribe | docling_raw | gemini | chatgpt |
|---|---|---|---|---|---|
| *sintetis* | 10 | 1.000 | 0.961 | — | — |
| *nyata* | 4 | 0.972 | 0.956 | 1.000 | 0.987 |
| acknowledgment | 3 | 0.964 | 0.910 | 1.000 | 0.999 |
| appendix | 1 | 1.000 | 0.846 | — | — |
| bilingual_abstract | 4 | 1.000 | 1.000 | 1.000 | — |
| code | 2 | 0.999 | 0.998 | 1.000 | 1.000 |
| cross_column_paragraph | 3 | 1.000 | 1.000 | — | — |
| cross_page_paragraph | 2 | 1.000 | 1.000 | — | — |
| deep_numbering | 3 | 1.000 | 0.967 | 1.000 | 0.960 |
| english | 1 | 1.000 | 0.947 | 1.000 | 0.960 |
| figure | 5 | 0.978 | 0.965 | 1.000 | 0.987 |
| footnote | 3 | 1.000 | 0.867 | 1.000 | 0.960 |
| formula | 4 | 1.000 | 0.938 | 1.000 | 0.980 |
| hyphenation | 5 | 1.000 | 0.962 | — | — |
| keyword_headings | 8 | 1.000 | 0.956 | 1.000 | 1.000 |
| letter_headings | 3 | 0.963 | 0.896 | 1.000 | 1.000 |
| list | 4 | 0.973 | 0.921 | 1.000 | 0.999 |
| long_table | 1 | 1.000 | 1.000 | — | — |
| merged_cells | 1 | 1.000 | 1.000 | — | — |
| numbered_headings | 10 | 1.000 | 0.975 | 1.000 | 0.960 |
| numbered_list | 5 | 0.978 | 0.937 | 1.000 | 0.999 |
| page_numbers | 13 | 1.000 | 0.966 | 1.000 | 0.980 |
| reduplication | 4 | 1.000 | 1.000 | — | — |
| references | 10 | 0.989 | 0.948 | 1.000 | 0.987 |
| roman_headings | 3 | 0.964 | 0.897 | 1.000 | 0.999 |
| running_footer | 2 | 0.945 | 0.941 | 1.000 | 0.999 |
| running_header | 8 | 1.000 | 0.976 | 1.000 | 1.000 |
| single_column | 7 | 1.000 | 0.964 | 1.000 | 0.980 |
| table | 11 | 0.990 | 0.949 | 1.000 | 0.980 |
| two_column | 7 | 0.984 | 0.956 | 1.000 | 0.999 |
| watermark | 1 | 1.000 | 0.947 | 1.000 | 0.960 |

## 5 dokumen terburuk

Per sistem, diurutkan dari `text_sim` terendah.

### scribe

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| real-002 | 0.717 | 0.750 | 0.000 | 0.000 | 1.000 |
| real-004 | 0.925 | 0.889 | 0.846 | 0.000 | 1.000 |
| syn-007 | 0.950 | 1.000 | — | 0.000 | 1.000 |
| syn-006 | 0.959 | 1.000 | 0.836 | 0.000 | 1.000 |
| real-003 | 0.960 | 0.700 | 0.000 | 0.000 | 0.891 |

### docling_raw

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| real-002 | 0.681 | 0.343 | 0.000 | 0.035 | 1.000 |
| syn-005 | 0.717 | 0.667 | 0.683 | 0.000 | 1.000 |
| syn-009 | 0.740 | 0.500 | 0.810 | 0.000 | 0.846 |
| syn-006 | 0.755 | 0.750 | 0.836 | 0.000 | 1.000 |
| syn-004 | 0.782 | 0.500 | 1.000 | 0.000 | 0.810 |

### gemini

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| real-004 | 0.991 | 1.000 | 0.990 | 0.000 | 1.000 |
| real-001 | 0.997 | 1.000 | — | 0.000 | 1.000 |
| real-003 | 0.997 | 1.000 | 0.745 | 0.000 | 1.000 |
| real-002 | 0.998 | 0.923 | 0.967 | 0.000 | 1.000 |

### chatgpt

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| real-004 | 0.829 | 0.962 | 0.752 | 0.005 | 0.960 |
| real-003 | 0.973 | 0.970 | 0.000 | 0.000 | 0.999 |
| real-001 | 0.998 | 0.909 | — | 0.000 | 1.000 |

## Skor per dokumen

### scribe

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| syn-001 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| syn-002 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| syn-003 | 1.000 | 1.000 | — | 0.000 | 1.000 |
| syn-004 | 0.967 | 0.960 | 0.917 | 0.000 | 1.000 |
| syn-005 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| syn-006 | 0.959 | 1.000 | 0.836 | 0.000 | 1.000 |
| syn-007 | 0.950 | 1.000 | — | 0.000 | 1.000 |
| syn-008 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| syn-009 | 0.995 | 0.960 | 1.000 | 0.000 | 1.000 |
| syn-010 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| real-001 | 0.985 | 0.684 | — | 0.000 | 0.998 |
| real-002 | 0.717 | 0.750 | 0.000 | 0.000 | 1.000 |
| real-003 | 0.960 | 0.700 | 0.000 | 0.000 | 0.891 |
| real-004 | 0.925 | 0.889 | 0.846 | 0.000 | 1.000 |

### docling_raw

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| syn-001 | 0.850 | 0.444 | 1.000 | 0.000 | 0.956 |
| syn-002 | 0.972 | 0.538 | 1.000 | 0.000 | 1.000 |
| syn-003 | 0.992 | 0.875 | — | 0.000 | 1.000 |
| syn-004 | 0.782 | 0.500 | 1.000 | 0.000 | 0.810 |
| syn-005 | 0.717 | 0.667 | 0.683 | 0.000 | 1.000 |
| syn-006 | 0.755 | 0.750 | 0.836 | 0.000 | 1.000 |
| syn-007 | 0.941 | 0.833 | — | 0.000 | 1.000 |
| syn-008 | 0.980 | 0.450 | 1.000 | 0.000 | 1.000 |
| syn-009 | 0.740 | 0.500 | 0.810 | 0.000 | 0.846 |
| syn-010 | 0.967 | 0.538 | 1.000 | 0.000 | 1.000 |
| real-001 | 0.984 | 0.316 | — | 0.000 | 0.996 |
| real-002 | 0.681 | 0.343 | 0.000 | 0.035 | 1.000 |
| real-003 | 0.963 | 0.400 | 0.000 | 0.000 | 0.882 |
| real-004 | 0.898 | 0.340 | 0.827 | 0.000 | 0.947 |

### gemini

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| real-001 | 0.997 | 1.000 | — | 0.000 | 1.000 |
| real-002 | 0.998 | 0.923 | 0.967 | 0.000 | 1.000 |
| real-003 | 0.997 | 1.000 | 0.745 | 0.000 | 1.000 |
| real-004 | 0.991 | 1.000 | 0.990 | 0.000 | 1.000 |

### chatgpt

| Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ | order_score ↑ |
|---|---|---|---|---|---|
| real-001 | 0.998 | 0.909 | — | 0.000 | 1.000 |
| real-003 | 0.973 | 0.970 | 0.000 | 0.000 | 0.999 |
| real-004 | 0.829 | 0.962 | 0.752 | 0.005 | 0.960 |
