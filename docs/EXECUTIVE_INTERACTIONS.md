# Sidebar, logout, dan interaksi pimpinan

Verifikasi 26 Oktober 2026 melalui `app.py` asli, Chrome headless, login
Argon2id nyata, dan database khusus pengujian. Tidak memakai bypass autentikasi.
Referensi desain UI tetap pasangan `screen.png` / `code.html` di
`references/pimpinan/beranda_pimpinan_bi_bmt_lubuk_malako_simplified/`
dan `references/pimpinan/analisis_historis_bi_bmt_lubuk_malako/`.

## Penyebab yang dibuktikan

- CSS bersama sebelumnya dikirim setelah sidebar; aktivasi shell bergantung
  pada container isi halaman yang hilang saat navigasi. Pengamatan per-frame
  baseline menemukan logo melebar 438 px dan offset utama berubah 256–300 px.
  Bootstrap CSS kini dikirim sebelum pemeriksaan autentikasi dan markup sidebar,
  dengan scope shell sidebar. Logo juga memiliki atribut dan gaya intrinsik
  40 × 40 px. Pada lima navigasi akhir, logo tetap 40 px dan offset tetap 256 px.
- Heading kelompok memakai caption native dengan margin paragraf yang keluar
  dari geometri caption. Heading kini milik komponen, tanpa margin paragraf;
  jarak ke tautan pertama 8 px untuk kedua kelompok di seluruh 27 kombinasi
  halaman/viewport. Sorotan mengikuti `st.navigation(...).title`, bukan variabel
  aktif yang disisipkan masing-masing stylesheet halaman.
- Setelah logout, sidebar native masih menyisakan lebar 300 px: baseline login
  `main.x=300,width=1140` pada viewport 1440. Scope CSS login kini menyembunyikan
  sidebar dan kontrolnya serta mengembalikan main penuh: `x=0,width=1440`.
  Pembersihan sesi dan mekanisme login tidak diganti.
- Profil menemukan pembuatan konteks TLS PyMySQL PREFERRED memuat ulang root
  store Windows meskipun mode driver tersebut kemudian memakai CERT_NONE.
  `DashboardConnection` melewati pembacaan root store yang tidak digunakan
  hanya untuk opsi default kosong. Protokol, cipher, flags, verifikasi, dan
  opsi eksplisit dibandingkan dengan driver terpasang. Konteks dan koneksi
  tetap baru; mode dan kebijakan TLS tidak diturunkan. **PREFERRED bukan
  verifikasi identitas server**; batas dan konfigurasi ketat dijelaskan di
  audit lanjutan di bawah.
- CSS, font, logo, dan ilustrasi lokal dibaca/di-encode berulang. Cache terbatas
  kini hanya mengizinkan path di `assets/`, dengan key path absolut, mtime_ns,
  ukuran, serta MIME untuk URI. Perubahan aset membatalkan key lama.

Tidak ada cache autentikasi, role, password, koneksi, state pengguna, atau hasil
keuangan. Pembaca publikasi dan pemeriksaan akses tetap fresh pada rerun/tindakan.
Tidak ada pembacaan Excel pada dashboard. Tidak ada dependency baru atau
perubahan rumus KPI. Fragment belum ditambahkan: biaya utama terukur berada
pada koneksi; seluruh guard dan snapshot permintaan dipertahankan.

## Waktu sebelum/sesudah

Median lima interaksi setelah pemanasan, fixture **427 kontrak sintetis yang
sama**, Chrome yang sama, viewport **1440 × 900 CSS px, DPR 1, scale 1**.
Jam `performance.now()` di browser mengukur klik sampai script tidak running
dan hasil tujuan siap; interval polling Python tidak masuk pengukuran.
Kedua fase memakai profiler thread-local yang sama, tanpa suite tes bersamaan.
Angka ini mengandung overhead profiler dan bukan SLA produksi.

| Tindakan | Sebelum (ms) | Sesudah (ms) | Penurunan median |
| --- | ---: | ---: | ---: |
| Beranda → Kualitas Portofolio | 765,9 | 637,3 | 16,8% |
| Filter marketing | 845,2 | 682,0 | 19,3% |
| Reset filter | 860,8 | 647,0 | 24,8% |
| Ganti ukuran grafik Beranda | 815,6 | 631,0 | 22,6% |
| Buka detail kontrak | 1.154,9 | 908,6 | 21,3% |
| Hitung simulasi | 1.003,1 | 786,1 | 21,6% |

Rentang dan sampel tersedia di `timings.json`. Outlier tetap terjadi:
detail maksimum sesudah 1.932,8 ms, simulasi 1.619,6 ms. Tidak menjanjikan
seluruh klik selalu di bawah satu detik.

