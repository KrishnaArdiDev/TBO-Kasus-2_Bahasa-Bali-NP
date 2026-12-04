# Validator Pola Kalimat Bahasa Bali Berpredikat Frasa Nomina (NP)
**Mata Kuliah:** Teori Bahasa dan Otomata (TBO) - Tugas Kasus 2
**Kelompok:** Kelompok 2 (Kasus 3 - Validasi Predikat NP)
**Pola Target:** Minimum S-P, Perluasan S-P-Ket


## Cara Menjalankan
1. Instal dependensi (opsional, untuk grafik PNG dan Excel):
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan unit test teknis wajib:
   ```bash
   python -m unittest discover -s tests -v
   ```
3. Jalankan eksperimen evaluasi 50 kalimat:
   ```bash
   python -m src.evaluate
   ```
4. Jalankan antarmuka CLI: 
   ```bash
   python -m src.main
   python -m src.main --sentence "I Meme dagang di peken." --show-cyk
   python -m src.main --file data/dataset_eval_50.csv --no-tree
   ```

## ATAU
1. Instal dependensi (opsional, untuk grafik PNG dan Excel):
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan unit test teknis wajib:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
3. Jalankan eksperimen evaluasi 50 kalimat:
   ```bash
   python3 -m src.evaluate
   ```
4. Jalankan antarmuka CLI:
   ```bash
   python3 -m src.main
   python3 -m src.main --sentence "I Meme dagang di peken." --show-cyk
   python3 -m src.main --file data/dataset_eval_50.csv --no-tree
   ```