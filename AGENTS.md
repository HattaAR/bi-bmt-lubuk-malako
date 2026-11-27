# AGENTS.md
# Panduan AI Coding Agent
## BI BMT Lubuk Malako

- Versi: 5.1
- Tanggal: 21 Oktober 2026
- Platform: Python + Streamlit
- Acuan produk: PRD.md
- Acuan visual: DESIGN.md

---

## 1. Peran Agent

Agent mengimplementasikan kebutuhan yang telah disepakati,
memeriksa hasilnya, dan melaporkan keterbatasan secara jujur.

Fokus proyek adalah Business Intelligence.
Machine learning merupakan komponen pendukung.

Jangan mengubah proyek menjadi:

- EWS prediktif otomatis;
- aplikasi persetujuan pembiayaan;
- sistem penagihan otomatis;
- aplikasi clustering;
- integrasi real-time.

---

## 2. Wajib Dibaca

Sebelum bekerja, baca yang relevan:

1. AGENTS.md.
2. PRD.md.
3. DESIGN.md.
4. Referensi UI halaman terkait.
5. Kode existing.
6. Dokumentasi data dan artefak model jika dibutuhkan.
7. Pengujian terkait.

Gunakan nama file dokumen yang sudah ada.
Jangan membuat PRD.md dan prd.md sebagai dua dokumen.

Jangan mengaku membaca file atau menjalankan pengujian yang belum dilakukan.

---

## 3. Prioritas Instruksi

Ikuti:

1. Instruksi eksplisit terbaru pengguna.
2. PRD terbaru.
3. DESIGN terbaru.
4. Referensi UI yang dipilih.
5. HTML referensi.
6. Kode lama yang masih sesuai.

Jika keputusan berubah, sinkronkan dokumen terkait.

Visual tidak boleh mengubah rumus bisnis.
Angka desain tidak menjadi nilai aplikasi.
Kode lama tidak mengalahkan keputusan terbaru.

Jangan meminta ulang konfirmasi untuk keputusan yang sudah disepakati.

---

## 4. Keputusan Sumber yang Sudah Ditetapkan

| Jenis | Sumber | Lokasi |
|---|---|---|
| Aktif utama | 1.XLS | data/raw/aktif/ |
| Historis | SQLRESULT.XLS | data/raw/historis/ |
| Kamus marketing/sektor | SQLRESULT1.XLS | data/raw/pendukung/ |
| Transaksi | Lancar, Kurang Lancar, Diragukan, Macet | data/raw/transaksi/ |
| Arsip opsional | SQLRESULT2 / SQLRESULT 2 | data/raw/pendukung/ |

Aturan:

- Jangan kembali menjadikan SQLRESULT1 sumber aktif secara diam-diam.
- Jangan mengganti saldo, tunggakan, atau kolektibilitas file 1
  dengan nilai dari file pendukung.
- Jangan memasukkan SQLRESULT2 ke ETL utama.
- Jangan menganggap file pendukung sebagai periode sebelumnya.
- Jangan menjumlahkan seluruh file sebagai satu portofolio.
- Nama asli dan nama lokal file dicatat bila berbeda.
- Gunakan konfigurasi path atau pemilihan file yang eksplisit.

File 1 sudah dipilih untuk implementasi saat ini.
Pertanyaan yang belum terjawab dicatat sebagai keterbatasan fungsi terkait,
bukan alasan menghentikan seluruh pekerjaan.

---

## 5. Marketing dan Sektor

Bangun kamus dari SQLRESULT1:

- kode_group1 → deskripsi_group1;
- kode_group2 → deskripsi_group2.

Hubungkan ke file 1 berdasarkan kode.

Persyaratan:

- satu kode mempunyai satu label yang tidak ambigu;
- konflik dideteksi sebelum join;
- join many-to-one;
- kode tidak dikenal tetap memiliki record;
- jumlah baris aktif tidak bertambah;
- total nominal, outstanding, dan tunggakan tidak berubah;
- sumber dan versi kamus disimpan.

Jangan menyalin nama berdasarkan nomor baris.
Jangan melakukan join kontrak file 1 dengan SQLRESULT1 berdasarkan
kemiripan nominal atau tanggal.

Label sumber yang tidak jelas tidak diubah menjadi kategori baru
berdasarkan dugaan.

---

## 6. Identitas

