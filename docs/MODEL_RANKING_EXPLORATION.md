# Eksplorasi pertama pemeringkatan pemeriksaan — LightGBM enam fitur

## Protokol ditetapkan sebelum membaca hasil pemeringkatan

Tanggal 17 November 2026. Analisis terpisah dari dashboard; spesifikasi pengguna
menetapkan seluruh cakupan **5%, 10%, 20%**, tanpa memilih cakupan terbaik.
Sumber hanya test asli, label aktual dan `positive_class_score` dari ZIP
terverifikasi. Tidak split ulang, training, tuning, kalibrasi atau threshold baru.

- Untuk N record uji: **K = ceil(p × N)**, p masing-masing 0,05/0,10/0,20.
- Urutkan skor menurun; ties persis (tanpa tolerance/rounding) memakai **posisi
  urutan asli test**, bukan nilai indeks maupun label. Label tidak menjadi
  input pengurutan.
- Precision@K = terlambat terpilih / K; Recall@K = terlambat terpilih /
  seluruh terlambat test. Baseline acak = seluruh terlambat test / N;
  ekspektasi acak K × baseline; lift = Precision@K / baseline.
- Sensitivitas ties: untuk tie group yang melintasi K, hitung jumlah terlambat
  minimum/maksimum yang bisa masuk jika slot pada tie group dipilih berbeda.
  Ini sensitivitas terhadap tie-break, bukan confidence interval. Semua cakupan
  tetap dilaporkan. Tidak mencari seed/permutasi yang memberi hasil terbaik.
- Cumulative gains: proporsi seluruh kasus terlambat yang tercakup terhadap
  proporsi record diperiksa; pembanding acak y=x. Kurva agregat disajikan pada
  grid 1% dan titik K yang ditetapkan, beserta 0%/100%, tanpa ekspor data individu.

Skrip dan tes akan memeriksa rumus, pembulatan K, pengurutan ties independen
label, rekonsiliasi serta pembagi nol. Identitas model/arsip, hash test CSV,
alignment, label dan kelas positif diverifikasi menggunakan mekanisme existing;
audit training/Colab/inferensi yang sudah lulus tidak diulang.

## Hasil aktual — selesai

Identitas model/hash arsip/anggota dan hash CSV test asli cocok. Kelas positif
metadata adalah 1 (urutan kelas [0,1]); label/skor dipertahankan menurut urutan
test yang terikat hash, bukan disejajarkan ulang dengan tebakan. Model tidak
dimuat/inferensi ulang; dipakai `positive_class_score` yang sudah terverifikasi.
Hasil hitung: **742 record, 285 terlambat, 457 tepat waktu**. Ekspektasi sebelumnya
tidak dipakai sebagai hasil hardcoded.

| Cakupan | K | Aktual terlambat terpilih | Aktual tepat waktu terpilih | Precision@K | Recall@K | Baseline acak | Ekspektasi terlambat acak | Lift@K | Terlambat tidak terpilih |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5% | 38 | 25 | 13 | 65,79% | 8,77% | 38,41% | 14,60 | 1,71× | 260 |
| 10% | 75 | 48 | 27 | 64,00% | 16,84% | 38,41% | 28,81 | 1,67× | 237 |
| 20% | 149 | 91 | 58 | 61,07% | 31,93% | 38,41% | 57,23 | 1,59× | 194 |

Cakupan aktual setelah ceil: 5,1213%; 10,1078%; 20,0809%. Ekspektasi acak adalah
nilai harapan, bukan hitungan pasti dari undian acak yang baru dijalankan.

Semua batas K melintasi tie group:

- **5%:** 2 record terikat, keduanya terlambat; satu slot. Tidak sensitif:
  hasil tetap 25 kasus terlambat, precision 65,79%.
- **10%:** 50 record terikat (32 terlambat), 19 slot. Hasil dapat menjadi
  37–55 terlambat (precision 49,33–73,33%; recall 12,98–19,30%; lift
  1,28–1,91×). Angka utama 48 mengikuti urutan asli, bukan permutasi terbaik.
- **20%:** 35 record terikat (16 terlambat), 26 slot. Hasil dapat menjadi
  85–94 terlambat (precision 57,05–63,09%; recall 29,82–32,98%; lift
  1,49–1,64×). Angka utama 91 mengikuti urutan asli.

Rentang ini sensitivitas tie-break saja, **bukan confidence interval**. Label
dipakai untuk menilai hasil/sensitivitas, bukan untuk mengurutkan record.

![Cumulative gains test historis](analysis/lightgbm-ranking-first/cumulative-gains.png)

[Grafik interaktif/offline](analysis/lightgbm-ranking-first/cumulative-gains.html) ·
[Hasil agregat lengkap](analysis/lightgbm-ranking-first/report.md) ·
[JSON agregat/provenance/checks](analysis/lightgbm-ranking-first/results.json).

## Penilaian dan batas klaim

Ada sinyal pemusatan kasus terlambat pada bagian atas test ini, sehingga **ada
alasan untuk audit kelayakan data bagi validasi temporal/populasi preventif**.
Ini belum menyatakan model layak produksi: cakupan 20% hanya mencakup 31,93%
kasus terlambat, masih menyisakan 194 kasus, dan cutoff 10% sensitif pada ties.
Lift >1 sendiri bukan bukti kelayakan operasional.

