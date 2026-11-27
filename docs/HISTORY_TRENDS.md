# Riwayat & Tren

Navigasi terkini: buka Ringkasan Portofolio → Riwayat & Tren. Bookmark /riwayat-tren membuka tab ini setelah pemeriksaan role. [Pemetaan keputusan](EXECUTIVE_DECISIONS.md)


## Tahap ketujuh — 24 November 2026

**Bagaimana perubahan kondisi portofolio pembiayaan aktif antar-tanggal posisi
laporan, dan perubahan mana yang perlu ditelaah pimpinan?**

| Kebutuhan keputusan | Indikator dan cakupan | Tampilan | Tindak lanjut |
|---|---|---|---|
| Menelusuri laporan dashboard | Versi terpublikasi dan pointer aktif dari `current_publications` | Nama laporan, status tanggal posisi, ekspor, unggah sumber utama, dan publikasi dalam kolom terpisah. ID dan SHA-256 ada dalam detail. | Periksa sumber dan versi. Koreksi tetap tercatat pada tanggal yang sama. |
| Mengukur perubahan antardua posisi | Jumlah kontrak aktif, outstanding pokok, dan tunggakan pokok dari seluruh fakta setiap versi terpilih | Nilai awal, akhir, dan selisih akhir dikurangi awal | Telaah perubahan bersama cakupan serta catatan sumber. |
| Menemukan kategori yang menyumbang perubahan | Jumlah kontrak dan outstanding per kolektibilitas, termasuk Tidak diketahui bila tercatat | Batang berpasangan, satu metrik per skala, serta rincian awal, akhir, dan selisih untuk kedua metrik | Telusuri kategori yang menonjol. Agregat ini tidak membuktikan sebab perubahan atau perpindahan kolektibilitas kontrak individual. |
| Membandingkan NPF bila tersedia | Outstanding KL, D, dan M dibagi total outstanding dari masing-masing versi. Kedua penyebut harus positif dan kolektibilitas harus lengkap sesuai aturan KPI. | Dua nilai NPF dan selisih dalam poin persentase | Baca bersama nominal dan komposisi. Tunggakan pokok sudah termasuk dalam outstanding. Sisa margin tidak digunakan. |

Menu **Riwayat & Tren** dan URL `/riwayat-tren` tetap khusus pimpinan. Tabel
utama hanya mencakup publikasi pembiayaan aktif. Kandidat dan kamus tidak
menjadi periode. Pemilih periode hanya muncul untuk pasangan yang disahkan.

### Syarat perbandingan

1. Tanggal posisi kedua versi harus terkonfirmasi dan berbeda. Bulan laporan,
   waktu ekspor, unggah, dan publikasi tidak menggantikan tanggal posisi.
2. Rantai `previous_publication_id` dari pointer aktif menentukan versi efektif
   tiap tanggal. Versi terkonfirmasi pertama yang ditemui untuk suatu tanggal
   mewakili posisi itu. Koreksi yang efektif membatalkan persetujuan pasangan
   yang masih merujuk versi lama. Rantai yang putus atau bersiklus tidak dapat
   mengesahkan pasangan.
3. Kedua versi harus memiliki identitas sumber utama yang berbeda, versi
   skema/pemetaan/validasi yang sama, dan bukti eksplisit kesetaraan cakupan
   serta definisi KPI. Kesamaan deskripsi cakupan saja tidak cukup.
4. Layanan memakai definisi KPI aktif yang sama untuk membaca kedua versi
   dalam satu transaksi `READ ONLY` dan `REPEATABLE READ`. Setiap hasil berasal
   dari fakta versi yang dipilih. Pointer aktif tidak dipindahkan.

Metadata yang tersedia belum mencatat pengesahan pasangan. Selama tahap ini,
persetujuan hanya dapat disediakan oleh fixture melalui manifest lokal yang
diikat ke database `bi_bmt_test_*` aktual dan sidik metadata dua publikasi.
Jalur ini tidak menerima manifest pada `bi_bmt`. Tidak ada migrasi maupun
aktivasi perbandingan produksi pada tahap ini.

### Bukti data BMT yang tersedia