File 1 memiliki no_rekening.
Historis SQLRESULT tidak memiliki no_rekening.

Aturan rekening:

- perlakukan sebagai pengenal teks;
- periksa tipe dan tampilan sumber;
- jangan memakai float sebagai kunci bisnis;
- jangan menebak nol awal atau digit yang hilang;
- dokumentasikan normalisasi;
- deteksi benturan hasil normalisasi;
- validasi keunikan per versi aktif.

Nomor rekening tidak otomatis sama dengan ID nasabah.
Jangan membuat riwayat antar-kontrak nasabah tanpa kunci nasabah.

ID internal digunakan untuk penyimpanan dan navigasi.
Sertakan versi dataset agar record tidak tertukar.

Nomor rekening bukan fitur model.

---

## 7. Transaksi

Empat file transaksi dapat memuat banyak baris per rekening.

Sebelum analisis bisnis:

- periksa skema dan tipe;
- catat file serta baris asal;
- validasi rekening;
- periksa rentang tanggal;
- petakan kode transaksi;
- periksa tumpang tindih antarfile;
- bedakan duplikasi potensial dari transaksi sah yang nilainya sama.

Jangan:

- menganggap semua baris sebagai pembayaran;
- menganggap nama file selalu sama dengan kolektibilitas tiap baris;
- menjadikan rekening + tanggal sebagai ID transaksi unik;
- menghapus duplikasi tanpa aturan;
- menganggap transaksi lengkap hanya karena rentang tanggal sesuai;
- menghubungkan transaksi langsung ke aktif lalu menjumlahkan saldo berulang;
- menyimpulkan tidak membayar karena tidak ditemukan transaksi;
- menyambungkan transaksi ke historis anonim dengan tebakan.

Jika dibutuhkan bersama aktif, agregasikan transaksi terlebih dahulu
sesuai grain dan periode yang terdokumentasi.

Penggunaan transaksi untuk fitur model memerlukan dataset training
dan waktu pengamatan yang sesuai.

---

## 8. Tanggal dan Cakupan

Periode permintaan tambahan:
Agustus 2025–Juli 2026.

Bedakan periode permintaan, tanggal transaksi, tanggal realisasi,
tanggal jatuh tempo, tanggal selesai, tanggal posisi, ekspor,
unggah, dan publikasi.

Jangan:

- otomatis mengisi posisi 31 Juli 2026;
- memakai tanggal transaksi maksimum sebagai posisi;
- memakai tanggal unggah atau komputer sebagai posisi;
- menganggap cakupan permintaan sebagai bukti 12 snapshot;
- menghapus kontrak lama agar sesuai klaim tiga tahun.

Tanggal posisi belum pasti tidak menghalangi KPI statis.
Batasi pengingat hari dan tren yang memerlukan tanggal posisi.

Konfirmasi tgl_akhir_trans sebagai tanggal selesai berlaku
pada sumber historis SQLRESULT, bukan seluruh file.

---

## 9. Anomali yang Harus Ditangani

Pada sumber saat ini:

- angsuranke file 1 memuat nilai negatif dan sangat besar;
- tunggakan_basil file 1 seluruhnya nol;
- terdapat perbedaan nilai antar-ekspor aktif;
- terdapat tanggal atau tenor yang perlu validasi untuk fungsi tertentu.

Jangan memperbaiki dengan tebakan.

Simpan nilai mentah dan status validasi.
Nonaktifkan penggunaan kolom bermasalah untuk indikator terkait.

Anomali tenor atau tanggal tidak otomatis menghapus saldo valid
dari total outstanding.

Jangan mengubah negatif menjadi absolut atau semua kosong menjadi nol.

---

## 10. Workflow Implementasi

1. Baca sumber dan kode terkait.
2. Tentukan perubahan terkecil yang memenuhi kebutuhan.
3. Implementasikan modular.
4. Jalankan pemeriksaan relevan.
5. Periksa tampilan jika UI berubah.
6. Laporkan hasil dan keterbatasan.

Keputusan teknis rutin dapat dibuat mandiri.
Jangan memperluas fitur bisnis tanpa instruksi.

Jika satu bagian belum siap, lanjutkan bagian independen yang valid.
Jangan terus meminta data tambahan sebagai syarat memulai fondasi.

Jangan melatih model saat tugas hanya mengenai UI atau ETL.

---

