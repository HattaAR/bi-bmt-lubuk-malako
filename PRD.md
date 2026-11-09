# PRD.md
# Product Requirements Document
## BI BMT Lubuk Malako

- Versi: 5.1
- Tanggal pembaruan: 21 Oktober 2026
- Platform: Python + Streamlit
- Pengguna: Pimpinan dan Admin
- Fokus: Business Intelligence untuk pemantauan pembiayaan
- Komponen pendukung: Analisis historis, skor model, dan simulasi pembayaran pokok
- Status: Acuan implementasi, bukan pernyataan seluruh fitur telah selesai

---

## 1. Ringkasan Produk

BI BMT Lubuk Malako merupakan sistem pendukung keputusan yang mengolah
ekspor data pembiayaan menjadi informasi untuk:

1. Memantau outstanding, tunggakan, dan kolektibilitas.
2. Mengidentifikasi pembiayaan yang perlu ditinjau.
3. Melihat konsentrasi portofolio.
4. Meninjau portofolio masing-masing marketing.
5. Memahami pola penyelesaian pembiayaan historis.
6. Membandingkan simulasi pembayaran pokok.
7. Menampilkan hasil evaluasi dan keterbatasan model.
8. Mengelola pemeriksaan dan penerbitan data dashboard.

Business Intelligence menjadi fokus utama.
Machine learning merupakan informasi pendukung.

Sistem mendukung pemeriksaan dan pertimbangan pimpinan.
Keputusan pembiayaan tetap mengikuti pemeriksaan petugas dan kebijakan BMT.

---

## 2. Tujuan dan Ukuran Keberhasilan

Tujuan:

- KPI dapat ditelusuri ke sumber dan rumusnya.
- Setiap halaman menjawab kebutuhan keputusan yang jelas.
- Angka konsisten antara KPI, grafik, dan tabel.
- Data dapat diperbarui melalui proses yang terkendali.
- Pengguna memahami perbedaan fakta, skor model, dan simulasi.
- Dashboard tetap berfungsi tanpa model.

Keberhasilan diperiksa melalui:

- rekonsiliasi perhitungan;
- konsistensi filter;
- keberhasilan unggah, validasi, dan penerbitan;
- penanganan data bermasalah;
- ketepatan hak akses;
- keterbacaan tampilan;
- pengujian fungsi dan UAT;
- keterlacakan sumber dan keterbatasan.

Target kelima metrik model minimal 0,70 merupakan sasaran eksperimen.
Hasil sebenarnya dilaporkan tanpa perubahan atau pemilihan angka
yang menyesatkan.

Target model bukan prasyarat berjalannya BI deskriptif.
Penilaian kelayakan akademik tetap melalui bimbingan dan evaluasi TA.

---

## 3. Ruang Lingkup

### Termasuk

- Login dan pembatasan akses.
- Beranda.
- Kualitas Portofolio.
- Pemantauan & Prioritas.
- Detail Pembiayaan.
- Konsentrasi Portofolio.
- Portofolio Marketing.
- Analisis Historis.
- Simulasi Jadwal.
- Riwayat & Tren sesuai ketersediaan posisi laporan.
- Model & Metodologi.
- Unggah, pemeriksaan, dan penerbitan data.
- Riwayat Unggahan.
- Integrasi model jika artefak dan inputnya memenuhi syarat.
- Pengolahan sumber pendukung sesuai pemetaan yang terdokumentasi.

### Tidak termasuk pada versi awal

- EWS prediktif otomatis.
- Penetapan nasabah pasti terlambat atau macet.
- Persetujuan pembiayaan atau restrukturisasi.
- Perubahan data pada aplikasi BMT.
- Integrasi real-time.
- Penugasan marketing atau pengiriman pesan otomatis.
- Pencatatan kunjungan yang datanya belum tersedia.
- Clustering sebagai fitur aplikasi.
- Training ulang melalui dashboard.
- Pendaftaran akun publik.
- Rekonstruksi saldo dan NPF bulanan dari transaksi yang belum lengkap.

Pengelompokan sektor, nominal, dan durasi merupakan analisis deskriptif.

---

## 4. Acuan Proyek

Urutan acuan:

1. Instruksi eksplisit terbaru pengguna.
2. PRD.md untuk kebutuhan dan aturan produk.
3. DESIGN.md untuk tampilan dan interaksi.
4. AGENTS.md untuk cara kerja implementasi.
5. Dokumentasi teknis dan artefak yang relevan.
6. Referensi desain terpilih.
7. Kode lama yang masih sesuai.

Jika keputusan berubah, selaraskan dokumen terkait.

Referensi visual:

- references/pimpinan/
- references/admin/
- references/login/

Gambar referensi menentukan komposisi tampilan.
HTML referensi membantu implementasi visual.
Keduanya tidak menentukan angka aktual, rumus bisnis, atau hasil model.

---

## 5. Pengguna dan Hak Akses

Peran:

- executive: Pimpinan.
- admin: Pengelola data.

| Kemampuan | Executive | Admin |
|---|---|---|
| Dashboard pimpinan | Ya | Hanya jika diberi hak tambahan |
| Detail dan simulasi | Ya | Hanya jika diberi hak tambahan |
| Unggah dan validasi | Tidak | Ya |
| Penerbitan sumber | Tidak | Ya |
| Riwayat unggahan | Tidak | Ya |
| Training atau penggantian model melalui UI | Tidak | Tidak |

Ketentuan:

- Peran berasal dari akun.
- Tidak ada pemilihan role pada form login.
- Tidak ada pendaftaran publik atau login sosial.
- Hak akses diperiksa pada halaman dan tindakan.
- Admin tidak otomatis memiliki hak executive.
- Executive diarahkan ke Beranda.
- Admin diarahkan ke Unggah & Validasi Data.
- Akun dengan dua hak dapat berpindah ruang kerja.
- Logout membersihkan konteks autentikasi.

---

## 6. Sumber Data yang Ditetapkan

Nama berikut mengikuti nama file lokal dalam proyek.
Nama asli unggahan tetap dicatat pada metadata apabila berbeda.

| Sumber | Lokasi | Peran |
|---|---|---|
| SQLRESULT.XLS | data/raw/historis/ | Historis selesai dan pengembangan model |
| 1.XLS | data/raw/aktif/ | Sumber utama pembiayaan aktif |
| SQLRESULT1.XLS | data/raw/pendukung/ | Kamus marketing/sektor dan pemeriksaan pembanding |
| Lancar.XLS | data/raw/transaksi/ | Transaksi pendukung |
| Kurang Lancar.XLS | data/raw/transaksi/ | Transaksi pendukung |
| Diragukan.XLS | data/raw/transaksi/ | Transaksi pendukung |
| Macet.XLS | data/raw/transaksi/ | Transaksi pendukung |
| SQLRESULT2 atau SQLRESULT 2 | data/raw/pendukung/ | Arsip opsional, tidak diproses ETL utama |

Nama file transaksi dapat mempertahankan akhiran atau spasi dari sumber.
Pembaca memakai konfigurasi atau pemilihan file, bukan tebakan nama.

### 6.1 Historis: SQLRESULT

Digunakan untuk:

- analisis penyelesaian;
- pembentukan target;
- training dan evaluasi di luar dashboard.

Konfirmasi pengguna untuk sumber historis:

- tgl_akhir_trans menunjukkan pembiayaan selesai;
- tgl_jatuh_tempo merupakan jatuh tempo awal.

Makna ini tidak otomatis berlaku pada kolom bernama serupa di file aktif.

SQLRESULT tidak mempunyai no_rekening.
Jangan memasangkan record historis dengan transaksi berdasarkan
kesamaan nominal, tenor, tanggal, atau urutan baris.

### 6.2 Aktif: file 1

File 1 menjadi sumber utama untuk:

- nomor rekening pembiayaan;
- nominal awal;
- outstanding;
- tunggakan pokok;
- kolektibilitas;
- kode marketing dan sektor;
- informasi kontrak;
- detail dan simulasi;
- scoring jika input sesuai artefak model.

Pilihan sumber ini berlaku untuk implementasi saat ini.
File SQLRESULT1 tidak digunakan untuk mengganti nilai aktif secara diam-diam.

### 6.3 Pendukung: SQLRESULT1

Digunakan untuk mengambil kamus:

- kode_group1 → deskripsi_group1;
- kode_group2 → deskripsi_group2.