Pembacaan produksi terdokumentasi pada 31 Oktober memperlihatkan satu laporan
aktif dan tanggal posisi belum dikonfirmasi. Pemeriksaan tahap Jatuh Tempo
juga mencatat posisi `unknown`. Menurut klarifikasi pengguna, laporan tersebut
menggambarkan periode Juli 2026. Tanggal posisi persisnya belum diketahui dan
Juli 2026 tidak ditetapkan sebagai 31 Juli. Berdasarkan bukti tersebut, riwayat
dan sumber dashboard dapat ditampilkan, sedangkan perbandingan antarperiode
belum tersedia. Produksi tidak diperiksa ulang pada tahap ini. Lihat juga
`MODEL_TEMPORAL_FEASIBILITY.md` untuk konteks bulan laporan.

### Verifikasi tahap ketujuh

- **14 tes unik lulus**. Pemeriksaan mencakup pemilihan versi efektif dan
  kedaluwarsa persetujuan setelah koreksi, definisi/sumber, pembatasan ke
  database tes, selisih KPI dan NPF, serta regresi MySQL dan halaman untuk
  snapshot, transaksi read-only, pemisahan kandidat dan kamus, detail lazy,
  akses, dan pesan galat. Delapan tes yang sempat dijalankan terpisah termasuk
  dalam jumlah ini.
- Chrome menjalankan aplikasi asli melalui `scripts.run_dashboard` dengan
  autentikasi dan middleware sesi. Satu laporan berposisi unknown dengan
  ekspor Juli, satu posisi terkonfirmasi, koreksi satu tanggal, dan dua posisi
  berbeda tanpa bukti tetap menampilkan alasan ketidaktersediaan. Akses admin
  dan anonim tidak membuka riwayat atau perbandingan.
- Pada pasangan yang disahkan, dashboard sedang memakai publikasi Maret.
  Hasil di bawah tetap berasal dari fakta Januari dan Februari terpilih.

  | Indikator fixture | Awal | Akhir | Selisih |
  |---|---:|---:|---:|
  | Kontrak aktif | 2 | 3 | +1 |
  | Outstanding pokok | Rp1.000,00 | Rp2.000,00 | +Rp1.000,00 |
  | Tunggakan pokok | Rp60,00 | Rp100,00 | +Rp40,00 |
  | NPF | 20,00% | 25,00% | +5,00 poin persentase |
  | Outstanding Kurang Lancar | Rp200,00 | Rp500,00 | +Rp300,00 |

- Grafik jumlah dan outstanding diperiksa pada browser. Pada 1440×900,
  982×776 DPR 1,25, dan 480×860, tidak ada overflow horizontal halaman. Tabel
  kategori dapat digulir di panel pada layar sempit. Bukti sintetis tersimpan
  di `docs/screenshots/trends-stage7/` (`browser.json`,
  `riwayat-unknown-1440.png`, dan `perbandingan-{1440,982,480}.png`).
- Delapan belas berkas terlindungi cocok dengan baseline yang tersedia,
  termasuk Excel raw, model/ZIP, dependensi, konfigurasi lokal, launcher,
  dan `dev.cmd`. Staging tidak berubah. Pengujian memakai skema sumber
  sintetis. Proses browser dan server uji ditutup, akun tes dinonaktifkan,
  dan manifest serta profil Chrome sementara dibersihkan.

Untuk menjalankan ulang browser, isi `BI_BMT_TEST_SCHEMA_SOURCE` dengan nama
database **sintetis** `bi_bmt_test_*` yang memiliki skema aplikasi, lalu jalankan
`.\.venv\Scripts\python.exe -B -m scripts.check_trend_comparison_browser`.
Skrip memilih port kosong dan membuat database fixture terpisah.

Untuk meninjau halaman, jalankan `./dev` dari root proyek, masuk sebagai pimpinan,
dan pilih **Riwayat & Tren**.

## Redesign 31 Oktober 2026

Bagian ini dan catatan di bawahnya merekam implementasi sebelum tahap ketujuh.
Status perbandingan dan cara meninjau terkini mengikuti bagian di atas.

Halaman ini sekarang mengikuti shell putih–teal/Inter lokal terbaru, diaktifkan
hanya lewat marker `history_redesign`. Tabel laporan terpublikasi menjadi fokus,
didahului ringkasan sumber yang dipakai dashboard. Tabel memisahkan nama laporan,
tanggal posisi/status, unggah pertama sumber utama, publikasi (UTC), serta
penggunaan aktif/pernah diterbitkan. Penanda aktif selalu dari pointer
`current_publications`, bukan versi terbesar atau kandidat terbaru.