## 11. Stack dan Struktur

Baseline:

- Python.
- Streamlit.
- Pandas.
- NumPy.
- Plotly.
- OpenPyXL.
- xlrd untuk XLS jika diperlukan.
- pytest.
- joblib jika artefak model memerlukannya.

Library model mengikuti artefak yang digunakan.

Jangan mengganti stack atau menambah framework frontend lain
tanpa instruksi.

Pemisahan:

| Lokasi | Tanggung jawab |
|---|---|
| app.py | Entry point dan navigasi |
| pages/ | Penyusunan UI |
| src/ | Layanan dan komponen |
| assets/ | Aset lokal |
| data/raw/ | Sumber asli |
| data/processed/ | Hasil ETL |
| data/snapshots/ | Hasil posisi yang memenuhi syarat |
| models/ | Model dan metadata |
| notebooks/ | Eksperimen |
| references/ | Referensi UI |
| docs/ | Dokumentasi teknis |
| tests/ | Pengujian |

Jangan membuat semua logika dalam app.py.
Jangan membuat modul kosong hanya untuk memenuhi struktur.

---

## 12. Authentication dan Otorisasi

Peran utama:

- executive.
- admin.

- Executive membuka halaman pimpinan.
- Admin mengelola data.
- Hak gabungan hanya jika diberikan secara eksplisit.
- Peran berasal dari akun, bukan pilihan login.
- Guard diterapkan pada halaman dan operasi.
- Logout membersihkan sesi sensitif.
- Jangan menyimpan password plaintext.
- Jangan menanam kredensial dalam repository.
- Tidak ada pendaftaran publik atau social login.

Mekanisme autentikasi mengikuti lingkungan deployment yang ditetapkan.

---

## 13. ETL dan Publikasi

### Extract

- Baca file dengan engine sesuai format.
- Simpan salinan asli.
- Catat metadata dan fingerprint.
- Jangan mengubah file raw.

### Transform

- Terapkan mapping eksplisit.
- Parse tipe dan satuan.
- Periksa kolom wajib per jenis sumber.
- Bedakan nol dan kosong.
- Validasi tanggal dan kategori.
- Bentuk kamus dan field turunan.
- Catat lineage serta pengecualian.

### Load

- Simpan versi dataset.
- Kaitkan versi aktif dengan versi kamus.
- Simpan hasil validasi.
- Publikasikan secara atomik.
- Cegah publikasi ganda.
- Pertahankan sumber sebelumnya jika gagal.

Perubahan file, sheet, mapping, atau metadata terkait membatalkan
validasi yang tidak lagi berlaku.

Publikasi aktif, historis, dan transaksi terpisah.
Tidak ada training otomatis saat upload.

Data tidak hanya disimpan dalam session_state.

---

## 14. Data Mart

Sebelum implementasi penyimpanan, dokumentasikan:

- engine;
- grain;
- tabel fakta;
- dimensi;
- kunci;
- relasi;
- versi;
- lineage;
- strategi publikasi;
- kebijakan backup.

Konsep grain:

- aktif: satu rekening per versi posisi;
- historis: satu record selesai per versi;
- transaksi: satu baris transaksi sumber;
- scoring: satu record, versi dataset, dan versi model.

Kamus marketing dan sektor dapat menjadi dimensi.
Tanggal posisi tidak diketahui jangan diubah menjadi tanggal fiktif.

Saldo bersifat posisi dan tidak dijumlahkan lintas waktu.
Hindari hubungan fakta yang menggandakan nilai.

Normalisasi relasional dan desain dimensional digunakan sesuai tujuan.
Jangan mengklaim data mart sudah selesai sebelum dibuat dan diuji.

---

## 15. KPI dan Pemantauan

Ambil dari file 1:

- nominal awal: jml_pinjaman;
- outstanding: saldo_nominatif;
- tunggakan pokok: tunggakan_pokok;
- kolektibilitas: kolektibilitas.

NPF:

SUM(outstanding kategori KL/D/M) / SUM(outstanding cakupan) × 100%.

Aturan:

- filter dan versi sama;
- tidak memakai tunggakan sebagai pembilang;
- tidak merata-ratakan rasio kelompok;
- tidak menjumlahkan tunggakan kembali ke outstanding;
- penyebut nol ditangani;
- unknown tidak dianggap Lancar;
- hasil parsial diberi konteks.