Sebelum digunakan:

- pastikan satu kode mempunyai satu deskripsi yang tidak ambigu;
- periksa kode yang belum mempunyai pasangan;
- simpan versi kamus dan sumbernya.

Kamus dihubungkan ke file 1 berdasarkan kode kelompok,
bukan berdasarkan urutan baris atau pencocokan kontrak.

Saldo, tunggakan, dan kolektibilitas tetap berasal dari file 1.

### 6.4 Transaksi: L, KL, D, M

Keempat file berisi record transaksi, bukan empat snapshot portofolio.

Ketentuan:

- pertahankan sumber file dan nomor baris;
- gunakan no_rekening untuk kandidat hubungan dengan file aktif;
- validasi format rekening dan hubungan sebelum digunakan;
- jangan menjumlahkan baris transaksi sebagai jumlah kontrak;
- jangan menganggap semua transaksi merupakan pembayaran;
- definisi kode_trans dan my_kode_trans harus dipetakan sebelum agregasi bisnis;
- kode/deskripsi kelompok ekspor tidak otomatis sama dengan
  kolektibilitas pada setiap transaksi;
- tidak ada perubahan otomatis pada kolektibilitas file aktif.

Data transaksi dapat disimpan dan diperiksa tanpa langsung
mengaktifkan analisis yang definisinya belum memadai.

### 6.5 SQLRESULT2

Disimpan jika diperlukan sebagai arsip pembanding.

Tidak menjadi:

- sumber aktif utama;
- kamus utama marketing/sektor;
- sumber training;
- periode sebelumnya;
- file wajib alur unggah.

---

## 7. Temuan Awal dan Batas Penggunaan

Pemeriksaan berkas saat ini menunjukkan:

- SQLRESULT: 3.709 baris dan 24 kolom.
- File 1: 427 baris dan 66 kolom.
- File 1 memiliki 427 nilai no_rekening terisi dan unik.
- SQLRESULT1: 427 baris dan 69 kolom.
- Empat file transaksi memiliki total 6.579 baris.
- Sebanyak 420 rekening file aktif ditemukan pada gabungan transaksi.

Angka tersebut adalah hasil pemeriksaan versi sekarang,
bukan konstanta yang boleh ditanam pada aplikasi.

Tujuh rekening yang tidak ditemukan dalam transaksi tidak otomatis
berarti tidak membayar atau bermasalah.

Perbedaan saldo, tunggakan, dan sebagian atribut antar-ekspor dicatat.
Penyebabnya belum dipastikan dan tidak dianggap hanya akibat beda
tanggal ekspor.

Kolom file 1 yang belum langsung digunakan:

- angsuranke: ditemukan nilai negatif dan nilai sangat besar;
- tunggakan_basil: seluruh nilai nol pada file saat ini;
- kolom periode atau kode yang maknanya belum terverifikasi.

Jangan menafsirkan nilai tersebut sebagai informasi bisnis final.
Ketidaklayakan satu kolom tidak otomatis menggagalkan seluruh dataset.

Nominal awal dan outstanding tetap dibedakan.

---

## 8. Identitas dan Unit Data

Unit aktif:

Satu record rekening pembiayaan dalam satu versi dataset aktif.

Nomor rekening:

- diperlakukan sebagai pengenal, bukan angka untuk perhitungan;
- disimpan sebagai teks dengan aturan konversi yang terdokumentasi;
- nol awal atau format yang hilang tidak boleh ditebak;
- divalidasi terhadap sumber;
- tidak dianggap sebagai identitas nasabah;
- tidak digunakan sebagai fitur prediktif.

Satu orang dapat memiliki beberapa rekening.
Jangan membuat analisis per nasabah tanpa pengenal nasabah.

Untuk versi aktif saat ini, no_rekening unik.
Keunikan wajib diperiksa kembali pada setiap unggahan.

Gunakan ID internal untuk hubungan aplikasi.
ID internal terikat pada sumber dan versi dataset.

Unit historis:

Satu record pembiayaan selesai dalam satu versi dataset.
Record historis tidak mempunyai kunci rekening untuk hubungan transaksi.

Unit transaksi:

Satu baris transaksi sumber.
Nomor rekening dapat berulang.