Pemetaan kebutuhan keputusan tetap mengikuti `docs/HOME_REDESIGN.md` dan PRD:
telusuri sumber/versi dashboard → ringkasan dan riwayat laporan; nilai perubahan
antarperiode → status kesiapan dan prasyarat, tanpa angka/grafik palsu; tinjau
kondisi saat ini → tautan Kualitas Portofolio. Tidak mengubah definisi KPI atau
menganggap riwayat administrasi sebagai tren kondisi pembiayaan.

Perubahan visual yang disengaja dari referensi desain UI lama: tabel dipindahkan
ke atas, panel tren dipadatkan, pemilih periode/metrik yang tidak berfungsi
dilepas, ikon dekoratif besar dan ruang grafik kosong tinggi dihilangkan.
Pasangan `references/pimpinan/riwayat_tren_bi_bmt_lubuk_malako/{screen.png,code.html}`
tetap menjadi bukti referensi awal; instruksi redesign terbaru mengutamakan
gaya halaman terbaru dan tabel. Tidak menyalin data contoh pada referensi.

Pembaca yang sudah ada hanya ditambah satu kolom metadata `report_name`, tanpa
query baru, skema, cache, ETL, atau mesin perbandingan baru. Transaksi tetap
READ ONLY/REPEATABLE READ, pointer sekali per pemuatan, dan sumber hanya
`active_primary`. Metadata ringkas dibaca untuk inventaris; HTML detail,
pemilih laporan, baris riwayat peristiwa dan dataframe **tidak dibentuk ketika
expander tertutup**. Membuka expander menjalankan guard dan pembacaan snapshot
baru; detail dipilih dari laporan dalam snapshot yang sama, bukan cache lama.
Waktu yang tidak tercatat ditampilkan demikian; tidak menebak posisi.

Animasi masuk tabel/detail memakai controller motion yang sudah ada, mode
`history`, durasi 240 ms tanpa delay. Tidak ada controller, observer, atau timer
tambahan; baris tabel tidak beranimasi satu per satu. Rerun expander biasa tidak
mengulang panel, reduced-motion langsung final. CSS fokus native merah yang
terukur sebagai box-shadow diganti hanya pada expander halaman ini; outline
teal keyboard tetap terlihat. Login dan halaman lain tidak didesain ulang.

### Pemeriksaan redesign

- **16 tes unik terarah lulus**: 15 pada runner (presentasi/escaping/tanggal,
  kesiapan, MySQL read-only/snapshot/sumber/kandidat, UI/guard/error aman,
  lazy dataframe/detail dan pergantian publikasi, helper motion), ditambah satu
  tes guard tindakan sebelum akses data. Dua tes presentasi diulang setelah
  markup keadaan kosong dirapikan. Tidak mengulang seluruh suite proyek.
- Browser Chrome memakai `app.py` asli, login Argon2id normal, dua database
  sintetis terpisah dan port 8545. Satu laporan unknown; satu posisi terkonfirmasi;
  koreksi tanggal sama; dua posisi berbeda tanpa pengesahan cakupan; serta tanpa
  publikasi semuanya mempertahankan tren nonaktif dengan alasan yang sesuai.
  Kandidat ready dan kamus tidak masuk tabel laporan terpublikasi.
- Membuka/menutup detail dan riwayat peristiwa, memilih metadata versi lama,
  penanda aktif, tautan Kualitas, sidebar buka/tutup, keyboard/fokus,
  logout/login admin dan penolakan akses langsung diperiksa. Regresi animasi
  Beranda, donut Kualitas serta navigasi Simulasi lulus setelah controller bersama
  berubah. Tidak ada bypass autentikasi pada aplikasi.
- 1366×768 DPR 1, 1440×900 DPR 1, 982×776 DPR 1,25: Inter lokal benar-benar
  termuat; logo terlihat, sidebar berfungsi; overflow horizontal halaman nol.
  Tabel memakai scroll internal pada ruang sempit. 201 sampel kontras teks
  minimum 5,405:1. Screenshot riwayat, detail, dan keadaan kosong diperiksa visual.
- Pembacaan produksi 31 Oktober: satu laporan terpublikasi aktif, nol tanggal
  posisi terkonfirmasi, satu unknown. Tren tetap tidak tersedia. Tidak memuat
  atau memublikasikan historis, dan tidak memakai tanggal peristiwa sebagai posisi.

