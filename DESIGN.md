# DESIGN.md
# Spesifikasi UI/UX — BI BMT Lubuk Malako

- Versi: 5.1
- Tanggal pembaruan: 30 Oktober 2026
- Platform: Streamlit
- Pengguna: Pimpinan dan Admin
- Fokus: Business Intelligence
- Status login: Desain yang disetujui dipertahankan; polish workspace tidak berlaku pada login

---

## 1. Tujuan

**Admin — Riwayat Unggahan, 31 Oktober 2026:** marker `admin_history_redesign`
memakai shell putih–teal bersama Unggah & Validasi di
`assets/css/admin_modern_shell.css`. Panel sumber ringkas, toolbar terpadu,
ringkasan seluruh hasil dan tabel menjadi fokus; waktu unggah/publikasi/posisi
dibedakan. Modal native medium menampilkan catatan tersimpan secara lazy,
tanpa kalkulasi/ETL baru. Transisi ringan hanya panel/dialog, reduced-motion
dipertahankan. Login dan pimpinan tidak berubah. Lihat
[docs/ADMIN_HISTORY.md](docs/ADMIN_HISTORY.md).

**Admin — Unggah & Validasi, 31 Oktober 2026:** marker `admin_upload_redesign`
mengaktifkan kanvas putih, sidebar abu-abu 224 px, Inter lokal dan aksen teal
khusus alur ini. Penanda tahap berupa status noninteraktif dengan prasyarat,
bukan tab yang melewati pemeriksaan. Metadata empat kolom hanya jika ruang
konten minimal 900 px; selebihnya dua kolom. Formulir native, warning/blocking,
pemuatan eksplisit dan konfirmasi publikasi dipertahankan. Animasi masuk panel
260 ms tanpa controller tambahan; reduced-motion menonaktifkannya. Login,
Riwayat Unggahan dan halaman pimpinan tidak dimigrasikan oleh perubahan ini.
Lihat [docs/ADMIN_UPLOAD.md](docs/ADMIN_UPLOAD.md).

**Pilot Beranda, 29 Oktober 2026:** PNG terbaru pengguna menjadi acuan utama
khusus Beranda Pimpinan: sidebar abu-abu ramping, kanvas putih, aksen teal,
grafik kategori dominan dengan panel komposisi, KPI ringkas, dan tabel bersih.
Implementasi terisolasi pada marker `home_redesign`; halaman lain/admin/login
tetap menggunakan desain yang disetujui sebelumnya sampai tinjauan pengguna.
Rumus/status data tidak berubah. Arah, konflik DOCX, dan bukti verifikasi
dicatat di [docs/HOME_REDESIGN.md](docs/HOME_REDESIGN.md).

**Kualitas Portofolio, 29 Oktober 2026:** arahan visual Beranda diterapkan
khusus halaman ini melalui marker `quality_redesign`: NPF dengan konteks
pembilang/penyebut, donut jumlah/outstanding, batang horizontal tunggakan,
dan tabel lengkap. Warna kategori tetap; tidak ada zona sehat/aman atau tren.
Shell opt-in digunakan bersama tanpa mengubah geometri Beranda; halaman lain
dan login tetap dipertahankan. Lihat [docs/PORTFOLIO_QUALITY.md](docs/PORTFOLIO_QUALITY.md).

**Pemantauan & Prioritas, 29 Oktober 2026:** marker `monitor_redesign` memakai
shell/header yang sama, dengan komposisi berfokus tabel. Toolbar pencarian/
filter/sort, ringkasan cakupan satu baris dan pagination ringkas; detail tetap
dialog native baca-saja. Tidak menambah grafik, skor atau aturan prioritas.
Nilai lengkap, tanggal unknown/anomali dan konteks filter dipertahankan.
Lihat [docs/MONITORING_REDESIGN.md](docs/MONITORING_REDESIGN.md).

**Konsentrasi Portofolio, 30 Oktober 2026:** marker `concentration_redesign`
memakai shell/header modern yang sama. Ringkasan cakupan ringkas, treemap
dominan dengan luas proporsional, legenda untuk bidang kecil/nol, dan tabel
nominal lengkap. Geometri Decimal serta rumus layanan tetap; perubahan
metrik/pengelompokan memakai fade 420 ms, tanpa interpolasi identitas bidang.
Sorotan lokal tidak mengubah cakupan atau memutar ulang animasi.
Lihat [docs/CONCENTRATION_REDESIGN.md](docs/CONCENTRATION_REDESIGN.md).