Nomor rekening dan tanggal saja tidak cukup menjadi ID transaksi.
Baris identik ditandai, bukan langsung dihapus.

---

## 9. Periode dan Metadata Tanggal

Periode permintaan tambahan kepada BMT:
Agustus 2025–Juli 2026.

Periode permintaan bukan otomatis:

- tanggal posisi file aktif;
- bukti seluruh transaksi tersedia;
- dua belas snapshot bulanan.

Catat secara terpisah:

- periode yang diminta;
- rentang tanggal yang ditemukan;
- tanggal posisi;
- waktu ekspor;
- waktu unggah;
- waktu penerbitan;
- status kepastian metadata.

Tanggal posisi pasti belum ditetapkan.
Petunjuk dari tanggal transaksi atau kolom selisih hari tidak
otomatis menjadi konfirmasi resmi.

Tanggal realisasi pada data aktif mencakup kontrak sebelum tiga tahun
terakhir. Jangan menyaringnya menjadi tiga tahun hanya berdasarkan
perkiraan cakupan sebelumnya.

Tanpa tanggal posisi valid:

- KPI statis dari laporan dapat ditampilkan;
- sisa hari menuju jatuh tempo tidak dihitung;
- pengingat berbasis tanggal posisi tidak diaktifkan;
- tren posisi bulanan tidak dibuat.

Tanggal unggah dan tanggal komputer tidak menggantikan tanggal posisi.

---

## 10. Pemetaan Indikator Awal

| Field internal | Kolom sumber | Sumber |
|---|---|---|
| nomor_rekening | no_rekening | File 1 |
| nominal_awal | jml_pinjaman | File 1 |
| outstanding_pokok | saldo_nominatif | File 1 |
| tunggakan_pokok | tunggakan_pokok | File 1 |
| kolektibilitas | kolektibilitas | File 1 |
| kode_marketing | kode_group1 | File 1 |
| nama_marketing | deskripsi_group1 | Kamus SQLRESULT1 |
| kode_sektor | kode_group2 | File 1 |
| nama_sektor | deskripsi_group2 | Kamus SQLRESULT1 |
| tanggal_realisasi | tgl_realisasi | File 1 |
| tanggal_jatuh_tempo_tercatat | tgl_jatuh_tempo | File 1 |
| tenor_tercatat | bi_jangka_waktu | File 1 |
| satuan_angsuran_tercatat | satuan_waktu_angsuran | File 1 |
| tanggal_selesai_historis | tgl_akhir_trans | SQLRESULT |
| jatuh_tempo_awal_historis | tgl_jatuh_tempo | SQLRESULT |

Tanggal jatuh tempo pada file aktif tidak otomatis dianggap
jatuh tempo awal untuk kebutuhan model.

Satuan angsuran tidak otomatis menjelaskan satuan tenor.
Durasi kalender dapat dihitung dari tanggal valid dan diberi nama
sesuai maknanya.

Kamus data terperinci mencakup tipe, satuan, aturan kosong,
transformasi, validasi, dan sumber setiap field.

---

## 11. ETL

### Extract

- Baca XLS/XLSX dengan pembaca yang sesuai.
- Identifikasi file, sheet, header, dan baris.
- Catat metadata serta fingerprint file.
- Simpan sumber asli tanpa modifikasi.

### Transform

- Terapkan pemetaan kolom eksplisit.
- Parse angka, tanggal, dan pengenal.
- Normalisasi spasi dan kategori.
- Validasi field yang diperlukan.
- Bentuk kamus marketing/sektor dari SQLRESULT1.
- Hubungkan kamus ke file aktif dengan hubungan many-to-one.
- Pastikan pengayaan tidak menambah jumlah record atau mengubah total.
- Tandai anomali dan record yang tidak memenuhi syarat fungsi tertentu.
- Catat alasan pengecualian.

Dilarang:

- mengubah negatif menjadi absolut secara menyeluruh;
- mengganti semua nilai kosong menjadi nol;
- menghapus outlier demi memperbaiki metrik;
- menebak tanggal;
- menjumlahkan beberapa ekspor aktif;
- menghubungkan transaksi mentah ke aktif lalu menjumlahkan
  outstanding yang terduplikasi.