Target tetap **penyelesaian setelah jatuh tempo awal kontrak**, bukan tunggakan
bulan depan/angsuran bulanan. Data historis telah selesai; ini analisis tambahan
atas test yang sudah diperiksa, **bukan validasi independen baru**. Belum ada
bukti performa untuk aktif Lancar/tanpa tunggakan. Tidak membentuk populasi
preventif historis tanpa status dan fitur pada waktu prediksi. Riwayat revisi
jatuh tempo dan saat ketersediaan fitur tetap perlu bukti, bukan asumsi.

Analisis tidak menggantikan target metrik penelitian: accuracy/precision/F1
yang sebelumnya belum mencapai 0,70 tidak menjadi lulus karena lift ini.
Skor tetap belum dikalibrasi. Belum menilai manfaat tindak lanjut, biaya/beban
kerja nyata, drift/populasi aktif, atau generalisasi temporal. Audit berikutnya
harus memeriksa tanggal observasi, status saat itu, fitur sebelum hasil, label
follow-up dan kunci identitas yang sah; jika bukti tidak ada, jangan mengarang
cohort atau menggunakan tanggal unggah sebagai waktu observasi. **Tidak ada
audit/pengujian lanjutan yang otomatis dijalankan.**

## Pemeriksaan, reproduksi dan integritas

Tujuh tes sintetis lulus: ceil/reconciliation, ties original-order, batas ties
termasuk oracle kombinasi exhaustive, perfect/constant ranking, zero positives,
serta input/alignment tidak valid. Perhitungan nyata diperiksa independen dengan
NumPy stable argsort dan aritmetika Fraction (toleransi 1e-12), plus kurva
monoton berujung 0/100%. Ini bukan inferensi/parity model baru.

```powershell
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -m unittest tests.test_model_ranking_exploration -v
.\venv\lightgbm_6fitur_integration\Scripts\python.exe scripts/analyze_lightgbm_ranking.py
```

Environment existing: Python 3.13.9, integration dengan NumPy/Pandas/Plotly yang
sudah terpasang; tidak memasang paket. Grafik dibuat dengan Plotly existing dan
dirender Chrome lokal menggunakan profil sementara yang sudah dibersihkan.
PNG tidak perlu dibentuk ulang untuk menghitung metrik; HTML offline dihasilkan
ulang oleh skrip.

155 berkas terlindungi (model/ZIP, raw, source/UI, konfigurasi, dependensi,
dev.cmd/launcher) dan staging cocok dengan baseline awal analisis di
`docs/screenshots/model-ranking-exploration/`. Tidak mengakses database sama
sekali, sehingga tidak mengklaim pemeriksaan fingerprint database. Tidak ada
training, tuning, split ulang, kalibrasi, threshold/model/raw/dashboard diubah,
inferensi produksi atau skor disimpan. Laporan/JSON/plot hanya agregat, tanpa
nama, rekening, ID/index sumber, fitur/label/skor per-record atau daftar ranking.
Model/ZIP dan venv tetap diabaikan Git; script/tes/laporan agregat tidak diabaikan.

## Penutupan pemeriksaan — 19 November 2026

Pemeriksaan terakhir yang sebelumnya tidak memiliki keluaran sukses telah
dijalankan ulang sebagai skrip Python multiline yang dipelihara:

```powershell
.\venv\lightgbm_6fitur_integration\Scripts\python.exe -m scripts.check_model_ranking_outputs
```

Hasil **PASS, exit code 0**. Pemeriksaan mencakup struktur dan isi agregat JSON,
kecocokan seluruh baris tabel pada kedua laporan, rumus metrik dan rentang ties,
serta payload tiga trace Plotly terhadap agregat JSON. Tidak ada array fitur,
label/skor individu, indeks sumber, daftar ranking, rekening, atau identitas
nasabah. Nama enam fitur/dtype pada provenance adalah metadata skema model,
bukan nilai fitur record. HTML memuat library Plotly lokal dan agregat grafik;
PNG tidak memiliki chunk teks/EXIF tertanam. Teks laporan ditinjau dan grafik
PNG berhasil dibuka secara visual; hanya kurva agregat dan tiga titik cakupan
yang ditampilkan. Tidak ada temuan privasi yang memerlukan perubahan ekspor.

Bukti penutupan dan hash keluaran disimpan privat di
`docs/screenshots/model-ranking-exploration/closure-check.json`. Perbandingan
ulang terhadap baseline awal tetap cocok untuk 155 berkas terlindungi dan
staging. Skrip perhitungan serta ketujuh tes sebelumnya tidak diubah; hasil
tujuh tes yang sudah lulus dipakai kembali, bukan dihitung sebagai tes baru.
Tidak menjalankan ulang analisis/ranking, model, atau audit; tidak mengakses
database. Pemeriksaan baru hanya membaca keluaran, memeriksa konsistensinya,
dan menulis bukti penutupan agregat. Tidak ada proses server, akun, atau
kredensial sementara baru yang perlu dibersihkan.

Pengujian eksploratif pertama ditutup. Rekomendasi berikutnya hanya **audit
kelayakan data observasi temporal/populasi preventif**, dengan persetujuan
terpisah; tidak menjalankan validasi temporal atau mengaktifkan pemeringkatan
produksi. Seluruh batas klaim pada laporan tetap berlaku.