Profil diagnostik rerun Beranda menunjukkan total koneksi sekitar
370 → 166 ms, pembacaan principal 319 → 148 ms, query sekitar 51 → 50 ms.
Empat pembacaan principal dan lima koneksi per rerun representatif tetap ada
untuk mempertahankan pemeriksaan akses. Render komposisi/kartu masing-masing
sekitar 5 ms; bukan penyebab dominan. Cache aset menghilangkan pembacaan file
presentasi pada rerun hangat, tetapi pengiriman CSS/font tetap memiliki biaya
sekitar 10–13 ms dan render sidebar sekitar 151–158 ms. Waktu fungsi inklusif
saling bersarang, sehingga tidak boleh dijumlahkan sebagai kontribusi terpisah.
Profil ini diagnostik seluruh rerun Beranda, bukan pasangan sampel identik
untuk setiap tindakan.

## Verifikasi yang dijalankan

- 61 tes regresi terkait lulus: `tests.test_auth_ui`, `tests.test_auth_mysql`,
  `tests.test_auth_actions`, `tests.test_active_kpis`, `tests.test_executive_home`.
  Seluruh fixture MySQL memakai helper `bi_bmt_test_*`; hasil log lokal
  `tests/interaction-regression.log` (34,057 detik).
- 3 tes baru `tests.test_presentation_performance` lulus (0,088 detik):
  invalidasi/pembatasan cache aset, kesetaraan kebijakan TLS/konteks baru,
  dan delegasi opsi TLS eksplisit. Percobaan di sandbox tertolak oleh izin
  direktori temporer; dijalankan ulang dengan izin yang sesuai dan lulus.
- Browser melalui `app.py`: 9 halaman × 3 viewport
  (1366×768 DPR1; 1440×900 DPR1; 982×776 DPR1,25), kedua heading terlihat,
  jarak kelompok benar, tidak ada overflow halaman, serta collapse/expand.
  Sidebar terbuka x=0/lebar256; tertutup main x=0/lebar viewport.
  Screenshot 982 CSS px memiliki lebar fisik sekitar 1228 px karena DPR1,25.
- Interaksi filter 427 → 214 kontrak → reset 427, pergantian grafik, detail,
  simulasi 12 periode, navigasi berulang, logout/login ulang lulus.
- Setelah seluruh pengukuran selesai, publikasi **fixture tes** diganti ke
  satu kontrak/outstanding Rp77,00. Navigasi berikutnya memakai publikasi baru.
  Role executive fixture dicabut, akses berikutnya kembali ke login; role tes
  dipulihkan setelah pemeriksaan. Tidak ada publikasi/akun produksi diubah.
- Font aktual logo menggunakan Inter, dibuktikan CDP
  `CSS.getPlatformFontsForNode`, bukan hanya nama fallback computed styles.
  Refresh tanpa cache kembali meminta login (sesi in-memory), kemudian login
  dan sidebar tampil lagi dengan benar.
- 16 screenshot transisi berurutan direkam terpisah dari putaran timing:
  delapan navigasi dan delapan logout. Sidebar/logo/latar stabil; **isi utama
  masih sempat kosong singkat selama navigasi native Streamlit** sebelum
  konten tujuan siap. Tidak memakai overlay, delay UI, zoom, atau scale untuk
  menyembunyikannya. Pengambilan frame bukan rekaman video ber-FPS konstan.
- Kompilasi app, halaman, komponen UI, koneksi dan script diagnostik lulus.
- Fingerprint isi seluruh 14 tabel `bi_bmt` sebelum/sesudah identik:
  `17451e2368b46fc8379bb2882362369463d0a070e585107aa3bab4aca31324fb`.
  Tujuh file Excel sumber juga identik. Scan 14 laporan teks baseline/final
  tidak menemukan username/password sintetis. Profiler tidak menyimpan
  parameter, locals, hash password, atau isi file rahasia.

## Bukti dan reproduksi

File aplikasi yang berubah:

- `app.py`; `src/ui/executive/layout.py`, `src/ui/shared/assets.py`,
  `src/ui/executive/portfolio_quality.py`, `src/auth/login_presentation.py`, dan
  `src/database/connection.py`.
- Sembilan `pages/executive/*.py`: bootstrap CSS terpusat dan pembacaan aset
  melalui helper bersama; aturan bisnis halaman dipertahankan.
- `assets/css/executive.css`, `login.css`, `historical.css`,
  `history_trends.css`, `simulation.css`, dan `methodology.css`: scope shell,
  heading/aktif/sidebar login, serta penghapusan deklarasi aktif yang berulang.
- `scripts/profile_app.py`, `scripts/check_interaction_performance.py`,
  `tests/prepare_interaction_browser.py`, `tests/test_presentation_performance.py`,
  `tests/test_connection_tls.py`, `tests/test_profile_isolation.py`, `.gitignore`,
  dokumen ini, dokumentasi auth/Beranda, dan checklist rencana.