Agregasi transaksi dilakukan terpisah pada grain yang tepat sebelum
digunakan bersama data aktif.

### Load

- Simpan hasil sebagai versi dataset.
- Simpan versi kamus, pemetaan, validasi, dan lineage.
- Publikasikan secara atomik.
- Pertahankan versi sebelumnya jika proses gagal.
- Pisahkan publikasi aktif, historis, dan sumber pendukung.

Aturan kelayakan BI dan model boleh berbeda.
Record yang gagal syarat fitur model tidak otomatis dihapus dari KPI.

---

## 12. Penyimpanan dan Data Mart

Penyimpanan harus persisten.

Kelompok data yang diperlukan:

| Kelompok | Isi |
|---|---|
| Administrasi | Akun, hak akses, unggahan, validasi, penerbitan |
| Metadata | Versi dataset, kamus, pemetaan, sumber, tanggal |
| Aktif | Record rekening pembiayaan per versi |
| Historis | Record pembiayaan selesai per versi |
| Transaksi pendukung | Baris transaksi dan asalnya |
| Dimensi | Marketing, sektor, kolektibilitas, tanggal sesuai kebutuhan |
| Model | Metadata, artefak evaluasi, dan hasil scoring |

Grain analitik yang direncanakan:

- Fakta aktif: satu rekening pembiayaan per versi posisi.
- Fakta historis: satu record historis per versi.
- Fakta transaksi: satu baris sumber transaksi yang diterima.
- Scoring: satu record aktif, versi dataset, dan versi model.

Ketentuan:

- Saldo tidak dijumlahkan lintas posisi waktu.
- Fakta aktif tidak digabung langsung dengan transaksi many-to-many.
- Dimensi tidak boleh menggandakan record fakta.
- Tanggal posisi yang tidak diketahui tetap memiliki status tidak diketahui.
- Riwayat transaksi tidak otomatis menyediakan saldo awal dan akhir bulan.
- Engine database dan skema fisik ditetapkan dalam rancangan data mart.

Normalisasi relasional digunakan untuk integritas.
Model dimensional digunakan sesuai kebutuhan analitik.

Pemecahan Excel menjadi 1NF–BCNF bukan prasyarat training.
Dokumen ini belum menyatakan data mart sudah diimplementasikan.

---

## 13. KPI

| Indikator | Perhitungan |
|---|---|
| Jumlah rekening pembiayaan aktif | Jumlah rekening valid pada versi dan cakupan terpilih |
| Total outstanding | Jumlah saldo_nominatif file aktif |
| Tunggakan pokok | Jumlah tunggakan_pokok file aktif |
| Outstanding KL/D/M | Jumlah outstanding dengan kategori KL, D, atau M |
| NPF | Outstanding KL/D/M / total outstanding × 100% |
| Porsi outstanding kelompok | Outstanding kelompok / outstanding cakupan × 100% |
| NPF kelompok | Outstanding KL/D/M kelompok / outstanding kelompok × 100% |
| Tingkat terlambat historis | Record selesai terlambat / record selesai dengan tanggal valid × 100% |

Aturan:

- Gunakan filter, versi, dan cakupan yang sama.
- NPF bukan rasio tunggakan terhadap outstanding.
- NPF gabungan bukan rata-rata sederhana NPF kelompok.
- Tunggakan tidak ditambahkan kembali ke outstanding.
- Penyebut nol menghasilkan status tidak dapat dihitung.
- Kategori kosong tidak dianggap Lancar.
- Hasil parsial diberi label cakupan parsial.
- Kolektibilitas mengikuti file aktif, tidak dihitung ulang dari batas hari.

Acuan 5% boleh ditampilkan sebagai acuan analisis.
Jangan menyimpulkan kesehatan seluruh BMT dari satu rasio tersebut.

---

## 14. Halaman Pimpinan

### Beranda

- Konteks sumber, versi, dan tanggal posisi.
- Filter marketing dan sektor.
- Outstanding, tunggakan pokok, dan NPF.
- Jumlah rekening pembiayaan sebagai konteks.
- Komposisi kolektibilitas.
- Daftar singkat pembiayaan untuk ditinjau.

### Kualitas Portofolio

