# Login dan akses aplikasi

Implementasi lokal memakai Streamlit 1.66.1 dan Argon2id existing pada
`src/auth/passwords.py`. Skema `app_users`/`app_user_roles` tidak berubah.
Tidak ada pendaftaran publik, akun contoh, perubahan role otomatis, atau
penyimpanan hasil autentikasi/otorisasi dalam cache global.

## Menjalankan

Dari root proyek, setelah `.env` dan dependensi tersedia:

```powershell
.\dev
```

Buka `http://127.0.0.1:8501`. Konfigurasi mengikat server ke loopback,
mempertahankan proteksi XSRF/CORS, dan menonaktifkan telemetry penggunaan.
Gunakan akun yang sudah dibuat; password tidak menerima argumen/URL.

Admin mendapat **Unggah & validasi** dan **Riwayat unggahan**. Executive
mendapat **Beranda pimpinan**. Keduanya hanya muncul bila dua role tercatat
eksplisit di database. Area admin kini menyediakan unggah → periksa → muat
kandidat eksplisit → preview/konfirmasi publikasi; lihat
[ADMIN_UPLOAD.md](ADMIN_UPLOAD.md). Operasi tulis memeriksa admin aktif di
dalam transaksi, selain guard sesi. Riwayat Unggahan masih pembaca metadata
existing; desain/alur riwayat lengkap merupakan pekerjaan terpisah. CLI ETL
dan publikasi tetap tersedia. Halaman pimpinan memakai layanan BI.

## Membuat akun pimpinan

Jalankan sendiri pada terminal interaktif lokal:

```powershell
.venv/Scripts/python.exe -m src.auth.create_executive
```

Masukkan username/password **admin aktif**, username dan nama tampilan akun
baru, lalu password baru dan konfirmasinya. Ketiga input password memakai
`getpass`. CLI menolak pipe/file, argumen kredensial, dan fallback input
password ber-echo. Aturan username, nama, dan password sama dengan bootstrap
admin; password minimal 12 karakter, maksimal 1024 byte UTF-8, tidak dinormalisasi.

Layanan memverifikasi Argon2id dan role admin, lalu memeriksa ulang admin aktif
di dalam transaksi dengan advisory lock ETL existing. Insert pengguna aktif
dan role **executive saja** atomik. Username duplikat, termasuk variasi
kapitalisasi menurut collation MySQL, ditolak. Tidak ada UPDATE, reset password,
aktivasi ulang, atau promosi akun existing. CLI tidak memerlukan sesi browser;
ia mengautentikasi ulang admin melalui promptnya sendiri. Tidak ada akun nyata
yang dibuat oleh pengujian implementasi ini.

## Sesi dan guard

State halaman terikat koneksi WebSocket Streamlit. Melalui launcher `scripts/run_dashboard.py`,
sesi login juga dapat dipulihkan setelah refresh melalui tiket acak server dan
cookie HttpOnly/SameSite Strict. Tiket dirotasi setelah login lewat grant sekali
pakai, dibatasi 30 detik, terikat cookie browser yang stabil dan Origin yang sama.
Cookie browser terpisah dari cookie tiket autentikasi yang dirotasi; cookie
browser bukan bukti login dan tidak dipakai untuk restore. Ini menghindari
cookie handshake WebSocket yang tertinggal setelah rotasi HTTP.
Cookie tidak memuat
password, identitas, atau role. HTTPS memakai Secure; HTTP hanya untuk loopback.
Tidak ada localStorage atau token URL. Otorisasi tetap dibaca dari database.
Konteks hanya memuat user_id, nonce acak, waktu monotonic, dan snapshot role
untuk mendeteksi perubahan. Snapshot bukan sumber otorisasi. Status aktif dan
role dibaca ulang dari database pada setiap rerun, guard halaman, serta sebelum
dan sesudah tindakan baca/validasi. Pencabutan akses berlaku pada pemeriksaan
berikutnya. Jika database tidak tersedia, akses ditolak dan sesi dibersihkan.