Bukti valid: `docs/screenshots/interaction-performance/before-valid/` dan
`after-final/`. Folder percobaan lain tidak menjadi dasar tabel akhir.
`after-final/comparison.html` menampilkan gambar baseline/final dan urutan
transisi. JSON memuat ukuran CSS, DPR, status logout, publikasi, dan revokasi.
Screenshot memakai data sintetis, bukan angka portofolio produksi.

Persiapan fixture baru hanya untuk pengujian (membuat DB baru, bukan membersihkan
database/riwayat lama):

```powershell
$env:BI_BMT_MYSQL_TESTS='1'
$env:BI_BMT_TEST_DB='bi_bmt_test_interactions_local'
.venv/Scripts/python.exe -m tests.prepare_interaction_browser
$cfg=Get-Content tests/.interaction-browser-config.json | ConvertFrom-Json
$env:DB_NAME=$cfg.database
$env:BI_BMT_PROFILE_PHASE='after-final'
.venv/Scripts/python.exe scripts/profile_app.py
```

Di terminal lain, setelah server 8522 siap:

```powershell
$env:BI_BMT_PROFILE_PHASE='after'
.venv/Scripts/python.exe scripts/check_interaction_performance.py --url http://127.0.0.1:8522 --output docs/screenshots/interaction-performance/after-final
```

Harness memakai login nyata. Konfigurasi interaksi dipisahkan dari fixture
visual regresi agar tidak tertimpa. Kredensialnya juga memakai file khusus
`tests/.interaction-browser-secret.json`, terpisah dari `.login-browser-secret.json`
milik fixture visual lain. Keduanya diabaikan Git dan tidak ada setelah audit;
buat fixture baru sebelum mengulang harness.
Server diagnostik ini menggunakan API internal ScriptRunner untuk pengukuran
saja; aplikasi biasa tetap dijalankan dengan `streamlit run app.py`.

Keterbatasan: blank singkat isi utama pada navigasi masih ada; timing dipengaruhi
penjadwalan Windows dan profiler. Tidak mengukur seluruh kombinasi kontrol pada
setiap halaman atau sesi Chrome pengguna yang telah lama terbuka. Muat ulang
aplikasi untuk mengambil bootstrap CSS baru; tidak perlu menghapus data/cache
browser. Pemuatan/publikasi historis produksi tetap pekerjaan terpisah.

## Audit lanjutan: jeda navigasi, TLS, dan isolasi profiler

Pemeriksaan lanjutan tidak mengulang 61 regresi atau 27 layout browser yang
telah lulus. Tidak ada perubahan UI, autentikasi, rumus atau cache keuangan
pada tahap ini; screenshot dan tabel waktu di atas tetap bukti dari pengukuran
sebelumnya, bukan pengukuran baru. Tidak ada optimasi performa tambahan yang
diklaim pada tahap ini.
Workspace tidak memiliki metadata Git; peninjauan memakai file aktual, patch
perubahan, checklist rencana dan artefak verifikasi, bukan klaim hasil git diff.

### Jeda kosong

Pemeriksaan kode dan API lokal Streamlit 1.66.1 mengonfirmasi bahwa header dan
filter yang membawa metadata publikasi baru dirender setelah pembacaan akses
serta snapshot selesai. Rerun penuh antarhalaman mengganti isi halaman tujuan;
fragment membatasi rerun kontrol dalam halaman dan tidak mempertahankan badan
halaman lain saat navigasi resmi. Skeleton/spinner context manager menunda
indikator; spinner memiliki delay internal 500 ms yang tidak menjadi parameter
publik. Menambahnya tidak mengurangi waktu baca dan belum terbukti membantu
jeda singkat yang direkam. Tidak mengubah delay internal framework.

Judul statis dapat dirender lebih awal, tetapi hanya mengisi sebagian ruang
kosong dan tidak membuat data siap lebih cepat. Menyisakan seluruh badan lama
berisiko memperlihatkan publikasi/cakupan halaman sebelumnya selama permintaan
baru. Perubahan lebih luas ke slot konten persisten/fragment perlu memisahkan
header statis, metadata publikasi, kontrol, dan hasil di sembilan halaman,
serta menguji ulang guard, dialog, state widget, dan konsistensi versi.
Refactor tersebut belum dilakukan; jeda kosong singkat tetap keterbatasan
yang terlihat pada urutan frame. Tidak menambahkan overlay, delay, atau data lama.

### TLS: kebijakan aktual dan mode terverifikasi