Bukti lokal: `docs/screenshots/history-redesign/`:
`production-status.json`, `unit-integration.json`, `browser.json`, `final.json`,
`empty.json`; `final-history-{1366,1440,982}.png`,
`final-detail-{1366,1440,982}.png`, `empty-{1366,1440,982}-full.png`.
Screenshot seluruh halaman mempertahankan lebar CSS dan DPR, dengan tinggi
capture diperpanjang; ukuran viewport interaksi aslinya tercatat dalam JSON.
Semua gambar berisi fixture sintetis, bukan data aktual/UAT pengguna.

Skrip terpelihara: `scripts/history_redesign_fixture.py`,
`scripts/check_history_redesign.py`, `scripts/run_history_redesign_tests.py`;
tes tambahan `tests/test_history_redesign.py`. Checker visual lama
`check_history_trends_visual.py` menguji layout sebelum redesign dan bukan
perintah verifikasi layout baru. Tidak menambah dependensi.

```powershell
$env:BI_BMT_MYSQL_TESTS = '1'
$env:BI_BMT_TEST_DB = 'bi_bmt_test_history_redesign'
.venv/Scripts/python.exe scripts/run_history_redesign_tests.py
```

Untuk melihat aplikasi: `./dev`, lalu login executive dan buka Riwayat & Tren.
Mode runtime memerlukan restart server milik pengguna agar perubahan kode
dimuat; tugas ini tidak menghentikan server pengguna atau mengubah dev.cmd.

Keterbatasan: belum ada kontrak pengesahan kesebandingan/mesin perbandingan,
sehingga tanggal terkonfirmasi saja tidak mengaktifkan tren. Tabel riwayat
terpublikasi dan metadata tetap berfungsi. UAT dan ponsel tidak dikerjakan;
tidak ada klaim peningkatan performa menyeluruh. Catatan versi lama di bawah
dipertahankan sebagai riwayat implementasi.

Integritas akhir (`integrity-after.json`) lulus: fingerprint isi `bi_bmt`, Excel
raw, dev.cmd, login/auth, entrypoint, layanan ETL/publikasi/KPI dan halaman/aset
lain yang dilindungi identik baseline tugas. `cleanup.json` mengonfirmasi port
8545 tertutup, Chrome pengujian ditutup, akun sintetis kedua database browser
dan database runner dinonaktifkan, serta berkas kredensial sementara dihapus
setelah pemindaian bukti. Dua direktori Temp AppTest yang cleanup-nya ditolak
sandbox sudah dibersihkan secara terarah setelah path diverifikasi. Tidak
menghapus dataset/riwayat tes, commit/push, atau menghentikan server pengguna.

File implementasi yang berubah pada tugas ini:
`pages/executive/history_trends.py`, `src/ui/executive/history_trends.py`,
`src/database/history_trends.py` (hanya penambahan kolom nama laporan),
`assets/css/history_trends.css`, opt-in `assets/css/executive_modern_shell.css`,
dan dua target/mode scoped di `assets/js/motion.js`; ditambah tiga skrip fixture/
check/runner, tes presentasi/lazy, DESIGN dan dokumentasi ini.

Referensi desain UI: pasangan `screen.png` dan `code.html` pada
`references/pimpinan/riwayat_tren_bi_bmt_lubuk_malako/`. Halaman menggunakan
sidebar bersama dan Inter lokal. Buka lewat menu **Riwayat & Tren** setelah
login executive; tombol **Lihat Kondisi Saat Ini** menuju Kualitas Portofolio.

## Sumber dan batas analisis

`src.database.history_trends.get_history_trends` membaca metadata dan jumlah
fakta dalam satu transaksi MySQL REPEATABLE READ, READ ONLY. Pointer
`current_publications` ditetapkan sekali. Laporan tersedia berasal dari
`dataset_publications` untuk dataset active; kandidat ready tidak masuk daftar
tersebut. Sumber utama dibatasi `dataset_sources.source_role=active_primary`;
kamus tidak diperlakukan sebagai laporan aktif/periode lain. Tidak ada pembacaan
Excel, penggabungan rekening, atau penghitungan KPI finansial dari waktu peristiwa.

Nama file/sheet berasal dari metadata nyata dan di-escape sebelum HTML. Tabel
menyajikan jumlah fakta per versi. Waktu ekspor hanya memakai export_date atau
export_period_text; kosong ditampilkan **Belum tercatat**. Tanggal posisi hanya
dianggap terkonfirmasi jika tanggal ada dan status confirmed. Waktu unggah,
pencatatan versi, dan publikasi ditampilkan terpisah dalam expander, dalam UTC;
ketiganya bukan tanggal posisi. Tidak menampilkan nomor rekening, hash password,
kredensial, atau path penyimpanan internal.