Sesi berakhir setelah **15 menit tanpa aktivitas** atau **8 jam sejak login**.
Pemeriksaan berlangsung saat interaksi/rerun berikutnya; tab diam tidak
menyembunyikan informasi yang sudah dirender secara otomatis. Logout dan
perubahan role membuang state aplikasi sebelumnya. Login baru membuat nonce
baru. Refresh mempertahankan login selama sesi valid; restart server, kedaluwarsa,
atau logout tetap membutuhkan login kembali. Logout mencabut tiket server, termasuk
akses pemulihan pada tab lain dalam browser yang sama. Tutup/logout dari tab setelah
memakai komputer bersama. Registry dan limiter terikat satu proses server, bukan
cache otorisasi. Deployment multi-worker belum didukung mekanisme ini.

Setup sesi gagal kembali ke formulir dengan pesan generik dan tautan bootstrap
ulang, bukan berhenti pada alert. Login lintas role meninggalkan URL role lama
bila tidak diizinkan, setelah setup sukses. Rincian dan bukti: [RELOGIN_FIX.md](RELOGIN_FIX.md).

Form memakai widget password native, tanpa key aplikasi, URL binding, atau
cache. Password hanya diproses sebagai nilai transient submit; tidak disalin
ke konteks sesi aplikasi atau log. Setelah submit berhasil/gagal, form diganti,
state dibersihkan, dan rerun selesai agar state widget lama ikut dihapus.
Tes memeriksa state aplikasi **dan** widget setelah kedua alur. Seperti input
password Python lainnya, penghapusan referensi bukan jaminan penghapusan byte
dari memori proses. Browser tetap mengendalikan fasilitas password managernya.

Guard berada pada entrypoint, setiap halaman, dan setiap tindakan layanan UI;
URL langsung serta role palsu di input/state UI tidak memberi izin. Halaman
anonim mendaftarkan alias URL yang dikenal menuju formulir login, tanpa menjalankan
modul halaman terlindungi. Navigasi menggunakan `st.navigation`; penemuan
otomatis folder `pages/` tidak menjadi jalur pintas. Fungsi database internal
dan CLI ETL existing adalah alat operator dengan akses OS/database, bukan
API publik. UI yang menambahkan operasi tulis kelak wajib memakai guard
tindakan dan pemeriksaan ulang admin di transaksi seperti CLI pembuatan akun.

## Batas perlindungan lokal

Pesan kegagalan kredensial, akun tidak aktif/tanpa role, akun tidak ditemukan,
dan throttle sama. Akun tidak ditemukan tetap melewati verifikasi hash dummy
Argon2id acak untuk mengurangi perbedaan waktu. Tidak ada klaim timing identik.

Limiter thread-safe menghitung maksimal **5 percobaan per username dalam
300 detik**, serta **60 percobaan total per proses dalam 300 detik** sebelum
query/hash. Username dipangkas dan casefold untuk penghitung; identitas bucket
berupa HMAC dengan kunci proses acak. Login berhasil membersihkan penghitung
username, tetapi tetap dihitung dalam batas total. Logout/sesi browser baru
tidak mereset limiter proses. Limiter menyimpan penghitung saja, bukan hasil
autentikasi atau data pengguna.

Ini perlindungan proporsional untuk aplikasi lokal: restart, proses CLI baru,
atau banyak worker tidak berbagi penghitung. Batas total juga dapat menghambat
pengguna sah ketika disalahgunakan. Ini bukan proteksi brute-force terdistribusi
atau jaminan ketersediaan. Jika aplikasi diekspos di jaringan, diperlukan HTTPS
melalui terminasi tepercaya, pembatasan terpusat, dan konfigurasi deployment
tersendiri. Akses OS/.env/database tetap harus dibatasi; operator database
dapat mengubah role di luar aplikasi.

## Verifikasi

Semua tes MySQL opt-in dan memakai database `bi_bmt_test_*`. Helper menyalin
skema/lookup dari sumber secara baca saja, tanpa menyalin akun/data portofolio,
dan menolak database tes bernama `bi_bmt`. Buat nama database tes **baru**:

```powershell
.venv/Scripts/python.exe -m tests.mysql_support --create bi_bmt_test_login_verification_01
$env:BI_BMT_MYSQL_TESTS = '1'
$env:BI_BMT_TEST_DB = 'bi_bmt_test_login_verification_01'
.venv/Scripts/python.exe -m unittest discover -s tests -v
```

