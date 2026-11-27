# Perkiraan jumlah pembiayaan belum lunas saat jatuh tempo

## Protokol ditetapkan sebelum menghitung performa

- Sumbernya sheet `SQLRESULT` dari `data/raw/historis/SQLRESULT.XLS`. Unit hitung adalah record sumber karena tidak ada ID kontrak yang dapat diverifikasi. Baris bernilai identik tetap dipertahankan. Tidak ada eksklusi khusus tenor 300 atau pemotongan rentang fitur model lama.
- Untuk bulan jatuh tempo M, waktu prediksi adalah akhir hari terakhir bulan sebelumnya. Record masuk kelompok M jika tanggal realisasi ≤ tanggal prediksi, tanggal selesai > tanggal prediksi, dan jatuh tempo tercatat berada dalam M. Aturan ini sama untuk semua periode. Record dikecualikan jika tanggal tidak valid, selesai mendahului realisasi, atau enam fitur gagal memenuhi validasi `model_features.py` (termasuk durasi nonpositif). Kelayakan fitur yang sama berlaku untuk kedua metode.
- Aktual 1 jika belum lunas pada akhir tanggal jatuh tempo, termasuk record historis yang lewat jatuh tempo dan masih terbuka saat model dibangun. Aktual 0 jika lunas paling lambat pada tanggal jatuh tempo. Tanggal selesai hanya menentukan keanggotaan dan hasil. Untuk latih dan kalibrasi, hasil harus sudah dapat diketahui pada tanggal prediksi M. Semua bulan historis yang dipakai berakhir paling lambat pada tanggal tersebut, sehingga belum lunas saat lewat jatuh tempo sudah cukup untuk menetapkan 1.
- Kalender dimulai pada bulan penuh pertama setelah bulan yang memuat tanggal selesai pertama yang terlihat, yaitu Februari 2023. Latih memakai jendela meluas dari Februari 2023 sampai sebelum jendela kalibrasi. Sisakan minimal enam bulan kalender untuk latih dan enam bulan tepat sebelum M untuk kalibrasi. Untuk menjalankan evaluasi dibutuhkan minimal 100 record latih, 50 record kalibrasi, minimal 10 contoh setiap kelas di masing-masing jendela, serta minimal satu record uji. Bulan yang tidak memenuhi syarat dicatat dengan alasannya.
- Cakupan uji yang ditetapkan adalah Februari 2024–April 2026. Analisis utama meninggalkan Mei–Juli 2026 sebagai tiga bulan kalender penuh di ujung file. Analisis sensitivitas menutup uji pada Januari 2026 sehingga menyisakan Februari–Juli 2026. Tanggal selesai terakhir yang teramati, 31 Juli 2026, dipakai untuk batas file. Tanggal ekspor tidak dibuktikan. Jendela enam bulan kalibrasi dan pembanding tetap langsung mendahului setiap M pada kedua analisis.
- Setiap M memakai estimator LightGBM baru dengan `estimator_parameters` dari metadata proyek (termasuk 50 pohon, 15 daun maksimum, kedalaman maksimum 7, bobot kelas seimbang, laju 0,05 dan seed 42). Transformasi memakai tenor, nominal awal, margin historis asli, durasi realisasi–jatuh tempo, nominal awal per hari durasi, serta hari per satuan tenor. Platt memakai regresi logistik satu peubah pada margin mentah LightGBM, tanpa bobot kelas, solver `lbfgs`, `C=1.0`, dan `max_iter=1000`. Skor bulan kalibrasi dibuat oleh estimator yang hanya dilatih pada bulan sebelumnya.
- Pembanding menggunakan fraksi gabungan record terlambat di jendela kalibrasi dikali jumlah record M. Perkiraan ML adalah jumlah probabilitas terkalibrasi di M. MAE dan bias (perkiraan − aktual) memakai angka tanpa pembulatan. Selisih galat hingga `1e-9` dianggap seri untuk mengabaikan galat representasi floating-point. Laporkan juga selisih MAE apabila bulan dengan keuntungan ML terbesar dikeluarkan.
- Evaluasi klasifikasi menggabungkan prediksi bulanan dari masing-masing cakupan uji. Kelas terlambat dipilih pada probabilitas ≥0,50. Precision, recall, dan F1 mengacu ke kelas terlambat. ROC AUC memakai probabilitas kontinu. Setiap metrik diperiksa terhadap 0,70 secara terpisah.