Versi driver yang diperiksa ulang adalah **PyMySQL 1.2.3**. Komentar lama yang
menyebut 2.2.8 dikoreksi. Optimasi default dibatasi pada versi driver tersebut;
versi lain kembali ke pembuat konteks milik driver, agar perubahan kebijakan
driver tidak diam-diam tertimpa optimasi.

Koneksi MySQL lokal saat audit **memakai TLS**, tetapi default PREFERRED
warisan driver memiliki `CERT_NONE` dan `check_hostname=False`. Karena itu
audit ini **tidak menyatakan sertifikat/hostname MySQL produksi sudah
terverifikasi**. Ini bukan penurunan mode oleh optimasi; tetap merupakan
keterbatasan konfigurasi lokal yang perlu diselesaikan sebelum deployment
yang memerlukan verifikasi identitas server.

`get_connection()` kini mendukung **`DB_SSL_CA`**, berisi path CA tepercaya.
Jika diisi, konteks baru dibuat melalui `ssl.create_default_context(cafile=...)`:
sertifikat wajib valid dan hostname wajib cocok dengan `DB_HOST`. Konteks
eksplisit dilewatkan ke driver tanpa optimasi default; TLS diwajibkan dan
tidak boleh fallback plaintext. CA tidak ditemukan/tidak valid menggagalkan
koneksi, bukan menonaktifkan verifikasi. Tidak ada cache konteks/koneksi atau
CA sintetis yang dipasang pada konfigurasi aplikasi.

Konfigurasi `.env` produksi tidak diubah otomatis. Aktivasi memerlukan CA yang
dipercaya operator serta sertifikat server dengan SAN/hostname yang sesuai
`DB_HOST`. Jangan mengganti hostname verification menjadi false agar koneksi
lulus. Jalur ketat diverifikasi menggunakan CA/server sintetis sementara dan
handshake TLS memory BIO; **belum diuji terhadap sertifikat MySQL produksi**.

Lima tes `tests.test_connection_tls` lulus (0,239 detik): handshake tepercaya,
penolakan hostname salah/CA tak tepercaya, kegagalan CA hilang sebelum koneksi,
penerusan konteks dari factory, dan fallback ke kebijakan driver versi lain.
Dua tes kompatibilitas TLS sebelumnya juga dijalankan karena bagian ini berubah:
kebijakan default tetap sama dan opsi eksplisit tetap didelegasikan (0,073 detik).
Dua koneksi baca-saja independen ke database pengujian berhasil, mempunyai ID
koneksi berbeda dan TLS terenkripsi; tidak ada penulisan fixture baru.

### Instrumentasi dan integritas akhir

`profile_app.py` kini mengaktifkan instrumentasi hanya melalui `main()` saat
dijalankan sebagai script. Import tidak menambal ScriptRunner atau memasang
profiler. Sebelum aktivasi, nama database divalidasi penuh dengan helper tes dan
`SELECT DATABASE()` memastikan target aktual. Nama produksi/invalid ditolak;
patch/profiler/argv dikembalikan ketika launcher berakhir. Aplikasi normal
tidak mengimpor launcher. Dua tes isolasi lulus (0,157 detik).

Konfigurasi dan kredensial interaksi mempunyai nama file sendiri, sehingga
tes visual lain tidak menimpa keduanya. Tidak membuat akun baru atau file
password baru pada audit lanjutan. Sertifikat/kunci sintetis tes TLS dibersihkan
oleh temporary-directory cleanup. Kompilasi perubahan lulus.

Fingerprint `bi_bmt` kembali cocok dengan baseline 14 tabel di atas; tujuh file
Excel raw cocok dengan baseline awal audit lanjutan. Kedua file kredensial
browser sementara tidak ada. Ringkasan bukti tambahan berada di
`after-final/resume-verification.json`. Kesiapan TLS terverifikasi pada server
lokal dan penghilangan jeda navigasi sepenuhnya tetap dinyatakan sebagai batas,
bukan hasil yang sudah tercapai.

## Kelanjutan waktu tampil dan animasi, 26–27 Oktober 2026

Lihat [PAGE_MOTION.md](PAGE_MOTION.md) untuk koneksi baca per-render,
kerangka awal, CCv2 animasi presentasi, serta waktu browser yang memisahkan
konten siap dari animasi selesai. Kebijakan TLS di atas tidak diubah.
Pemeriksaan akses tetap fresh; tidak ada cache principal/koneksi global.
Pengukuran navigasi membaik pada fixture pembanding; reset belum lebih cepat.

Race script capture ditemukan: status/elemen lama dapat terbaca sebelum
rerun baru dimulai. Capture final kini menunggu siklus baru dan memeriksa
raster, bukan hanya DOM. Bukti sah ada di
`screenshots/page-motion/paint-final-synced/`. Tidak mengklaim semua transisi
mulus atau penyebab internal artefak putih lama sudah diketahui.