Pembacaan aktual terakhir memiliki satu publikasi aktif, 427 fakta, tanggal
posisi NULL/unknown dan waktu ekspor belum tercatat. Sumber utamanya 1.XLS,
sheet SQLRESULT; SQLRESULT1 merupakan kamus, berbeda dari contoh referensi UI.
ID publikasi/dataset dibaca dari database, bukan konstanta aplikasi.

## Mengapa perbandingan dinonaktifkan

Tren memerlukan dua posisi berbeda yang terkonfirmasi, sumber bukan pengulangan
file, definisi indikator konsisten, dan cakupan bisnis yang disahkan sebanding.
Jumlah kontrak atau versi skema yang sama saja bukan bukti kesebandingan.
Metadata saat ini belum mempunyai mekanisme pengesahan cakupan tersebut.

Layanan mengembalikan readiness beserta alasan, tetap available=False. Ini
implementasi keadaan belum tersedia dan inventaris laporan, **belum merupakan
mesin tren untuk beberapa posisi**. Mengisi tanggal saja tidak mengaktifkan
grafik. Persetujuan cakupan/definisi dan implementasi pembandingan antarposisi
masih merupakan pekerjaan selanjutnya; tidak menambah skema pada tugas ini.
Pada redesign terbaru, pemilih periode dan metrik dilepas; keadaan belum tersedia
tetap dijelaskan tanpa garis, angka atau perubahan persentase contoh.
Riwayat peristiwa tetap dapat dibuka.

## Pengujian terarah

Gunakan database khusus pengujian; helper menolak nama selain bi_bmt_test_*.
Fixture membuat database baru, tanpa menghapus riwayat sebelumnya:

```powershell
$env:BI_BMT_MYSQL_TESTS = '1'
$env:BI_BMT_TEST_DB = 'bi_bmt_test_history_suite'
.venv/Scripts/python.exe -m unittest tests.test_history_trends -v
```

Tes mencakup kandidat ready terpisah, sumber kamus diabaikan, ekspor unknown,
escaping, transaksi menolak penulisan, pointer berubah saat pembacaan, belum ada
publikasi, guard executive/admin/anonim, dan error database tanpa detail koneksi.
Tes readiness menolak posisi inferred, tanggal sama, file berulang, identitas
sumber kosong, perbedaan definisi dan cakupan yang belum disahkan.

Browser memakai `app.py` asli dengan akun Argon2id sintetis, bukan halaman
pengganti atau bypass autentikasi. Persiapan browser:

```powershell
$env:BI_BMT_MYSQL_TESTS = '1'
$env:BI_BMT_TEST_DB = 'bi_bmt_test_history_browser'
.venv/Scripts/python.exe -m tests.prepare_history_trends_browser
$cfg = Get-Content tests/executive_visual_config.json | ConvertFrom-Json
$env:DB_NAME = $cfg.database
.venv/Scripts/python.exe -m streamlit run app.py --server.port 8522
```

Terminal terpisah: jalankan `scripts/serve_reference.py` lalu
`scripts/check_history_trends_visual.py --url http://127.0.0.1:8522 --output
docs/screenshots/history-trends` dengan interpreter venv. Script membutuhkan
Chrome/Edge lokal dan aset Tailwind referensi lokal yang sudah tersedia. Rahasia
sintetis sementara dibaca tanpa dicetak, diabaikan Git, dan dihapus sesudah uji.
Jangan gunakan akun produksi untuk script ini.

## Perbedaan visual yang disengaja

Sidebar bersama tetap 256 px, sedangkan HTML halaman ini 240 px. Inter lokal
dipertahankan sesuai keputusan aplikasi, sementara HTML memakai Plus Jakarta
Sans pada sebagian elemen. Komponen input/expander native Streamlit mempunyai
perbedaan kecil bentuk dibanding HTML. Ada expander riwayat peristiwa tambahan
agar informasi tersedia tanpa tercampur dengan laporan posisi. Tidak menyalin
Juli 2026, label Data ilustrasi, SQLRESULT1 sebagai sumber utama, atau identitas
pengguna contoh. Tabel mempunyai scroll internal pada ruang sempit.

Pemuatan/publikasi historis produksi tetap pekerjaan terpisah, di luar halaman
ini; lihat `HISTORICAL_ANALYSIS.md`. UAT pengguna belum dilakukan.