Pilih suffix baru untuk pengujian berikutnya; tidak ada penghapusan database,
akun produksi, kandidat, atau riwayat untuk membersihkan hasil tes. Tes auth/UI
juga membuat database anak baru dengan nama aman dan fixture akun sintetis.
AppTest memeriksa submit login, role tunggal/ganda, URL/halaman langsung,
tindakan baca, logout, timeout, pencabutan role, database gagal, isolasi sesi,
dan tidak tersisanya password. Browser visual sungguhan memerlukan pemeriksaan
manual; AppTest tidak memverifikasi piksel, fokus keyboard, atau password manager.

### Hasil terakhir — 22 Oktober 2026

- Suite lengkap: **100 tes lulus**, tanpa skip, pada database dasar
  `bi_bmt_test_auth_final_20261022_01` beserta database anak khusus tes.
  Termasuk regresi ETL/publikasi/KPI dan delapan tes UI AppTest.
- Guard tindakan ditolak bila role hanya dipalsukan di state; deaktivasi
  admin setelah halaman dibuka memblokir tindakan sebelum membaca sumber.
  CLI executive memeriksa ulang admin dalam transaksi dan menguji rollback.
- Kompilasi `app.py`, `src`, `pages`, dan `tests` berhasil; `pip check` bersih.
- Startup lokal diuji pada port sementara 8517: root HTTP 200 dan health check
  HTTP 200/`ok`. Server pengujian sudah dihentikan. Perintah penggunaan normal
  tetap memakai port 8501. Tidak tersedia alat otomasi browser lokal; belum
  dilakukan uji visual browser, fokus keyboard, atau password manager.
- Fingerprint isi seluruh 14 tabel `bi_bmt` tidak berubah sebelum/sesudah tes.
  Tetap satu admin aktif saja, publikasi aktif 1, dataset 34, kamus 33, 427 fakta.
  Hash file sumber sesuai metadata. Tidak membuat akun/publikasi nyata.

## Tampilan login — 23 Oktober 2026

Form tetap native dan memakai layanan Argon2id, limiter, sesi 15 menit/8 jam,
logout, serta pemeriksaan role existing. Judul baru “Masuk ke BI BMT” dan
deskripsi mengikuti instruksi pengguna. Kontrol tampil/sembunyikan password
merupakan kontrol native Streamlit, termasuk label aksesibel bawaannya.

Referensi desain UI: gambar komposisi dua panel dari pengguna, tiga gambar
grafik pilihan pengguna, DESIGN.md, serta pasangan screen.png/code.html
Beranda Pimpinan existing. Logo tetap `assets/logo.png`; font Inter dan Plus
Jakarta Sans dimuat lokal dengan lisensi OFL di `assets/fonts/`. Tidak ada
permintaan CDN browser. Tidak ada branding aplikasi lain atau gambar AI.

`src/auth/login_presentation.py` hanya membaca aset lokal. Tiga grafik
HTML/CSS tidak mengakses layanan KPI, Excel, atau database dan tidak memuat
nominal/persentase/data kontrak/marketing aktual. Grafik dilabeli “Ilustrasi
tampilan analitik”, tanpa kontrol dekoratif yang menyerupai aksi interaktif.
SVG inline tidak digunakan karena sanitasi `st.html` pada runtime terpasang
membuangnya; HTML/CSS mempertahankan bentuk grafik yang dipilih.

CSS terdapat pada `assets/css/login.css`. Semua aturan menggunakan key
container login atau `body:has(.st-key-bmt_login)`; selector data-testid untuk
wrapper/widget diuji pada Streamlit 1.66.1. Keluarnya pengguna dari halaman
login menonaktifkan aturan tersebut. Font-face menggunakan nama khusus agar
tidak mengganti font halaman lain. Pembaruan Streamlit memerlukan pemeriksaan
ulang selector layout ini.

Verifikasi:

- **101 tes lulus**, tanpa skip, termasuk regresi ETL, publikasi, KPI, seluruh
  autentikasi, dan tes baru halaman anonim yang memblokir koneksi database.
  Database dasar: `bi_bmt_test_login_ui_20261023_01` beserta database anak tes.
- AppTest memastikan form/password, pesan generik, pembersihan password,
  logout, timeout, role, dan pencabutan akses tetap berfungsi. CSS login tidak
  muncul pada hasil render halaman admin setelah autentikasi.