Acuan 5% tidak menjadi klaim kesehatan seluruh lembaga.

Perlu Ditinjau:

tunggakan_pokok > 0 ATAU kolektibilitas KL/D/M.

Urutan awal: tunggakan terbesar.
Tampilkan alasan.
Record muncul sekali meskipun memenuhi beberapa kondisi.

Tidak ada bobot gabungan atau kategori risiko arbitrer.

---

## 16. Model

Algoritma penelitian:

- Decision Tree.
- Random Forest.
- XGBoost.
- LightGBM.
- SVM.

Jangan mengganti label Decision Tree menjadi C4.5 tanpa dasar implementasi.

Target historis:

- 0: selesai sebelum/tepat jatuh tempo awal.
- 1: selesai setelah jatuh tempo awal.

Fitur final mengikuti artefak terverifikasi.
Jangan mengunci tiga fitur lama atau mengarang pemenang.

Periksa kesesuaian fitur pada file 1:

- makna;
- tipe;
- satuan;
- waktu ketersediaan;
- transformasi;
- jadwal awal versus jatuh tempo tercatat.

Fitur pascapenyelesaian tidak digunakan untuk prediksi sebelumnya.

Nomor rekening bukan fitur.
Transaksi tidak otomatis menjadi fitur historis.
Model 30 hari tidak dibangun tanpa data yang mendukung.

Loading model hanya melalui layanan terpusat.
Gunakan artefak tepercaya, bukan unggahan pickle/joblib bebas.

Jika model tidak siap, tampilkan status belum tersedia dan lanjutkan BI.

---

## 17. Evaluasi Model

Ikuti notebook dan artefak eksperimen sebenarnya.

- Jangan menganggap semua eksperimen memakai GridSearchCV dan F1.
- Preprocessing dipelajari pada training setiap fold.
- Seleksi fitur, parameter, dan threshold memakai training/OOF.
- Pisahkan OOF, testing, dan temporal.
- Laporkan penggunaan berulang untuk seleksi secara jujur.
- ROC-AUC menggunakan skor kontinu.
- Precision, recall, dan F1 untuk kelas 1.
- Jangan memilih metrik terbaik dari eksperimen berbeda menjadi satu baris.
- Jangan menjanjikan semua metrik mencapai 0,70.

Skor mentah tidak otomatis probabilitas terkalibrasi.
Skor kosong bukan nol atau risiko rendah.

Hasil scoring harus terikat ke versi record, dataset, dan model.

---

## 18. Simulasi

Rumus:

outstanding pokok / jumlah bulan pilihan.

- Jumlah bulan bilangan bulat positif.
- Outstanding harus valid.
- Tidak memasukkan margin, denda, dan biaya.
- Tunggakan tidak ditambahkan lagi.
- Pembayaran terakhir menyesuaikan pembulatan.
- Bulanan adalah asumsi simulasi.
- Jangan menyebut hasil sebagai angsuran total.

Simulasi tidak mengubah:

- sumber;
- NPF;
- kolektibilitas;
- daftar pemantauan;
- akad;
- skor model.

Tidak ada persetujuan restrukturisasi atau klaim risiko pasti menurun.

---

## 19. Tren

Tren posisi hanya jika tersedia:

- dua tanggal posisi berbeda yang valid;
- cakupan sebanding;
- definisi konsisten.

Jangan membentuk tren dari:

- tanggal unggah;
- pengulangan file yang sama;
- empat file kategori transaksi;
- dugaan posisi bulanan.

Transaksi dapat dianalisis sebagai transaksi setelah validasi,
bukan otomatis sebagai outstanding atau NPF bulanan.

---

## 20. Referensi dan UI

Lokasi:

- references/pimpinan/
- references/admin/
- references/login/

screen.png adalah acuan komposisi.
code.html adalah acuan styling.

- Pertahankan pasangan file.
- Jangan memilih versi berdasarkan suffix saja.
- Jangan memakai gambar terpotong sebagai referensi lengkap.
- Jangan mengganti aplikasi dengan HTML statis.
- Pusatkan tema, formatter, dan komponen.
- Gunakan grafik yang dihitung dari data.
- Jangan hardcode angka contoh.
- Jangan membuat tombol tanpa fungsi.

Tiga tab Model & Metodologi adalah satu halaman.
Tiga tahap admin adalah satu alur.
Detail bukan menu sidebar.