## Hasil perkiraan bulanan

**LightGBM mengurangi MAE sebesar 0,38 kontrak per bulan, dari 3,74 menjadi 3,36, dan lebih dekat ke hasil aktual pada 20 dari 27 bulan.** Keuntungannya kecil dan tetap ada jika April 2025, bulan dengan perbaikan terbesar, dikeluarkan. Sensitivitas dengan enam bulan di ujung file memberi kesimpulan yang sama.

| Cakupan uji | Bulan | Record (aktual terlambat) | MAE aturan | MAE ML | Pengurangan MAE | Bias aturan | Bias ML | ML menang / seri / kalah |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Feb 2024–Apr 2026, sisakan 3 bulan | 27 | 1.450 (764) | 3,74 | 3,36 | 0,38 | −0,15 | +0,06 | 20 / 0 / 7 |
| Feb 2024–Jan 2026, sisakan 6 bulan | 24 | 1.340 (693) | 3,46 | 3,12 | 0,35 | +0,58 | +0,74 | 17 / 0 / 7 |

Bias positif berarti perkiraan cenderung terlalu tinggi, sedangkan bias negatif berarti cenderung terlalu rendah. Galat dan selisih dihitung sebelum pembulatan. Tanpa April 2025, MAE tetap lebih rendah **0,30** pada analisis utama dan **0,25** pada sensitivitas.

| Jatuh tempo | Layak | Aktual terlambat | Aturan 6 bulan | LightGBM | Galat aturan | Galat ML |
|---|---:|---:|---:|---:|---:|---:|
| 2024-02 | 65 | 34 | 33,87 | 32,97 | 0,13 | 1,03 |
| 2024-03 | 58 | 32 | 30,75 | 33,16 | 1,25 | 1,16 |
| 2024-04 | 68 | 36 | 36,63 | 38,49 | 0,63 | 2,49 |
| 2024-05 | 75 | 43 | 41,24 | 40,49 | 1,76 | 2,51 |
| 2024-06 | 49 | 33 | 27,13 | 27,92 | 5,87 | 5,08 |
| 2024-07 | 80 | 42 | 46,38 | 46,15 | 4,38 | 4,15 |
| 2024-08 | 52 | 32 | 28,96 | 30,24 | 3,04 | 1,76 |
| 2024-09 | 70 | 39 | 39,95 | 38,36 | 0,95 | 0,64 |
| 2024-10 | 63 | 36 | 35,98 | 36,33 | 0,02 | 0,33 |
| 2024-11 | 57 | 26 | 32,97 | 32,68 | 6,97 | 6,68 |
| 2024-12 | 56 | 19 | 31,40 | 30,24 | 12,40 | 11,24 |
| 2025-01 | 54 | 26 | 27,71 | 26,34 | 1,71 | 0,34 |
| 2025-02 | 65 | 38 | 32,87 | 34,96 | 5,13 | 3,04 |
| 2025-03 | 57 | 23 | 28,73 | 28,51 | 5,73 | 5,51 |
| 2025-04 | 48 | 27 | 22,91 | 25,39 | 4,09 | 1,61 |
| 2025-05 | 58 | 31 | 27,36 | 26,77 | 3,64 | 4,23 |
| 2025-06 | 48 | 30 | 23,29 | 24,80 | 6,71 | 5,20 |
| 2025-07 | 50 | 26 | 26,52 | 24,86 | 0,52 | 1,14 |
| 2025-08 | 47 | 20 | 25,23 | 24,98 | 5,23 | 4,98 |
| 2025-09 | 47 | 15 | 23,96 | 23,55 | 8,96 | 8,55 |
| 2025-10 | 48 | 23 | 24,00 | 23,84 | 1,00 | 0,84 |
| 2025-11 | 43 | 21 | 20,92 | 20,81 | 0,08 | 0,19 |
| 2025-12 | 41 | 20 | 19,56 | 19,77 | 0,44 | 0,23 |
| 2026-01 | 41 | 21 | 18,57 | 19,18 | 2,43 | 1,82 |
| 2026-02 | 38 | 24 | 17,08 | 17,84 | 6,92 | 6,16 |
| 2026-03 | 40 | 22 | 19,22 | 20,10 | 2,78 | 1,90 |
| 2026-04 | 32 | 25 | 16,70 | 17,01 | 8,30 | 7,99 |