- Browser **Chrome headless melalui CDP**, bukan AppTest: ukuran 1366×768,
  1440×900, serta 390×844. Margin desktop 20 px; form desktop 380 px.
  Tidak ada overflow horizontal/vertikal pada ketiganya. Panel kanan tidak
  terlihat pada ukuran sempit. Seluruh judul/area grafik terlihat, tidak
  ditutupi kartu lain; jarak kartu terakhir ke teks minimal 24 px.
- Urutan Tab: username → password → tampil/sembunyikan → Masuk. Fokus tombol
  memiliki outline teal 3 px, border fokus input teal; toggle password diuji
  di browser. Kontras token teks utama 14,63:1, teks sekunder 4,76:1,
  tombol 9,66:1, teks galat 5,91:1.
- Loading/gagal diuji pada `tests/login_visual_fixture.py`, dengan koneksi
  database diblokir dan autentikasi simulasi selalu gagal. Pergeseran posisi
  form **0 px**, loading dan pesan generik tampil, password sintetis kosong
  kembali setelah kegagalan. Tidak memakai akun nyata atau mengirim login
  ke aplikasi produksi dalam uji browser.
- Kompilasi berhasil. Fingerprint seluruh 14 tabel `bi_bmt` identik dengan
  awal pekerjaan ini; file sumber cocok dengan fingerprint tersimpan.
- Screenshot hasil browser diperiksa secara visual dan tersimpan di
  `docs/screenshots/login/`. Pemeriksaan ini tidak mencakup Safari/Firefox,
  pembaca layar, atau password manager eksternal.

Perintah pemeriksaan ulang browser (server lokal dijalankan terpisah):

```powershell
.venv/Scripts/python.exe -m streamlit run app.py --server.port 8517
.venv/Scripts/python.exe scripts/check_login_visual.py
```

Untuk loading/gagal, jalankan fixture pada terminal lain:

```powershell
.venv/Scripts/python.exe -m streamlit run tests/login_visual_fixture.py --server.port 8518
.venv/Scripts/python.exe scripts/check_login_visual.py --url http://127.0.0.1:8518 --output docs/screenshots/login/feedback --check-feedback
```

Fixture hanya untuk pengujian lokal; bukan entrypoint produksi dan tidak
dapat dipakai untuk login. Screenshot/JSON hanya berisi ilustrasi dan input
sintetis yang sudah dibersihkan, tanpa data portofolio atau kredensial nyata.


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

## Integrasi Beranda — 23 Oktober 2026

Beranda kini membaca KPI otomatis setelah guard executive dan memeriksa role
lagi sebelum/sesudah layanan data. Sidebar executive memakai logo lokal,
identitas akun aktual, navigasi yang tersedia, dan tombol Keluar existing.
Tidak ada bypass atau akun baru di entrypoint aplikasi. Fixture browser
terisolasi dijelaskan pada `docs/EXECUTIVE_HOME.md`; hanya memakai database
bi_bmt_test_*. Scope shell pimpinan kini mengikuti container executive_sidebar;
bootstrap CSS dikirim sebelum pemeriksaan akses dan render sidebar. Login
memiliki scope sendiri yang menonaktifkan sidebar/kontrolnya setelah logout.
Regresi auth/UI dan visual login Chrome telah dijalankan; lihat dokumen
Beranda untuk hasil, screenshot, dan batas verifikasi tahap ini.

Audit 26 Oktober 2026: pemeriksaan role tetap fresh, tanpa cache autentikasi
atau koneksi bersama. Logout/login ulang dan pencabutan role telah diperiksa
melalui app.py asli. Lihat [audit interaksi](EXECUTIVE_INTERACTIONS.md) untuk
pengukuran, bukti visual, dan keterbatasan transisi native Streamlit.

Audit lanjutan koneksi: mode lokal default PREFERRED belum memverifikasi
sertifikat/hostname server. `DB_SSL_CA` mengaktifkan konteks TLS wajib dengan
validasi sertifikat dan hostname, tanpa fallback plaintext; CA/sertifikat
produksi harus disiapkan operator dan belum diubah oleh audit. Rincian serta
tes handshake sintetis ada pada dokumen audit interaksi tersebut.