Gunakan istilah “referensi desain UI” pada dokumentasi proyek.

---

## 21. Keamanan Data

- Simpan rahasia di konfigurasi yang aman.
- Jangan commit data mentah, database, kredensial, atau keluaran sensitif.
- Periksa .gitignore sebelum memasukkan data proyek ke Git.
- Jangan menampilkan rekening asli pada halaman publik.
- Jangan memasukkan informasi pribadi ke log.
- Escape teks sumber sebelum HTML.
- Batasi ukuran dan tipe upload melalui konfigurasi.
- Jangan menjalankan makro atau konten aktif.
- Jangan menimpa perubahan pengguna yang tidak terkait.
- Jangan melakukan penghapusan destruktif untuk mengatasi error.

Cache menyertakan versi data, kamus, dan model.
Jangan menampilkan hasil cache dari sumber lama sebagai hasil versi baru.

---

## 22. Pengujian

Prioritaskan:

- role guard dan akses langsung;
- parsing rekening tanpa kerusakan identitas;
- keunikan rekening aktif;
- konflik kode pada kamus;
- join kamus tanpa pertambahan record;
- kesamaan total sebelum/sesudah pengayaan;
- parsing nominal dan tanggal;
- unknown dan missing;
- KPI dan penyebut nol;
- filter konsisten;
- pemisahan fakta aktif dan transaksi;
- publikasi atomik dan klik berulang;
- sumber sebelumnya saat kegagalan;
- model tidak tersedia;
- fitur model tidak valid;
- simulasi dan pembulatan;
- larangan tren tanpa data posisi.

Untuk UI:

- periksa viewport target;
- periksa overflow;
- periksa teks terpotong;
- periksa tab, filter, kembali, dan detail;
- periksa fokus keyboard;
- bandingkan dengan referensi.

Jangan menulis pengujian yang hanya meniru implementasi.
Jangan mengklaim lulus tanpa menjalankannya.

---

## 23. Dokumentasi Teknis

Dokumentasikan sesuai kebutuhan:

- docs/data_mapping.md
- docs/kpi_definitions.md
- docs/data_mart.md
- docs/etl.md
- docs/data_quality.md
- docs/model_integration.md
- docs/testing.md

Dokumen dapat dibuat bertahap.
Jangan membuat klaim implementasi selesai pada dokumen rancangan.

Nama file dokumentasi boleh mengikuti struktur existing yang setara.
Hindari duplikasi dokumen dengan aturan berbeda.

---

## 24. Urutan Kerja

1. Selaraskan dokumen dan sumber.
2. Pemetaan KPI serta kolom.
3. Rancangan data mart.
4. Fondasi autentikasi, navigasi, tema, dan penyimpanan.
5. ETL, validasi, publikasi, dan riwayat.
6. KPI dan Beranda.
7. Halaman aktif lainnya.
8. Historis, simulasi, dan metodologi.
9. Integrasi model/transaksi jika memenuhi syarat.
10. Rekonsiliasi, pemeriksaan visual, dan UAT.

Jangan menjadikan kesiapan model atau transaksi sebagai penghalang BI.

---

## 25. Definition of Done

Tugas selesai jika:

- kebutuhan yang diotorisasi terpenuhi;
- sumber dan aturan data sesuai;
- hak akses terjaga;
- pengujian relevan dilakukan;
- perubahan visual diperiksa jika memungkinkan;
- dokumentasi terkait diperbarui;
- keterbatasan dinyatakan.

Laporan akhir:

1. Perubahan utama.
2. File yang berubah.
3. Pemeriksaan yang dijalankan dan hasilnya.
4. Keterbatasan yang tersisa.

Jangan menyamakan kode tertulis dengan fitur terverifikasi.

---

## 26. Prinsip Akhir

Jangan mengarang:

- tanggal posisi;
- makna kode;
- hubungan historis-transaksi;
- identitas nasabah;
- hasil model;
- hasil UAT;
- aturan resmi BMT;
- kelengkapan transaksi;
- penyebab perbedaan antar-ekspor.

Gunakan keputusan yang sudah jelas untuk terus bekerja.
Batasi hanya fungsi yang memerlukan informasi belum tersedia.

Pertahankan pemisahan kondisi aktual, analisis historis, skor model,
simulasi, dan keputusan manusia.