**Cek Juni 2025.** Dari 68 record yang jatuh tempo, 20 sudah lunas pada akhir 31 Mei dan 48 masuk kelompok uji. Sebanyak 30 akhirnya terlambat. Dari 338 record pembanding Desember 2024–Mei 2025, ada 174 tepat waktu, 142 terlambat dan sudah lunas, serta 22 terlambat dan masih terbuka per akhir 31 Mei. Perkiraan aturan adalah 164/338 × 48 = 23,29 dengan galat absolut 6,71. Perkiraan ML adalah 24,80 dengan galat 5,20.

**Rekonsiliasi sumber.** Dari 3.709 record, 989 sudah lunas dan satu belum direalisasikan pada tanggal prediksi bulan masing-masing. Sebanyak 2.719 memenuhi aturan kelompok bulanan sebelum batas kalender. Tidak ada pengecualian tambahan karena validitas tanggal atau fitur. Sebanyak 121 dari 2.719 punya bulan jatuh tempo sebelum Februari 2023. Record tenor 300 tetap dibaca, tetapi tidak memenuhi syarat kelompok bulanan. Semua bulan dalam rentang uji memenuhi syarat minimum.

## Klasifikasi dan target 0,70

| Metrik | Analisis utama | Sensitivitas | Mencapai 0,70 |
|---|---:|---:|---|
| Accuracy | 0,5862 | 0,5933 | Tidak pada keduanya |
| Precision kelas terlambat | 0,5998 | 0,5951 | Tidak pada keduanya |
| Recall kelas terlambat | 0,6453 | 0,6681 | Tidak pada keduanya |
| F1 kelas terlambat | 0,6217 | 0,6295 | Tidak pada keduanya |
| ROC AUC | 0,6098 | 0,6152 | Tidak pada keduanya |

Kelima target belum tercapai. MAE bulanan mengukur ketepatan perkiraan jumlah, sedangkan kelima metrik ini mengukur hasil pada tingkat record.

## Batas interpretasi

SQLRESULT.XLS hanya memuat pembiayaan yang sudah selesai. Pembiayaan yang masih aktif saat ekspor tidak tercatat. Menjauhkan bulan uji dari akhir file dapat mengurangi bias tersebut, tetapi tidak menghilangkannya.

Ini simulasi retrospektif dari satu berkas pembiayaan selesai. Riwayat revisi jatuh tempo belum tersedia, sehingga eksperimen memakai jatuh tempo tercatat dan belum bisa membuktikan kesamaannya dengan tanggal yang diketahui petugas di tiap akhir bulan. Nilai agregat belum cukup untuk menerapkan prakiraan pada portofolio aktif. Manfaatnya untuk pembagian tugas marketing tetap perlu dikonfirmasi kepada BMT.

## Reproduksi

Jalankan dari root proyek menggunakan environment audit yang sudah tersedia.

```powershell
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -B -m scripts.evaluate_monthly_maturity
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -B -m unittest -v tests.test_monthly_maturity_experiment tests.test_model_features
```

Skrip menggunakan Python 3.13.9, LightGBM 4.6.0, scikit-learn 1.6.1, Pandas 2.2.3, NumPy 2.4.6, SciPy 1.16.3, dan xlrd 2.0.2. Skrip membaca XLS dan parameter dari metadata, membangun estimator sementara di memori, lalu menghasilkan [CSV agregat](analysis/lightgbm-monthly-maturity/monthly.csv) dan ringkasan agregat di terminal. Empat belas tes lulus. Pemeriksaan terpisah membaca ulang kolom tanggal Excel dan mencocokkan jumlah, hasil aktual, pembanding, dan galat pada seluruh baris CSV.