**Portofolio Marketing, 30 Oktober 2026:** marker `marketing_redesign` memakai
shell modern yang sama, dengan ringkasan ringkas, dot plot NPF / batang
tunggakan bergantian, dan tabel nominal lengkap. Garis referensi adalah NPF
gabungan cakupan dari total nominal, bukan target atau penilaian pegawai.
Tooltip mencantumkan pembilang/penyebut serta jumlah kontrak. Transisi lokal
memakai controller yang sama; halaman lain/login tetap dipertahankan.
Lihat [docs/MARKETING_REDESIGN.md](docs/MARKETING_REDESIGN.md).

**Analisis Historis, 30 Oktober 2026:** marker `historical_redesign` memakai
shell modern dengan ringkasan layak/tepat waktu/terlambat/dikecualikan, batang
bertumpuk 100% menurut kelompok durasi proyek, dan tabel rincian. Penyebut
setiap batang adalah kontrak layak kelompok tersebut; kelompok kosong tidak
memiliki persentase atau segmen palsu. Definisi tanggal, batas durasi/nominal,
filter dan laporan kualitas tetap. Produksi tanpa publikasi historis tetap
menampilkan belum tersedia. Lihat [docs/HISTORICAL_REDESIGN.md](docs/HISTORICAL_REDESIGN.md).

Desain membantu pengguna membaca kondisi pembiayaan, menemukan record
untuk ditinjau, dan memahami hasil analisis.

Business Intelligence menjadi fokus utama.
Skor model bersifat pendukung.
Simulasi bersifat ilustratif.

Desain harus membedakan:

- kondisi dalam laporan;
- hasil analisis historis;
- skor model;
- simulasi;
- data ilustrasi.

Tidak ada klaim prediksi pasti, EWS otomatis, atau pembaruan real-time.

---

## 2. Acuan Desain

Urutan acuan:

1. Instruksi terbaru pengguna.
2. PRD.md untuk fungsi dan aturan bisnis.
3. DESIGN.md untuk visual dan interaksi.
4. screen.png terpilih.
5. code.html sebagai referensi visual.
6. Kode lama yang masih sesuai.

DESIGN.md di folder referensi merupakan panduan visual tambahan.
Jangan menimpanya ke dokumen utama secara langsung.

Angka dan nama pada gambar bukan data operasional.
HTML referensi bukan aplikasi utama.

---

## 3. Lokasi Referensi

Referensi:

- references/pimpinan/
- references/admin/
- references/login/

Setiap folder halaman menyimpan screen.png dan code.html.

### Pimpinan

| Folder | Tampilan |
|---|---|
| beranda | Beranda |
| kualitas_portofolio | Kualitas Portofolio |
| pemantauan_prioritas | Pemantauan & Prioritas |
| detail_pembiayaan | Detail Pembiayaan |
| konsentrasi_portofolio | Konsentrasi Portofolio |
| portofolio_marketing | Portofolio Marketing |
| analisis_historis | Analisis Historis |
| simulasi_jadwal | Simulasi Jadwal |
| riwayat_tren | Riwayat & Tren |
| model_metodologi_penggunaan | Tab Penggunaan Skor |
| model_metodologi_evaluasi | Tab Evaluasi Model |
| model_metodologi_data_definisi | Tab Data & Definisi |

### Admin

| Folder | Tampilan |
|---|---|
| unggah_file | Tahap Unggah File |
| periksa_data | Tahap Periksa Data |
| terbitkan | Tahap Terbitkan |
| riwayat_unggahan | Riwayat Unggahan |

Tiga tampilan model menjadi satu halaman bertab.
Tiga tahap admin menjadi satu alur.

Nama folder yang berbeda dapat dipetakan berdasarkan isi.
Jangan rename tanpa memperbarui referensi path.

---

## 4. Prinsip Visual

- Setiap halaman memiliki pertanyaan keputusan.
- Satu tabel atau visual menjadi fokus utama.
- Ringkasan mendukung tujuan halaman.
- Jangan mengulang tiga KPI yang sama pada semua halaman.
- Gunakan ruang kosong untuk memisahkan topik.
- Hindari terlalu banyak kartu dan kotak berlapis.
- Layout boleh bervariasi, sistem visual tetap konsisten.
- Grafik harus menjelaskan data.
- Nilai tidak tersedia tidak diganti nol.

Urutan umum:

1. Judul, sumber, dan filter.
2. Ringkasan relevan.
3. Tabel atau grafik utama.
4. Detail pendukung.
5. Catatan interpretasi.

---

## 5. Identitas

Nama produk:

BI BMT Lubuk Malako

Konteks ruang kerja:

- Pimpinan / Eksekutif.
- Admin / Pengelolaan Data.

Gunakan Bahasa Indonesia.