- Pembilang dan penyebut NPF.
- Komposisi jumlah dan nominal.
- Tabel kolektibilitas.
- Tautan ke daftar terfilter.

### Pemantauan & Prioritas

Pilihan:

- Perlu Ditinjau.
- Semua Pembiayaan.

Aturan awal Perlu Ditinjau:

tunggakan_pokok > 0 ATAU kolektibilitas termasuk KL, D, M.

Urutan default: tunggakan pokok terbesar.
Tampilkan alasan peninjauan dan tie-breaker yang konsisten.

Aturan ini merupakan penyaringan prototipe, bukan klaim kebijakan resmi.

Skor opsional dan bukan dasar tunggal.
Tidak ada bobot prioritas gabungan yang dibuat tanpa evaluasi.

### Detail Pembiayaan

- Identitas record dan versi.
- Nomor rekening sesuai kebijakan akses.
- Marketing dan sektor.
- Informasi kontrak.
- Saldo, tunggakan, dan kolektibilitas.
- Alasan peninjauan.
- Skor dan metadata jika tersedia.
- Aksi kembali dan buka simulasi.

Tidak mengarang nama, kontak, atau profil nasabah.

### Konsentrasi Portofolio

Pengelompokan:

- sektor;
- nominal pembiayaan awal;
- durasi kontrak dari tanggal valid.

Tampilkan porsi, ukuran kelompok, tunggakan, dan NPF.
Batas kelompok harus eksplisit dan tidak tumpang tindih.
Kategori tidak diketahui tetap terlihat.

### Portofolio Marketing

- Jumlah pembiayaan.
- Outstanding.
- Tunggakan pokok.
- Outstanding KL/D/M.
- NPF.
- Perbandingan rasio dan nominal.
- Tautan pembiayaan per marketing.

Tidak menyimpulkan kinerja pegawai hanya berdasarkan NPF.
Tidak ada leaderboard atau sanksi otomatis.

### Analisis Historis

Sumber: SQLRESULT.

Definisi:

- tepat waktu: selesai <= jatuh tempo awal;
- terlambat: selesai > jatuh tempo awal;
- hari terlambat: max(0, selesai - jatuh tempo awal).

Tampilkan:

- jumlah record yang dapat dianalisis;
- tepat waktu dan terlambat;
- distribusi hari keterlambatan;
- pola menurut durasi dan nominal;
- filter tahun realisasi;
- pengecualian beserta alasan.

Aktif belum selesai tidak diberi label tepat waktu.

### Simulasi Jadwal

Input:

- outstanding pokok valid;
- jumlah bulan bilangan bulat positif.

Rumus:

estimasi pokok per bulan = outstanding / jumlah bulan.

Ketentuan:

- tidak termasuk margin, denda, dan biaya;
- tunggakan tidak ditambahkan kembali;
- pembayaran terakhir menyesuaikan pembulatan;
- bulanan adalah asumsi simulasi;
- tidak mengklaim kemampuan bayar;
- tidak mengubah data sumber, NPF, kolektibilitas, atau daftar pemantauan;
- tidak menghitung ulang skor hipotetis sebagai bukti risiko turun;
- bukan persetujuan restrukturisasi.

### Riwayat & Tren

Tren posisi memerlukan:

- minimal dua tanggal posisi valid dan berbeda;
- definisi metrik konsisten;
- cakupan sebanding.

Jika belum tersedia, tampilkan laporan yang ada dan keterbatasannya.
Jangan memakai transaksi sebagai pengganti snapshot NPF bulanan.

### Model & Metodologi

Satu halaman dengan tiga tab:

1. Penggunaan Skor.
2. Evaluasi Model.
3. Data & Definisi.

Halaman informatif, tanpa tombol training atau deployment.

---

## 15. Machine Learning

Algoritma penelitian:

- Decision Tree
- Random Forest
- XGBoost
- LightGBM
- SVM

Decision Tree tidak otomatis disebut C4.5.

Target:

- 0: selesai sebelum/tepat jatuh tempo awal.
- 1: selesai setelah jatuh tempo awal.

Model tidak memprediksi kolektibilitas resmi.

Fitur, preprocessing, threshold, dan model final mengikuti artefak
eksperimen yang diverifikasi.

Syarat integrasi:

- makna dan satuan fitur konsisten;
- fitur tersedia pada waktu prediksi;
- tidak menggunakan hasil penyelesaian sebagai input;
- mapping dari file 1 ke input model teruji;
- jatuh tempo tercatat yang mungkin berubah tidak otomatis menggantikan
  jatuh tempo awal yang dibutuhkan model;
- input tidak valid menghasilkan status tidak memenuhi syarat.

No_rekening hanya untuk identitas, bukan fitur.

Transaksi tidak langsung menambah fitur training SQLRESULT karena
historis tersebut belum memiliki penghubung rekening yang andal.

Model berbasis 30 hari pertama belum menjadi implementasi aktif
tanpa dataset training yang sesuai.

---

## 16. Evaluasi dan Keluaran Model

Evaluasi mengikuti prosedur sebenarnya pada setiap eksperimen.

- Preprocessing dipelajari pada training setiap fold.
- Seleksi fitur, parameter, dan threshold menggunakan training/OOF.
- OOF, testing, dan temporal dipisahkan.
- Penggunaan berulang OOF dan testing dilaporkan sesuai kenyataan.
- ROC-AUC menggunakan skor kontinu.
- Precision, recall, dan F1 merujuk kelas 1.
- Jangan menggabungkan metrik terbaik dari konfigurasi berbeda.

Artefak integrasi mencakup:

- model dan preprocessing;
- definisi serta urutan fitur;
- versi dependensi;
- definisi target;
- hasil evaluasi;
- threshold jika digunakan;
- status kalibrasi;
- aturan input tidak valid.

Hasil scoring menyimpan:

- ID record;
- versi dataset;
- versi model;
- nilai dan jenis skor;
- status;
- waktu scoring;
- alasan kegagalan.

Skor mentah tidak otomatis menjadi probabilitas terkalibrasi.
Skor tidak tersedia bukan risiko rendah.

Model dimuat dari artefak tepercaya.
Dashboard tetap berjalan tanpa model.

---

## 17. Alur Admin

Satu alur:

1. Unggah File.
2. Periksa Data.
3. Terbitkan.

Jenis sumber dipisahkan:

- pembiayaan aktif;
- historis selesai;
- kamus pendukung;
- transaksi pendukung.

Tahap awal implementasi memprioritaskan aktif, historis, dan kamus.
Transaksi boleh diimpor sebagai sumber pendukung tanpa mengaktifkan
analisis yang belum tervalidasi.

SQLRESULT2 tidak memerlukan alur unggah khusus.

### Unggah

Catat:

- jenis sumber;
- file dan sheet;
- nama laporan;
- periode permintaan/cakupan;
- waktu ekspor jika diketahui;
- tanggal posisi jika relevan;
- status kepastian metadata.

### Periksa

Tampilkan:

- jumlah baris;
- hasil pemetaan;
- pratinjau;
- masalah penghambat;
- catatan;
- fungsi yang dapat digunakan;
- fungsi yang dibatasi.

Nomor rekening diperlukan untuk hubungan per rekening pada sumber aktif
dan transaksi. Historis anonim tidak ditolak karena tidak memiliki rekening.

Data yang tidak memenuhi hubungan rekening masih dapat disimpan sebagai
sumber untuk pemeriksaan sesuai statusnya.

Ketidaktersediaan field opsional tidak menggagalkan seluruh fungsi BI.

### Terbitkan

- Tampilkan sumber sebelum dan sesudah penerbitan.
- Terbitkan hanya hasil pemeriksaan yang masih berlaku.
- Perubahan file, sheet, atau mapping membatalkan pemeriksaan terkait.
- Publikasi bersifat atomik.
- Kegagalan mempertahankan versi sebelumnya.
- Versi aktif menunjuk versi kamus yang digunakan.
- Penerbitan transaksi tidak mengubah saldo aktif.
- Penerbitan historis tidak menggantikan aktif.
- Klik berulang tidak menghasilkan duplikasi publikasi.
- Publikasi tidak memicu training otomatis.

---

## 18. Riwayat Unggahan

Catat file, jenis, pengunggah, waktu, metadata, sheet, jumlah baris,
versi mapping, temuan, penerbitan, dan penggunaan.

Bedakan:

