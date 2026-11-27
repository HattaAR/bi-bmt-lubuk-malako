# LightGBM enam fitur versus aturan durasi kontrak

**Pertanyaan penelitian.** Pada jumlah record yang dipilih sama, apakah
LightGBM mencakup lebih banyak penyelesaian terlambat daripada aturan durasi?

## Metode

Perbandingan offline memakai split asli yang sama, dengan 2.966 record train
dan 742 record test. Label terlambat berarti pembiayaan selesai setelah jatuh
tempo awal kontrak. Pada test terdapat 285 penyelesaian terlambat dan 457 tepat
waktu.

Satu-satunya masukan aturan durasi adalah `durasi_kontrak_hari`. Skor setiap
record test adalah proporsi terlambat dari **train** pada kelompok durasinya:

- **≤90 hari** — 941 dari 2.077 (45,31%).
- **91–180 hari** — 33 dari 83 (39,76%).
- **181–365 hari** — 61 dari 201 (30,35%).
- **>365 hari** — 103 dari 605 (17,02%).

Urutan menggunakan proporsi sebelum pembulatan. Semua kelompok memiliki
contoh train. Tidak ditemukan durasi tidak valid pada kedua split dan semua
record test tetap ikut perbandingan. Tanggal penyelesaian, lama keterlambatan,
dan prevalensi test tidak digunakan untuk menentukan skor durasi.

Kedua metode diurutkan menurut skor tertinggi. Hasil utama memakai posisi
urutan asli test untuk memecahkan skor seri, tanpa melihat label. LightGBM
menggunakan `positive_class_score` kelas 1 yang tersimpan pada bukti eksperimen.

## Hasil pada record uji yang sama

| Kapasitas | Terlambat terpilih oleh aturan durasi | Terlambat terpilih oleh LightGBM | Selisih LightGBM − durasi | Sensitivitas terhadap skor seri |
|---|---:|---:|---:|---|
| 5% · 38 record | 20 | 25 | +5 | Durasi 0–38, LightGBM 25, selisih −13 hingga +25 |
| 10% · 75 record | 42 | 48 | +6 | Durasi 0–75, LightGBM 37–55, selisih −38 hingga +55 |
| 20% · 149 record | 72 | 91 | +19 | Durasi 0–149, LightGBM 85–94, selisih −64 hingga +94 |

Ketiga batas memotong kelompok skor seri pada kedua metode. Pada aturan durasi,
ketiga batas berada dalam 523 record test kelompok ≤90 hari, yang seluruhnya
memiliki skor sama. Pada LightGBM, kelompok seri di batas 5%, 10%, dan 20%
masing-masing berisi 2, 50, dan 35 record, dengan 1, 19, dan 26 slot tersisa.
Rentang menunjukkan minimum dan maksimum kasus terlambat jika pemilihan di
dalam kelompok seri diubah. Rentang selisih memakai kemungkinan ekstrem kedua
metode. Ini ukuran sensitivitas urutan skor seri, bukan interval kepercayaan.

## Kesimpulan untuk pimpinan

Dengan urutan asli sebagai pemecah seri, LightGBM menemukan tambahan **5, 6,
dan 19 kasus terlambat historis** pada kapasitas **38, 75, dan 149 record**.
Rentang kedua metode beririsan pada semua kapasitas, sehingga keunggulan
tersebut masih bergantung pada cara memecahkan skor seri, terutama pada aturan
durasi yang memberi skor sama kepada ratusan record.

## Pemeriksaan dan keterbatasan

Identitas SHA-256 model, ZIP, anggota bukti, dan hash CSV asli train/test
cocok. Dtype, urutan, dan keselarasan fitur dengan label diperiksa memakai
`scripts/verify_lightgbm_colab.py`. Split bebas tumpang tindih indeks dan skor
tersimpan terikat pada anggota test yang telah diverifikasi. Perhitungan
memakai kembali `scripts/analyze_lightgbm_ranking.py`, dengan pemeriksaan silang
pengurutan stabil NumPy, pecahan eksak untuk proporsi, dan konstruksi ulang
pilihan minimum/maksimum pada setiap batas seri. Hasil LightGBM **25, 48, 91**
beserta rentang serinya cocok dengan eksplorasi sebelumnya.

Analisis dilakukan pada test historis pembiayaan selesai yang sebelumnya
sudah diperiksa. Hasil hanya berlaku untuk perbandingan tambahan di test
tersebut. Bukti untuk kontrak aktif dan validasi independen belum tersedia.
Tidak ada training, tuning, pembagian ulang, pemuatan estimator, inferensi
ulang, atau akses database. Laporan hanya menyimpan agregat.

[Eksplorasi pemeringkatan sebelumnya](MODEL_RANKING_EXPLORATION.md) ·
[Hasil agregat rujukan](analysis/lightgbm-ranking-first/results.json)