Gunakan logo resmi yang disediakan.
Pertahankan rasio logo.
Jika logo belum tersedia atau rusak, gunakan nama produk sebagai teks.

Jangan membuat logo pengganti yang diklaim resmi.

---

## 6. Design Tokens

### Warna

| Token | Nilai |
|---|---|
| canvas | #F5F7F5 |
| surface | #FFFFFF |
| surface_soft | #F8FAF8 |
| border | #DFE6DF |
| text_primary | #18241C |
| text_secondary | #526157 |
| primary | #1F4E24 |
| primary_hover | #153E20 |
| primary_soft | #F0FDF4 |
| chart_teal | #0F766E |
| info | #2563EB |
| info_soft | #EFF6FF |
| warning | #B45309 |
| warning_soft | #FFFBEB |
| danger | #DC2626 |
| danger_soft | #FEF2F2 |

Kolektibilitas:

- Lancar: hijau.
- Kurang Lancar: amber.
- Diragukan: oranye.
- Macet: merah.
- Tidak diketahui: abu-abu dan label.

Status tidak mengandalkan warna saja.

### Tipografi

- Heading, body, tabel: Inter lokal yang sudah disepakati.
- Fallback: Segoe UI, Arial, sans-serif.

| Elemen | Ukuran |
|---|---|
| Judul halaman | 24–28 px; workspace umumnya 26 px |
| Judul bagian | 16–18 px |
| Nilai KPI | 28–40 px sesuai fokus halaman |
| Body dan tabel | 12–14 px; ukuran existing dipertahankan |
| Label | 12–14 px |
| Caption | 11–12 px |

Gunakan angka tabular pada tabel.
Jangan mengecilkan teks utama agar semua konten muat satu layar.

### Jarak dan Bentuk

- Skala: 4, 8, 12, 16, 24, 32, 40 px.
- Padding halaman: 24–32 px.
- Jarak bagian: 24 px.
- Jarak komponen: 16–24 px.
- Padding panel: 20–24 px.
- Radius tombol/input: 8–10 px.
- Radius panel: 12–16 px.
- Panel statis memakai border tipis tanpa shadow; shadow untuk modal/dropdown.

Polish workspace 28 Oktober 2026 menggunakan token bersama di
`assets/css/workspace.css`, dimuat melalui `src/ui/shared/design.py`.
Radius panel 12 px; kontrol 8 px. Hijau solid menandai fokus utama, bukan
gradasi dekoratif. Ikon KPI tidak memakai kotak warna; ikon navigasi/tindakan
tetap tersedia. Warna kolektibilitas/status, aturan angka, serta animasi tetap.
Caption workspace tidak memakai opacity 0,6 agar penjelasan data tetap terbaca.
Login mempunyai styling terpisah yang tidak diubah. Rincian implementasi dan
bukti verifikasi: `docs/UI_POLISH.md`.

---

## 7. Layout dan Navigasi

Gunakan layout Streamlit lebar.

- Sidebar sekitar 240–260 px.
- Konten mengikuti lebar layar.
- Halaman panjang memakai scroll vertikal.
- Tabel lebar memakai scroll lokal.
- Tidak ada overflow horizontal seluruh halaman.

Viewport pemeriksaan:

- 1366 × 768.
- 1440 × 900.
- 1920 × 1080.

### Pimpinan

1. Beranda.
2. Kualitas Portofolio.
3. Pemantauan & Prioritas.
4. Konsentrasi Portofolio.
5. Portofolio Marketing.
6. Analisis Historis.
7. Simulasi Jadwal.
8. Riwayat & Tren.
9. Model & Metodologi.

Detail bukan menu sidebar.
Saat detail dibuka, Pemantauan & Prioritas tetap aktif.

### Admin

1. Unggah & Validasi Data.
2. Riwayat Unggahan.

Perpindahan ruang kerja hanya untuk akun dengan hak yang sesuai.

Elemen bersama:

- logo/nama produk;
- identitas akun dan peran;
- menu aktif;
- tombol keluar;
- breadcrumb pada halaman turunan.

Jangan menambahkan tombol tanpa fungsi.

---

## 8. Penyajian Sumber dan Tanggal

Sumber yang berlaku:

| Sumber | Tampilan yang didukung |
|---|---|
| File 1 | Dashboard aktif, detail, simulasi |
| SQLRESULT | Analisis historis dan dasar model |
| SQLRESULT1 | Nama marketing/sektor dari kamus |
| L, KL, D, M | Transaksi pendukung yang memenuhi syarat |
| SQLRESULT2 | Arsip opsional, bukan sumber dashboard |

Header atau panel informasi menampilkan:

- nama laporan;
- versi data;
- tanggal posisi jika diketahui;
- waktu unggah secara terpisah;
- cakupan;
- keterbatasan penting.

Agustus 2025–Juli 2026 merupakan periode permintaan tambahan.
Jangan menampilkannya sebagai tanggal posisi tunggal.

Tanggal posisi belum diketahui ditulis:

“Tanggal posisi belum dikonfirmasi.”

Tanggal unggah tidak digunakan sebagai tanggal posisi.
Tanggal realisasi tidak membuktikan periode snapshot.

Jangan melabeli seluruh data aktif sebagai kontrak tiga tahun terakhir
karena sumber memuat kontrak yang lebih lama.

Dashboard berubah setelah penerbitan berhasil, bukan secara real-time.

---

## 9. Identitas Pembiayaan

File aktif memiliki no_rekening.
Sistem menggunakan ID internal untuk navigasi dan relasi.

Tampilan dapat menggunakan:

- Kode Pembiayaan pada daftar;
- nomor rekening pada detail sesuai hak akses;
- nomor rekening tersamarkan untuk demonstrasi publik.

Jangan menyebut kode tampilan sebagai identitas nasabah.

Pencarian rekening tersedia hanya pada ruang kerja yang berwenang.
Nomor rekening tidak tampil pada login atau contoh publik.

Historis anonim tetap menggunakan kode record internal.
Jangan menampilkan hubungan historis-transaksi yang tidak tersedia.

---

## 10. Format dan KPI

Format:

- Rp 842,5 juta.
- Rp 1,25 miliar.
- Rp 12.500.000.
- 6,85%.
- Metrik model: 0.6851.
- Tanggal: 21 Okt 2026.
- Aktivitas: 21 Okt 2026, 14.00 WIB.
- Kosong: “—” atau “Belum tersedia”.

Jangan memakai “M” untuk nominal.

KPI mengikuti PRD dan layanan perhitungan bersama.

- Outstanding dan tunggakan berasal dari file 1.
- Nama marketing/sektor berasal dari kamus yang tervalidasi.
- NPF memakai outstanding KL/D/M, bukan tunggakan.
- Rasio gabungan dihitung dari nominal gabungan.
- Nilai tidak diketahui tidak menjadi nol atau Lancar.
- Acuan 5% diberi label acuan analisis.

Label jumlah:

“Rekening Pembiayaan Aktif”.

Label “Kontrak Aktif” dapat digunakan bila hubungan satu rekening
dengan satu kontrak telah ditetapkan pada kamus data.

---

## 11. Komponen dan Grafik

Komponen bersama:

- sidebar;
- page header;
- konteks sumber;
- filter bar;
- metric summary;
- tabel;
- badge;
- panel catatan;
- tabs;
- accordion;
- stepper;
- empty/error/loading state.

Grafik:

- dibangun dari data;
- sumbu dan satuan jelas;
- batang dimulai dari nol;
- luas treemap proporsional;
- titik berada pada nilai sebenarnya;
- grafik garis untuk urutan waktu yang valid;
- tooltip memberi nilai rinci;
- tidak menggunakan gambar grafik sebagai visual operasional.

Interaksi sorotan dan filter harus dibedakan.
Sorotan tidak mengubah total cakupan.

---

## 12. Beranda

Pertanyaan:

“Apa kondisi umum portofolio dan pembiayaan mana yang perlu ditinjau?”

Susunan:

1. Header dan konteks sumber.
2. Filter marketing dan sektor.
3. Tiga ringkasan:
   - Total Outstanding.
   - Tunggakan Pokok.
   - Rasio NPF.
4. Jumlah rekening pembiayaan sebagai konteks.
5. Komposisi kolektibilitas.
6. Tabel singkat pembiayaan untuk ditinjau.
7. Catatan singkat skor pendukung.

Komposisi dapat beralih antara jumlah dan outstanding.

Daftar awal diurutkan berdasarkan tunggakan terbesar.
Sediakan akses ke daftar lengkap dan detail.

Tidak ada tren buatan atau jumlah kategori risiko model yang belum valid.

---

## 13. Kualitas Portofolio

Pertanyaan:

“Bagaimana kualitas pembiayaan menurut jumlah dan nominal?”

Susunan:

- header dan filter;
- panel NPF dengan pembilang dan penyebut;
- dua 100% stacked bar:
  - jumlah rekening pembiayaan;
  - outstanding;
- tabel rincian kolektibilitas;
- ringkasan faktual.

Tabel:

- Kolektibilitas.
- Jumlah.
- Outstanding.
- Tunggakan Pokok.
- Lihat Pembiayaan.

Klik kategori membuka daftar terfilter.