- Status proses: belum diperiksa, perlu perbaikan, siap, diterbitkan, gagal.
- Penggunaan: belum digunakan, sumber dashboard, sumber pendukung, versi lama.

File yang tersimpan tetapi belum diterbitkan bukan file yang tidak ada.

Versi awal tidak memerlukan hapus permanen atau pemulihan satu klik.

---

## 19. Keamanan, Kinerja, dan Konsistensi

- Hak akses diperiksa pada operasi.
- Password tidak disimpan plaintext.
- Rahasia tidak dimasukkan ke repository.
- Data rekening tidak ditampilkan sebelum autentikasi.
- Tampilan publik dan contoh laporan menggunakan identitas tersamarkan.
- File mentah, database lokal, dan data hasil olahan tidak masuk repository publik.
- Unggahan tidak boleh mengeksekusi makro atau kode.
- Model tidak berasal dari unggahan bebas.
- Log tidak memuat informasi sensitif yang tidak diperlukan.
- Cache menggunakan versi dataset, kamus, dan model.
- Filter memengaruhi KPI, grafik, dan tabel secara konsisten.
- Detail membawa identitas record dan versi.
- Tampilan menggunakan formatter bersama.
- Target kinerja diukur, bukan diklaim tanpa pengujian.

---

## 20. Struktur Proyek

| Lokasi | Isi |
|---|---|
| app.py | Entry point dan navigasi |
| pages/ | Tampilan halaman |
| src/ | Layanan, ETL, perhitungan, komponen |
| assets/ | Logo dan aset aplikasi |
| data/raw/aktif/ | File 1 |
| data/raw/historis/ | SQLRESULT |
| data/raw/pendukung/ | SQLRESULT1 dan arsip opsional |
| data/raw/transaksi/ | Empat file transaksi |
| data/processed/ | Hasil ETL |
| data/snapshots/ | Hasil posisi jika persyaratan terpenuhi |
| models/ | Artefak model dan metadata |
| notebooks/ | Eksperimen yang relevan |
| references/ | Referensi UI |
| docs/ | Kamus data, KPI, ETL, data mart, pengujian |
| tests/ | Pengujian |

Keberadaan folder snapshots tidak membuktikan snapshot bulanan tersedia.

---

## 21. Urutan Implementasi

1. Selaraskan dokumen dan pemetaan sumber.
2. Susun pemetaan KPI–kolom–rumus–validasi.
3. Rancang data mart dan penyimpanan.
4. Bangun autentikasi, navigasi, tema, dan komponen.
5. Implementasikan unggah, ETL, penerbitan, dan riwayat.
6. Implementasikan KPI dan Beranda.
7. Implementasikan halaman BI aktif.
8. Implementasikan historis, simulasi, dan metodologi.
9. Integrasikan model dan transaksi sesuai kesiapan.
10. Verifikasi, rekonsiliasi, dan UAT.

---

## 22. Kriteria Penerimaan

- Sumber utama aktif berasal dari file 1.
- Pengayaan kamus tidak mengubah jumlah record atau total nominal.
- File pendukung tidak menggandakan portofolio.
- Identitas rekening dipertahankan dengan aman.
- Tidak ada hubungan historis-transaksi yang direka.
- KPI dapat direkonsiliasi ke versi sumber.
- Validasi dan publikasi konsisten.
- Kegagalan model tidak merusak BI.
- Simulasi tidak mengubah kondisi aktual.
- Tren hanya aktif jika syaratnya terpenuhi.
- Angka contoh tidak tampil sebagai data aktual.
- Batas penggunaan dan data yang belum diketahui terlihat.

---

## 23. Keputusan Terbuka

Belum ditetapkan:

- engine database dan lingkungan deployment;
- mekanisme autentikasi operasional;
- tanggal posisi pasti;
- definisi kode transaksi tertentu;
- kelengkapan transaksi;
- makna kolom yang terindikasi anomali;
- model dan paket fitur yang akan diintegrasikan.

Hal tersebut tidak menghambat rancangan dan fungsi BI yang sudah jelas.
Fungsi terkait dibatasi sampai tersedia dasar yang memadai.

Sumber aktif utama sudah ditetapkan: file 1.
Jangan mengubahnya kembali tanpa alasan dan keputusan yang terdokumentasi.