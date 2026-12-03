## Struktur Proyek Modular
```text
tbo_kasus2_kel2_np/
├── config/
│   └── cfg_np.json              # CFG asli berlabel Rule ID (R01..R32) dan leksikon Bahasa Bali
├── data/
│   ├── dataset_eval_50.csv      # 50 kalimat unik (25 positif + 25 negatif, tepat 9 kolom wajib)
│   ├── dataset_eval_50.xlsx     # Format Excel dari dataset 50 kalimat
│   └── dataset_eval_50.json     # Format JSON dari dataset 50 kalimat
├── src/
│   ├── tokenizer.py             # Normalisasi spasi, lowercase, penanganan tanda baca dan reduplikasi
│   ├── grammar.py               # Pemuatan, validasi CFG, dan pemeriksa keanggotaan langsung
│   ├── cnf.py                   # Konversi CFG -> CNF (epsilon, unit, useless, terminal, binarisasi)
│   ├── cyk.py                   # Algoritma CYK bottom-up X[i,j] + backpointer + tabel segitiga
│   ├── tree.py                  # Rekonstruksi parse tree kembali ke label CFG + render ASCII/PNG
│   ├── patterns.py              # Identifikasi pola S/P/Ket dan span token dari parse tree
│   ├── evaluate.py              # Eksperimen evaluasi, confusion matrix, metrik, benchmark waktu
│   └── main.py                  # Antarmuka CLI interaktif dan mode single-sentence
├── tests/
│   └── test_validator.py        # Unit test CNF, kesetaraan terbatas, CYK manual, dan konsistensi
├── outputs/                     # Hasil prediksi, ringkasan JSON, grafik runtime, dan parse tree PNG
└── requirements.txt
```