## Hasil verifikasi 26 Oktober 2026

Delapan kasus tes unik lulus secara kumulatif pada pekerjaan ini: satu readiness,
lima MySQL/halaman, satu guard tindakan, satu regresi sidebar Beranda. Pada
lanjutan ini hanya readiness dengan assertion tambahan dan tes UI terdampak
perbaikan presentasi yang dijalankan kembali. Tes UI terakhir: 1 test, OK,
6,970 detik. Tes sumber/versi yang sebelumnya diperbaiki dan kondisi ready-only:
3 tests, OK, 3,222 detik. Tes yang telah lulus dan tidak terdampak tidak diulang.
Satu pemanggilan tanpa variabel BI_BMT_TEST_DB ditolak helper sebelum ada tes
berjalan; setelah konfigurasi eksplisit, tes UI lulus. Tidak melonggarkan guard.

Browser Chrome headless menjalankan `app.py` asli pada port uji 8522, dengan
akun executive sintetis di database baru. HTML referensi dilayani lokal pada
port 8523 menggunakan markup aslinya dan aset font/Tailwind lokal. Pemeriksaan
1366×768 DPR 1, 1440×900 DPR 1, 982×776 DPR 1,25 lulus untuk sidebar terbuka
dan tertutup. Logo dan menu benar-benar terlihat saat terbuka; main x=0 dan
sidebar width=0 saat tertutup. Tidak ada overflow horizontal halaman; tabel
boleh bergulir dalam wadahnya. Font platform terukur Inter custom, judul 28 px,
padding panel 24 px, radius 12 px, area kosong 280 px. Visual viewport scale=1.

Inspeksi gambar/DOM menemukan teks kosong belum berada di tengah (blok 480 px
margin 0), dan SVG inline dibuang renderer. Diperbaiki dengan margin otomatis
dan SVG data URI lokal. Setelahnya pusat teks sama dengan pusat panel dan ikon
berhasil dimuat pada seluruh viewport. Kontrol metrik dan expander ditata sesuai
referensi desain UI, tetap native dan dinonaktifkan bila perbandingan belum siap.

Alur fungsi browser yang tuntas: login nyata, laporan terpublikasi hanya satu
meskipun ada kandidat ready, tidak ada grafik finansial buatan, CTA dengan
keyboard ke Kualitas Portofolio, kembali, buka/tutup kedua expander, refresh
yang meminta login, login kembali, Beranda, Simulasi, logout dan login ulang.
Pengisian login programatis setelah refresh sempat gagal sebelum submit:
input focused=false dan kecocokan input=false. Harness diperbaiki untuk menunggu
render selesai serta klik native pada input. Pengisian kemudian cocok dan
seluruh alur lulus; autentikasi aplikasi tidak diubah. Mode
BI_BMT_TRENDS_FUNCTION_ONLY=1 hanya mengulang fungsi yang belum tuntas, bukan
enam pemeriksaan layout yang sudah lulus. Bukti akhirnya `function-checks.json`.
Listener Windows server uji juga pernah gagal setelah browser ditutup paksa;
hanya server uji milik pekerjaan ini yang dijalankan ulang.

Screenshot final ada pada `docs/screenshots/history-trends/`: `trends-full-1366.png`,
`trends-full-1440.png`, `trends-full-982.png`, `trends-comparison-1440.png`,
`target-html-full-1440.png`, serta regresi/riwayat peristiwa. Screenshot seluruh
halaman mempertahankan lebar CSS dan DPR, lalu menambah tinggi untuk merekam
isi; ia berbeda dari screenshot viewport tetap yang juga tersedia. Perbandingan
HTML/aplikasi seluruh halaman dilakukan pada 1440×1600 CSS px, DPR 1, scale 1.
Gambar memakai data sintetis, bukan data portofolio aktual atau bukti UAT.

Kompilasi modul terkait lulus. Pembacaan produksi tetap publikasi 1/dataset 34,
427 fakta, posisi NULL/unknown dan ekspor NULL (ID hasil baca). Fingerprint isi
14 tabel bi_bmt sebelum/sesudah identik:
`17451e2368b46fc8379bb2882362369463d0a070e585107aa3bab4aca31324fb`.
Fingerprint seluruh file data/raw juga identik. Tidak mengubah Excel, akun,
publikasi atau data produksi. Pengujian ponsel dan suite tidak terdampak tidak
dijalankan pada tugas ini.