Kategori memakai nilai file aktif.
Jangan mengubah kategori berdasarkan aturan hari yang diasumsikan.

---

## 14. Pemantauan & Prioritas

Fokus utama adalah tabel.

Pilihan:

- Perlu Ditinjau.
- Semua Pembiayaan.

Perlu Ditinjau menggunakan:

tunggakan pokok positif ATAU kategori KL/D/M.

Tampilkan aturan sebagai penyaringan prototipe.

Kolom:

- Kode Pembiayaan.
- Marketing.
- Kolektibilitas.
- Outstanding.
- Tunggakan Pokok.
- Jatuh Tempo Tercatat.
- Alasan Ditinjau.
- Skor Model, opsional.
- Detail.

Urutan awal: tunggakan terbesar.

Sediakan filter marketing, sektor, kolektibilitas, dan tunggakan.
Sediakan pencarian identitas sesuai hak akses.

Satu record muncul sekali meskipun memiliki beberapa alasan.
Skor kosong bukan risiko rendah.

Tidak ada penugasan otomatis, log kunjungan palsu, atau bobot prioritas
yang dibuat hanya untuk mengisi desain.

---

## 15. Detail Pembiayaan

Susunan:

1. Kembali ke daftar.
2. Identitas record dan kolektibilitas.
3. Outstanding dan tunggakan.
4. Marketing, sektor, dan alasan ditinjau.
5. Informasi kontrak.
6. Konteks sumber.
7. Accordion skor dan metadata.
8. Buka Simulasi Jadwal.

Informasi kontrak:

- nominal awal;
- realisasi;
- tenor tercatat;
- satuan jika valid;
- jatuh tempo tercatat;
- atribut yang relevan.

Jangan menampilkan angsuranke sebagai “angsuran ke-...” sebelum
anomali dan maknanya diselesaikan.

Riwayat transaksi hanya ditampilkan jika pemetaan sudah valid.
Jika belum, jangan membuat tabel atau status pembayaran buatan.

Tombol kembali mempertahankan filter dan konteks versi.

---

## 16. Konsentrasi Portofolio

Pertanyaan:

“Kelompok mana yang menampung pembiayaan terbesar?”

Pilihan:

- Sektor.
- Nominal Pembiayaan Awal.
- Durasi Kontrak.

Susunan:

- pilihan kelompok dan filter;
- ringkasan kelompok terbesar;
- treemap utama;
- tabel konsentrasi dan kualitas;
- catatan interpretasi.

Pilihan ukuran treemap:

- Outstanding.
- Jumlah Pembiayaan.

Tabel:

- Kelompok.
- Jumlah.
- Outstanding.
- Porsi Outstanding.
- Tunggakan Pokok.
- Outstanding KL/D/M.
- NPF.
- Lihat Pembiayaan.

Batas kelompok eksplisit.
Kategori belum terklasifikasi tetap terlihat.
Konsentrasi besar tidak otomatis berarti risiko tinggi.

---

## 17. Portofolio Marketing

Pertanyaan:

“Portofolio marketing mana yang memerlukan peninjauan?”

Grafik:

- NPF: dot plot horizontal.
- Tunggakan pokok: batang horizontal.

Garis pembanding dot plot menggunakan NPF gabungan cakupan filter.

Tabel:

- Marketing.
- Jumlah Pembiayaan.
- Outstanding.
- Tunggakan Pokok.
- Outstanding KL/D/M.
- NPF.
- Lihat Pembiayaan.

Nama berasal dari kamus kode marketing.
Kode yang belum terpetakan ditampilkan dengan label yang jelas.

Jangan menggunakan medali, terbaik/terburuk, atau kesimpulan
kinerja personal berdasarkan rasio saja.

---

## 18. Analisis Historis

Sumber: SQLRESULT.

Filter:

- tahun realisasi;
- nominal;
- durasi kontrak yang valid.

Susunan:

1. Jumlah dianalisis, tepat waktu, terlambat.
2. Batang bertumpuk 100% tepat waktu/terlambat per kelompok durasi kontrak.
3. Tabel pola penyelesaian.
4. Accordion definisi dan kualitas data.

Kelompok hari terlambat pada layanan (bukan kelompok batang 100% durasi kontrak):

- 1–7.
- 8–30.
- 31–90.
- Lebih dari 90.

Record tepat waktu tidak masuk kelompok 1–7.
Tanggal tidak valid dilaporkan terpisah.

Pengecualian model tidak otomatis diterapkan ke seluruh analisis BI.
Tingkat keterlambatan historis bukan probabilitas setiap rekening aktif.

---

## 19. Simulasi Jadwal

