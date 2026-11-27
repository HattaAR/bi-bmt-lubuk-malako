# Eksplorasi pertama pemeringkatan — hasil agregat



17 November 2026. Pertanyaan: apakah skor memusatkan kasus penyelesaian terlambat pada cakupan pemeriksaan terbatas?

Test asli: **742 record**, **285 terlambat**, **457 tepat waktu**. Baseline acak 38.40970350%.



| Cakupan | K | Aktual terlambat | Aktual tepat waktu | Precision@K | Recall@K | Baseline acak | Ekspektasi terlambat acak | Lift@K | Terlambat tidak terpilih |
|---|---|---|---|---|---|---|---|---|---|
| 5% | 38 | 25 | 13 | 65,79% | 8,77% | 38,41% | 14,60 | 1,71× | 260 |
| 10% | 75 | 48 | 27 | 64,00% | 16,84% | 38,41% | 28,81 | 1,67× | 237 |
| 20% | 149 | 91 | 58 | 61,07% | 31,93% | 38,41% | 57,23 | 1,59× | 194 |



## Aturan dan sensitivitas ties



K=ceil(p×N); skor menurun; ties persis dipecahkan menurut posisi urutan test asli. Label tidak dipakai mengurutkan. Ketiga cakupan ditetapkan sebelum hasil dilihat.

Pemilihan acak tanpa pengembalian mempunyai ekspektasi K×prevalensi; ini nilai harapan, bukan jumlah kasus yang pasti didapat pada satu undian.



- 5% (cakupan aktual 5.1213%): ties melintasi K; 37 record di atas, tie group 2 record (2 terlambat), 1 slot. Rentang kasus terlambat terpilih 25–25; precision 65.7895%–65.7895%; recall 8.7719%–8.7719%; lift 1.7128–1.7128. Sensitif terhadap tie-break: tidak.

- 10% (cakupan aktual 10.1078%): ties melintasi K; 56 record di atas, tie group 50 record (32 terlambat), 19 slot. Rentang kasus terlambat terpilih 37–55; precision 49.3333%–73.3333%; recall 12.9825%–19.2982%; lift 1.2844–1.9092. Sensitif terhadap tie-break: ya.

- 20% (cakupan aktual 20.0809%): ties melintasi K; 123 record di atas, tie group 35 record (16 terlambat), 26 slot. Rentang kasus terlambat terpilih 85–94; precision 57.0470%–63.0872%; recall 29.8246%–32.9825%; lift 1.4852–1.6425. Sensitif terhadap tie-break: ya.



## Grafik



[Buka cumulative gains interaktif/offline](cumulative-gains.html). Kurva agregat pada grid 1% dari 0–100%, dengan titik K yang ditetapkan dan garis acak y=x. Bukan grafik performa produksi.

![Cumulative gains agregat test historis](cumulative-gains.png)



## Batas penelitian dan keputusan lanjutan



- Target 1 adalah penyelesaian setelah jatuh tempo awal kontrak; target 0 sebelum/tepat jatuh tempo. Ini bukan menunggak bulan depan atau terlambat angsuran bulanan.

- Data adalah pembiayaan historis selesai; analisis tambahan pada test yang sudah diperiksa, bukan holdout independen baru. Tidak ada split ulang atau perubahan threshold.

- Belum membuktikan performa pada pembiayaan aktif Lancar/tanpa tunggakan. Tidak dibentuk populasi preventif historis karena status dan fitur pada waktu prediksi belum dibuktikan.

- Skor belum dikalibrasi; ties/min–max bukan interval ketidakpastian statistik. Data berulang/identitas entitas, drift, waktu tersedianya fitur dan revisi jatuh tempo masih perlu diperiksa.

- Ini tidak menggantikan target metrik penelitian yang telah ditetapkan. Hasil evaluasi terverifikasi sebelumnya tetap berlaku; tidak mengklaim seluruh metrik ≥0,70.

- Pada cakupan 20%, hanya 91 dari 285 kasus terlambat tercakup (31.93%); 194 kasus tetap tidak terpilih. Ini menunjukkan konsentrasi kasus pada skor teratas di test ini, sekaligus keterbatasan cakupan dan sensitivitas ties, bukan bukti efektivitas tindak lanjut.

- Ada alasan melanjutkan **audit kelayakan data** untuk validasi temporal/populasi preventif. Lift >1 saja bukan bukti kelayakan produksi. Gerbang audit: waktu observasi, status Lancar/tanpa tunggakan saat itu, tanggal/fitur sebelum hasil, identitas yang sah, dan label follow-up yang sesuai. Audit tersebut belum dilakukan pada tugas ini.

- Jika informasi tersebut tidak tersedia, jangan membuat cohort preventif atau uji temporal dengan mengganti tanggal/menebak tautan entitas. Tidak ada pengujian berikutnya dijalankan otomatis.



## Reproduksi dan integritas



Jalankan dari root dengan environment integrasi existing: ` .\venv\lightgbm_6fitur_integration\Scripts\python.exe scripts/analyze_lightgbm_ranking.py `.

Perhitungan unit: ` .\venv\lightgbm_6fitur_audit\Scripts\python.exe -m unittest tests.test_model_ranking_exploration -v `.

Identitas/hashes, hasil agregat dan cross-check NumPy stable argsort + aritmetika Fraction tersimpan di results.json. Tidak mengekspor nama, rekening, indeks/session index, array fitur, label individu, skor individu atau daftar ranking.

Model hanya di-hash, tidak dideserialisasi. Tidak melakukan inferensi baru, training, akses database, aktivasi UI, instalasi paket, atau perubahan staging. Model dan ZIP tetap privat/diabaikan Git.