Revisi 30 Oktober 2026: Simulasi memakai shell putih/teal dan Inter lokal seperti
halaman terbaru. Alur pilih kontrak → skenario → Hitung → hasil/alternatif/jadwal
dibuat ringkas; form dan hasil ditumpuk ketika ruang konten menyempit. Grafik
“Sisa Pokok dalam Skenario” bertangga dari saldo sebelum pembayaran pertama
ke saldo setelah setiap pembayaran, bersumber langsung dari jadwal layanan.
Sumbu adalah urutan peristiwa, bukan tren harian/transaksi aktual; tanggal dan
nominal tepat ada di tooltip serta tabel. Tanpa hasil valid, grafik tidak tampil.
Efek hasil/reveal ringan memakai controller yang sama dan reduced-motion;
tidak ada animasi berantai per baris. Lihat docs/SIMULATION_REDESIGN.md.

Susunan:

- pilih pembiayaan;
- outstanding yang digunakan;
- input jumlah bulan;
- estimasi pokok per bulan;
- perbandingan skenario;
- rincian pembayaran;
- asumsi dan batasan.

Rumus awal:

outstanding pokok / jumlah bulan simulasi.

Ketentuan tampilan:

- sebut “Estimasi Pokok per Bulan”;
- tidak menyebutnya angsuran total;
- tampilkan bahwa margin, denda, dan biaya belum termasuk;
- pembayaran terakhir menyesuaikan pembulatan;
- pilihan bulan bukan kebijakan persetujuan BMT.

Pesan:

“Hasil merupakan simulasi pembayaran pokok, bukan persetujuan
penjadwalan kembali.”

Simulasi tidak mengubah NPF, kolektibilitas, sumber data,
daftar pemantauan, atau skor model.

---

## 20. Riwayat & Tren

Revisi 31 Oktober 2026: marker `history_redesign` mengikuti shell putih–teal
dan sidebar Inter terbaru. Urutan: ringkasan sumber dashboard → tabel laporan
terpublikasi → keadaan tren belum tersedia yang ringkas → detail/prasyarat dalam
expander. Nama laporan, tanggal posisi/status, unggah dan publikasi dipisahkan;
metadata kosong tidak ditebak. Detail/pembentukan dataframe hanya saat dibuka.
Pemilih periode/metrik tanpa fungsi dan panel grafik kosong tinggi dilepas.
Tidak ada grafik atau angka perubahan sampai kesiapan data dan mesin perbandingan
terverifikasi. Riwayat kandidat/unggah tetap terpisah dari laporan posisi.
Lihat docs/HISTORY_TRENDS.md untuk hasil pemeriksaan dan batasan.

Tren posisi memerlukan dua posisi berbeda yang valid dan sebanding.

Jika belum tersedia:

- tampilkan laporan yang tersedia;
- jelaskan prasyarat;
- nonaktifkan perbandingan;
- jangan menampilkan grafik contoh sebagai data aktual.

Jika tersedia:

- satu metrik aktif;
- grafik garis;
- tabel ringkasan posisi;
- catatan perubahan cakupan.

Empat file transaksi bukan empat posisi bulanan.
Grafik transaksi, jika dikembangkan, harus diberi nama sesuai transaksi
dan tidak menggantikan grafik outstanding/NPF.

---

## 21. Model & Metodologi

Redesign 31 Oktober 2026: marker `methodology_redesign` memakai shell putih–teal
dan Inter lokal terbaru. Tiga tab/key yang ada dipertahankan, dengan panduan BI
ringkas pada awal, tabel definisi yang dapat dicari, penjelasan sumber/tanggal,
dan status model terpisah dari integrasi. Rincian teknis memakai expander lazy;
tidak menampilkan path kandidat artefak. Unduhan berisi panduan untuk pimpinan.
Metrik yang belum terverifikasi ditampilkan —, tanpa angka contoh/pemenang atau
animasi angka. Kemunculan bagian ringan memakai controller yang sudah ada.
Lihat docs/MODEL_METHODOLOGY.md untuk sumber bukti, konflik status lama dan tes.

Tiga tab:

### Penggunaan Skor

- Target.
- Arti skor.
- Status dan versi model.
- Batas penggunaan.
- Cara meninjau skor bersama kondisi aktual.

### Evaluasi Model

Algoritma:

- Decision Tree.
- Random Forest.
- XGBoost.
- LightGBM.
- SVM.

Metrik:

- Accuracy.
- Precision.
- Recall.
- F1-score.
- ROC-AUC.

Precision, recall, dan F1 untuk kelas terlambat.

Pisahkan OOF, testing, dan temporal.
Tampilkan paket fitur, tuning, threshold, dan konteks eksperimen.
Gunakan artefak aktual, bukan angka desain.

### Data & Definisi

- Peran file 1, SQLRESULT, SQLRESULT1, dan transaksi.
- Rumus KPI.
- Unit data.
- Status tanggal posisi.
- Ringkasan ETL.
- Batas pemanfaatan data.

Tidak ada tombol training, deploy, atau pilih pemenang.

---

## 22. Admin: Unggah & Validasi Data

Satu alur dengan tiga tahap.

### Unggah File

- Jenis sumber.
- Nama laporan.
- File dan sheet.
- Metadata ekspor.
- Tanggal posisi jika relevan atau belum diketahui.
- Periode/cakupan.

Jenis sumber dibedakan sesuai PRD.
Tidak ada menu khusus SQLRESULT2.

### Periksa Data

- Ringkasan file.
- Jumlah baris.
- Pemetaan.
- Temuan penghambat.
- Catatan.
- Pratinjau.
- Fungsi yang dapat digunakan dan dibatasi.

Untuk aktif/transaksi:

- validasi rekening;
- tampilkan cakupan hubungan jika diperiksa.

Untuk kamus:

- pasangan kode–nama;
- konflik;
- kode yang belum terpetakan.

Untuk historis:

- tanggal selesai dan jatuh tempo;
- anomali serta kelayakan analisis.

Tidak ada jumlah kolom wajib fiktif atau klaim standar yang belum diterapkan.

### Terbitkan

- Sumber sebelum penerbitan.
- Sumber sesudah penerbitan.
- Versi kamus terkait.
- Temuan dan dampak.
- Tombol konfirmasi akhir.

Tidak perlu konfirmasi berulang.
Kegagalan mempertahankan versi sebelumnya.
Publikasi sumber pendukung tidak otomatis mengganti sumber aktif.

---

## 23. Riwayat Unggahan

Tampilkan:

- file/laporan;
- jenis sumber;
- waktu unggah;
- tanggal posisi atau periode;
- status proses;
- penggunaan;
- detail.

Status penggunaan dapat berupa:

- Belum digunakan.
- Sumber dashboard.
- Sumber pendukung.
- Versi sebelumnya.

Tampilkan versi sumber dan hubungan kamus jika relevan.
Jangan mengarang riwayat aktivitas.

---

## 24. Login

- Logo atau nama produk.
- Nama pengguna.
- Kata sandi.
- Kontrol tampilkan kata sandi.
- Tombol Masuk.
- Petunjuk pengelola akun.

Tidak ada role selector, sign-up publik, atau login sosial.

Komposisi login yang diimplementasikan (23 Oktober 2026):

- form di kiri;
- panel hijau gelap di kanan;
- pratinjau grafik ilustratif;
- tipografi konsisten.

Bingkai desktop memakai margin 20 px, sudut membulat, dua panel hampir
seimbang, dan form native selebar 380 px. Logo BMT berada di kiri atas,
form di tengah, footer kecil di bawah. Panel kanan memuat tepat tiga kartu
bertingkat: komposisi jumlah kontrak/outstanding, treemap sektor, serta durasi
keterlambatan penyelesaian. Grafik HTML/CSS bersifat dekorasi statis, tanpa
nominal/persentase/data kontrak, berlabel “Ilustrasi tampilan analitik”.
Pada lebar layar maksimal 980 px, panel ilustrasi disembunyikan.

Judul form: “Masuk ke BI BMT”. Judul panel kanan:
“Informasi pembiayaan dalam satu pandangan.” Status loading/gagal memiliki
ruang tetap agar posisi form stabil. CSS hanya aktif dalam lingkup login;
widget, session lifecycle, dan autentikasi tetap mengikuti layanan existing.
Referensi desain UI dan hasil browser tercatat pada docs/AUTHENTICATION.md.

Desain login dapat disempurnakan saat coding.
Visual sebelum login tidak memuat data operasional atau rekening asli.

---

## 25. Interaksi dan Status

- Filter memengaruhi komponen dalam cakupan yang sama.
- Reset Filter tersedia.
- Tautan membawa filter yang relevan.
- Detail dan simulasi membawa ID serta versi dataset.
- Pergantian sumber tidak mengarahkan record lama ke baris baru.
- Tombol memiliki fokus, loading, dan disabled yang jelas.

Status minimum:

| Kondisi | Pesan |
|---|---|
| Belum ada publikasi | Data dashboard belum tersedia |
| Filter kosong | Tidak ada pembiayaan sesuai filter |
| Model tidak tersedia | Skor model belum tersedia |
| Tanggal belum diketahui | Tanggal posisi belum dikonfirmasi |
| Kamus tidak lengkap | Sebagian kode belum memiliki deskripsi |
| Transaksi tidak ditemukan | Tidak ditemukan pada data transaksi yang tersedia |
| Tren tidak siap | Data posisi antarperiode belum tersedia |
| Publikasi gagal | Sumber sebelumnya tetap digunakan |

Tidak ditemukan transaksi bukan berarti tidak pernah membayar.

Jangan tampilkan traceback kepada pengguna.
Loading tidak memakai persentase palsu.

---

## 26. Aksesibilitas dan Implementasi

- Keyboard dapat digunakan.
- Fokus terlihat.
- Input mempunyai label.
- Warna disertai teks.
- Grafik mempunyai judul dan satuan.
- Animasi singkat dan menghormati reduced motion.
- Pada layar sempit, panel dapat ditumpuk dan sidebar diciutkan.
- Tabel memakai scroll lokal.

Gunakan komponen Streamlit dan Plotly.
Pusatkan CSS, warna, formatter, dan komponen.
HTML khusus digunakan terbatas.
Jangan mengganti seluruh aplikasi dengan HTML statis.

---

## 27. Kriteria Selesai

- Tampilan sesuai tujuan dan referensi terpilih.
- Navigasi dan role guard berfungsi.
- Angka berasal dari sumber yang ditetapkan.
- Filter dan versi konsisten.
- Grafik mempunyai skala yang benar.
- Kamus tidak menggandakan data.
- Data contoh terpisah.
- Status kosong, gagal, dan loading tersedia.
- Simulasi tidak mengubah kondisi aktual.
- Tidak ada tombol tanpa fungsi.
- Tampilan diperiksa pada viewport target.
- Perhitungan penting diuji.
- Keterbatasan data terlihat tanpa memenuhi halaman dengan teks teknis.


### Revisi login penuh viewport ? 23 Oktober 2026

Instruksi terbaru menggantikan bingkai login sebelumnya: bidang putih dan
hijau langsung berdampingan, tanpa margin luar, border, bayangan, radius
pembungkus, atau celah internal. Padding hanya di dalam panel. Logo/nama,
judul, field native, tombol, dan tiga grafik dipertahankan; deskripsi, slogan,
label ilustrasi permanen, bantuan akun, serta footer dilepas. Status loading
dan galat tetap tersedia. Komposisi kartu dipusatkan vertikal.

Treemap ilustratif lokal memakai bobot 59,35; 35,61; 2,97; 2,08. Total bobot
100,01 akibat pembulatan sumber instruksi; luas dinormalisasi terhadap total
tersebut, sedangkan label mempertahankan persentase yang diminta. Label Jasa
dan Lainnya berada di luar bidang kecil. Tooltip setiap kartu: ?Contoh
visualisasi?, dengan deskripsi aksesibel yang menyatakan bukan data aktual.
Tidak ada akses MySQL untuk grafik atau perubahan layanan autentikasi.

Screenshot terbaru: docs/screenshots/login/login-1366x768.png,
login-1440x900.png, dan login-390x844.png. Pemeriksaan Chrome headless
mencakup overflow, bidang penuh viewport, proporsi luas treemap, tooltip,
judul/area grafik yang tidak tertutup, fokus, dan toggle password.

Verifikasi revisi: 33 tes login/sesi/guard/password lulus pada database
khusus pengujian; kompilasi lulus. Chrome headless lulus pada ketiga ukuran,
termasuk proporsi treemap dan tooltip. Screenshot diperiksa secara visual.


### Revisi lengkungan dan kalimat panel login

Referensi desain UI terbaru memakai radius 28 px pada satu bidang login,
tanpa lapisan bingkai tambahan. Panel hijau memiliki sudut kiri atas/bawah
membulat; latar putih mengikuti lengkung tanpa celah. Hanya satu kalimat
ditambahkan di bawah grafik: ?Informasi pembiayaan untuk mendukung keputusan
pimpinan.? Warna putih, 18 px, rata tengah, jarak 28 px dari kartu terakhir.
Deskripsi di bawah judul login tetap dihapus. Isi grafik/persentase dan
autentikasi tidak berubah. Pada ponsel panel ilustrasi tetap tersembunyi.

Verifikasi: Chrome headless dan inspeksi screenshot pada 1366?768,
1440?900, serta 390?844 lulus; tidak ada overflow dan teks/grafik tidak
bertumpuk. 33 tes presentasi/autentikasi/sesi/guard/password lulus pada
database khusus pengujian, kompilasi lulus. Screenshot terbaru berada pada
docs/screenshots/login/. CSS tetap dibatasi root login.
