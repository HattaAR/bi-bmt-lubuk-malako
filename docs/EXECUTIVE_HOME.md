# Beranda Pimpinan

**13 November 2026:** halaman ini telah digabung dengan Kualitas menjadi
[Ringkasan Portofolio](PORTFOLIO_SUMMARY.md), tetap memakai `/pimpinan`.
Dokumen di bawah menyimpan riwayat implementasi/tes lama, bukan susunan UI
aktif. Jalankan aplikasi terkini memakai `./dev` dari root (PowerShell:
`.\dev`), termasuk middleware sesi browser.

**Pembaruan 29 Oktober 2026:** pilot redesign Beranda memakai PNG terbaru
pengguna, menggantikan referensi visual lama untuk halaman ini saja.
Lihat [HOME_REDESIGN.md](HOME_REDESIGN.md) untuk pemetaan keputusan, komposisi,
animasi, isolasi CSS, dan hasil verifikasi. Uraian referensi awal di bawah
adalah catatan implementasi sebelumnya; aturan data/snapshot tetap berlaku.

Halaman `pages/executive/home.py` memakai referensi desain UI pada pasangan
`references/pimpinan/beranda_pimpinan_bi_bmt_lubuk_malako_simplified/screen.png`
dan `code.html`, disesuaikan dengan fitur serta publikasi yang tersedia.
Login tidak diubah. Menu native hanya menunjuk halaman yang sudah tersedia.
Kualitas Portofolio tersedia pada sidebar dan tautan di panel komposisi;
lihat `docs/PORTFOLIO_QUALITY.md`. Pemantauan & Prioritas juga tersedia melalui
sidebar dan tautan Semua pemantauan; lihat `docs/MONITORING.md`.
Halaman lanjutan lainnya tetap nonaktif.
Brand sidebar, formatter Indonesia, filter, kartu, dan grafik dipusatkan pada
`src/ui/executive/layout.py`; CSS dibatasi oleh container `executive_home`.

Setiap rerun melakukan guard executive dan memanggil tindakan terlindungi.
Tindakan memeriksa ulang role sebelum/sesudah pembacaan. Tidak ada cache global.
KPI, pilihan dimensi, sumber, dan agregat kualitas data dibaca sekali dalam
transaksi READ ONLY / REPEATABLE READ yang sama. Filter dimensi digabung AND.
Reset mengembalikan kedua filter ke Semua. ID dari kamus lama direset jika
publikasi berganti; hasil lama tidak ditampilkan dengan pilihan baru.

Nominal/rasio memakai Decimal dari layanan KPI. Grafik HTML/CSS adalah visual
operasional dari hasil layanan, bukan gambar atau angka contoh. Nilai nol,
filter kosong, belum ada publikasi, serta NPF tidak tersedia dibedakan.
`npf_contracts` berasal dari jumlah kontrak KL/D/M dalam layanan yang sama.
Temuan kualitas tetap tersedia pada layanan dan dokumentasi; ringkasannya
tidak ditampilkan di bawah tabel Beranda sesuai revisi visual terbaru.

Tanggal posisi unknown ditampilkan sebagai belum dikonfirmasi. Tidak ada tren,
perbandingan periode, hitung mundur, label sehat/aman, atau skor model.
Tanggal publikasi bukan tanggal posisi. NPF dibulatkan dua desimal hanya di UI.
Tabel pada ponsel dapat digeser horizontal di dalam wadahnya.

Jalankan aplikasi normal dari root proyek:

```powershell
.venv/Scripts/python.exe -m streamlit run app.py
```

Masuk dengan akun executive yang sudah disiapkan. Admin saja tidak memiliki
akses Beranda. Tidak ada akun atau bypass autentikasi baru di aplikasi utama.

## Pengujian terisolasi

```powershell
$env:BI_BMT_MYSQL_TESTS='1'
$env:BI_BMT_TEST_DB='bi_bmt_test_login_ui_20261023_01'
.venv/Scripts/python.exe -m unittest tests.test_executive_home tests.test_active_kpis tests.test_active_kpis_cli tests.test_auth_ui tests.test_auth_actions tests.test_auth_session tests.test_login_presentation -q
```

Tes membuat database anak BARU bi_bmt_test_*; tidak memakai portofolio/akun
produksi. Tes menulis konfigurasi ID sintetis ke
`tests/executive_visual_config.json` (diabaikan Git). Untuk pemeriksaan Chrome:

```powershell
.venv/Scripts/python.exe -m streamlit run tests/executive_visual_fixture.py --server.port 8519
.venv/Scripts/python.exe scripts/check_executive_visual.py --url http://127.0.0.1:8519 --output docs/screenshots/beranda
```

Fixture browser terpisah menggunakan akun sintetis dari DB tes, guard nyata,
dan halaman aplikasi asli; bukan entrypoint deployment. Koneksi fixture
menolak nama database selain bi_bmt_test_*. Screenshot berisi data sintetis,
bukan angka rekonsiliasi produksi. Jangan menjalankan fixture di deployment.
Pemeriksaan Chrome meliputi tiga viewport, overflow, geometri kartu/label,
warna kartu utama, fokus keyboard, serta screenshot bagian atas dan detail.
AppTest menguji filter/reset dan kondisi data; tidak menggantikan inspeksi visual.

## Revisi visual terbaru — 24 Oktober 2026

Bagian ini menggantikan ukuran dan susunan tampilan pada catatan verifikasi
historis di bawah. Acuan tetap pasangan screen.png/code.html di atas. HTML
dibandingkan langsung dengan aplikasi pada 1508×1600 CSS px, DPR 1, skala
visualViewport 1. Nilai terukur HTML: sidebar 256 px, judul Inter 24 px/700,
nilai KPI Inter 30 px/800, padding kartu 24 px, tinggi kartu desktop 199 px.
CSS.getPlatformFontsForNode mengonfirmasi Inter-Bold/Inter-ExtraBold dari
font lokal pada aplikasi, serta Inter pada sidebar dan tabel; bukan fallback.

CSS komponen dikonsolidasikan: warna #134e2a dan gradasi halus kartu utama,
shadow/radius target, ikon SVG kartu lokal, badge lembut, filter rapat di kiri
dengan pemisah dan reset di kanan, segmented control abu-abu dengan pilihan
aktif putih, serta tabel dengan angka rata kanan. Selector filter mengikuti
DOM React Aria Streamlit 1.66.1; selector BaseWeb yang tidak cocok dibuang.
Profil dan logout berada pada satu baris. Login dan layanan data tidak diubah.

Halaman berakhir pada footer tabel Pembiayaan untuk Ditinjau. Catatan
Interpretasi, definisi KPI, dan informasi teknis setelahnya dihapus dari UI.
Validasi, metadata layanan, rumus, serta dokumentasi backend tetap tersedia.
Tanggal posisi unknown tetap dinyatakan di header. Halaman lanjutan nonaktif;
tautan kartu menuju bagian yang tersedia pada Beranda.

Verifikasi revisi ini:

- 17 tes tests.test_executive_home.ExecutiveHomeTests, tests.test_auth_ui,
  tests.test_login_presentation lulus pada database khusus pengujian. Mencakup
  filter/reset, pilihan grafik, konsistensi hasil layanan, kondisi kosong/nol/
  unknown, pointer publikasi, guard dan logout. Kompilasi Python lulus.
- Chrome menjalankan app.py langsung, login Argon2id akun sintetis di database
  bi_bmt_test_*, tanpa bypass. Sidebar diperiksa pada 982×776 DPR 1,25,
  1366×768, 1440×900, dan 390×844; resize, refresh, logout/login lulus.
  Saat sidebar tertutup main_x=0; saat terbuka sidebar_x=0 dan width=256,
  logo dan menu terlihat. Pada ponsel sidebar menjadi overlay.
- Browser login 1366/1440/390: tidak ada overflow horizontal, urutan keyboard,
  fokus, tampil/sembunyi password, dan deaktivasi CSS login lulus. Percobaan
  pertama skrip gagal akibat penantian reload DOM; setelah penantiannya
  diperbaiki, pemeriksaan ulang lulus. Bukan kegagalan autentikasi aplikasi.
- Screenshot dan pengukuran: docs/screenshots/home-refinement/. app-full-1508
  adalah seluruh halaman pada 1508×1600 DPR 1. app-full-982 mempertahankan
  lebar 982/DPR 1,25 dengan viewport ditinggikan 2000 untuk seluruh halaman;
  screenshot app-982-open/closed memakai tinggi asli 776.
- Fingerprint seluruh isi bi_bmt identik dengan baseline sebelum revisi.
  Tidak ada akun, publikasi, atau data produksi yang ditulis.

scripts/check_home_refinement.py membandingkan aplikasi dengan server lokal
scripts/serve_reference.py. Server referensi memakai HTML asli dengan URL
aset saja diarahkan lokal: logo, Inter, dan salinan CDN Tailwind (termasuk query
plugins=forms,container-queries) pada tests/.reference-tailwind.js yang diabaikan
Git. Bukan dependensi aplikasi atau perubahan stack. Kredensial sintetis
sementara dihapus setelah pemeriksaan.

Perbedaan tersisa: dropdown, segmented control, dan ikon navigasi memakai
komponen native Streamlit sehingga tidak identik piksel dengan SVG HTML;
jumlah/panjang isi tabel dan batang mengikuti data, bukan angka ilustrasi.
Kontrol halaman yang belum tersedia tetap nonaktif. Catatan kebijakan target,
status ambang, serta label Data ilustrasi sengaja tidak disalin. Screenshot
browser memakai data sintetis; tidak membuktikan UAT sesi Chrome pengguna.

## Riwayat verifikasi — 23 Oktober 2026

- Paket tes awal Beranda/KPI/auth: 55 eksekusi lulus; sebagian kelas fixture
  yang diimpor ikut ditemukan unittest. Regresi ETL/publikasi: 41 lulus.
- Setelah perubahan path navigasi: 34 eksekusi auth/UI/KPI lulus.
  Setelah penyempurnaan presentasi: lima tes khusus Beranda lulus.
  Tidak menjumlahkan eksekusi ulang tersebut sebagai jumlah tes unik.
- Kompilasi app.py, src, pages, tests, scripts lulus. Startup aplikasi asli
  pada port sementara 8520 dan health HTTP 200 diverifikasi.
- Chrome headless/CDP, bukan AppTest: ketiga viewport 1366×768, 1440×900,
  390×844 lulus, termasuk tema hijau, fokus, geometri dan overflow.
  Screenshot atas/detail diperiksa; font lokal dan nominal skala miliaran
  memakai data sintetis. Regresi visual login juga lulus pada tiga viewport.
- Publikasi aktual dibaca melalui current_publications: publikasi 1, dataset
  34, kamus 33; tanggal posisi NULL/unknown. Sumber 1.XLS/SQLRESULT,
  kamus SQLRESULT1.XLS/SQLRESULT1; empat warning tetap tersimpan.
- Rekonsiliasi tanpa filter: 427 kontrak; outstanding Rp6.497.629.974,00;
  tunggakan Rp213.735.116,00; menunggak 62; KL+D+M 27;
  outstanding KL+D+M Rp260.089.849,00; NPF 4,002841806023717…%.
  Sesuai pembanding pengguna. Kategori L=400, KL=6, D=9, M=12.
- Digest isi seluruh tabel bi_bmt identik sebelum/sesudah:
  17451e2368b46fc8379bb2882362369463d0a070e585107aa3bab4aca31324fb.
  Tidak ada akun, publikasi, sumber Excel, atau data produksi yang diubah.

Batas verifikasi: Chrome headless dan AppTest; belum UAT pimpinan,
pembaca layar, Firefox, Safari, atau perangkat ponsel fisik. Screenshot
berasal dari fixture sintetis, bukan sesi akun produksi.

## Penyelarasan referensi desain UI — 23 Oktober 2026

Susunan kini mengikuti gambar/HTML Beranda yang disebut di atas: sidebar 256 px,
header dan filter ringkas, tiga kartu (outstanding, tunggakan, NPF), komposisi
kolektibilitas, lalu tabel Pembiayaan untuk Ditinjau. Jumlah kontrak aktif menjadi
badge kartu outstanding. Kontrak menunggak dan KL/D/M tetap dua ukuran berbeda.
Angka kartu nominal menggunakan juta/miliar dengan dua desimal; tooltip menyimpan
nominal penuh, sedangkan grafik/rincian memakai nominal penuh. Tidak ada angka
contoh yang dimasukkan ke layanan/UI produksi.

Sidebar memakai navigasi native untuk halaman yang tersedia, pencarian menu,
identitas dari sesi, dan logout existing. Delapan halaman pimpinan berikutnya
nonaktif dengan tooltip belum tersedia; akun dua role tetap memiliki tautan
halaman admin yang sudah diotorisasi. Tautan kartu menggulir ke bagian komposisi
atau tinjauan pada halaman yang sama. Toggle Jumlah Kontrak/Outstanding hanya
mengubah ukuran batang dan tidak mengubah filter maupun KPI.

`src/database/active_review.py` membaca empat kontrak teratas dengan aturan
`tunggakan pokok > 0 OR kolektibilitas IN (KL,D,M)`. Urutan: tunggakan menurun,
outstanding menurun, lalu ID fakta menaik. Tiap fakta muncul sekali meskipun
memenuhi kedua kondisi. Tidak ada join transaksi. Query memakai ID publikasi
serta filter dari transaksi READ ONLY / REPEATABLE READ milik layanan KPI;
COUNT dan baris tinjauan memakai snapshot yang sama. Kode tampilan
`PB-{dataset_id}-{fact_id}` bersifat anonim dan unik per versi, bukan rekening.
Kolom rekening asli tidak dibaca. Tanggal jatuh tempo analitik NULL ditampilkan
sebagai tanda pisah; tidak ada koreksi tahun atau hitung mundur. Tanggal posisi
unknown tetap ditampilkan sebagai belum dikonfirmasi.

Halaman pemantauan/detail lengkap belum diimplementasikan: tombol navigasinya
nonaktif, bukan tautan kosong. Tidak ditambahkan prediksi atau tren. Catatan
interpretasi menggantikan catatan model pada referensi karena model belum
terintegrasi. Tabel lebar memakai scroll lokal pada ponsel.

Hasil verifikasi revisi:

- 33 tes Beranda/KPI/auth/guard/sesi/presentasi lulus, kemudian satu tes
  tambahan sidebar (pencarian, menu disabled, logout) lulus. Semua fixture
  ditulis di database anak baru bi_bmt_test_*. Kegagalan awal filter karena
  label dimensi duplikat sudah diperbaiki dan diuji ulang; label dibedakan
  dengan ID hanya jika nama sama.
- Chrome/CDP lulus pada 1366×768, 1440×900, 390×844; screenshot atas/detail
  diperiksa visual. Tidak ada overflow halaman; tabel menggulir lokal.
  Tautan kartu benar-benar menggulir ke tinjauan. Toggle dan filter memakai
  widget native; delapan menu belum tersedia tetap disabled.
- Screenshot `beranda-reference-comparison.png` diambil pada 1508×1600,
  sama dengan ukuran screen.png referensi. Inspeksi memperbaiki kontras
  menu aktif, perataan ikon/menu, warna toggle native, proporsi tiga kartu,
  jarak komposisi/tabel, dan filter horizontal ringkas.
- Browser login asli lulus pada tiga viewport; perubahan tidak mengubah
  CSS atau desain login. Kompilasi seluruh app/src/pages/tests/scripts lulus.
- Rekonsiliasi produksi baca-saja tetap publikasi 1/dataset 34/kamus 33,
  427 kontrak, outstanding Rp6.497.629.974,00, tunggakan Rp213.735.116,00,
  NPF 4,002841806…%. Aturan tinjauan: 62 kontrak, empat baris awal unik.
  Tidak membaca/menampilkan nomor rekening. Fingerprint seluruh isi bi_bmt
  tetap identik dengan awal pekerjaan (digest pada bagian verifikasi di atas).

Batas visual: widget filter/toggle dan sidebar memakai Streamlit native,
bukan salinan DOM HTML referensi. Screenshot fixture sintetis berisi tiga
baris tinjauan; produksi memiliki empat baris preview. Belum UAT pimpinan,
Firefox/Safari, pembaca layar, atau perangkat fisik. Halaman detail dan
pemantauan lengkap belum tersedia dan tetap nonaktif.
- Uji klik Chrome pada 390×844 memastikan tombol native Expand sidebar
  membuka navigasi dan Collapse sidebar menutupnya; screenshot menu ponsel
  tersimpan sebagai `beranda-menu-390x844.png`.

## Penyempurnaan target dan transisi login

Gambar target terlampir dari folder Downloads cocok dengan pasangan referensi
proyek yang sama. Sidebar desktop kini dimulai expanded (konfigurasi native),
lebar 300 px mengikuti target terbaru. Detail file dan ID publikasi/dataset/kamus
hanya muncul dalam expander Sumber & kualitas data. Placeholder filter ditetapkan
Semua Marketing/Semua Sektor, termasuk nilai None. Aturan selector CSS yang
berulang dikonsolidasikan; tidak memakai zoom maupun transform scale.

Verifikasi revisi ini: 16 tes Beranda/auth UI lulus, kompilasi lulus. Browser
Chrome/CDP menjalankan form login asli dengan akun sintetis Argon2id pada DB tes
melalui entrypoint terisolasi tests/login_to_home_visual_fixture.py, kemudian
memeriksa sidebar terlihat dan selector CSS login tidak aktif di Beranda.
Ketiga viewport lulus; pada 1440×900 kartu setinggi 248 px dan mulai y=214 px,
sesuai proporsi target. Screenshot perbandingan 1508×1600 diperiksa visual.
Pembukaan/penutupan sidebar ponsel, tautan kartu, dan fokus juga lulus.
Digest bi_bmt identik sebelum/sesudah. Kredensial sintetis sementara dipakai
hanya oleh browser test dan dihapus setelah pengujian; tidak ditampilkan di log.
Batas: widget native tidak identik piksel dengan HTML; halaman lanjutan tetap
nonaktif. Tidak ada UAT atau pemeriksaan perangkat ponsel fisik.

## Audit ketidaksesuaian sesi browser aktual

Port 8501: PID pekerja 12064, parent venv 15496, command
`.venv\Scripts\python.exe -m streamlit run app.py`; cwd dibaca melalui API
Windows dan menunjuk root proyek ini. Interpreter pekerja D:\anaconda3\python.exe
sesuai home/executable pada pyvenv.cfg; bukan bukti salah environment.
Proses tersebut tidak dihentikan. Tidak ada Chrome dengan remote-debugging
pada sesi pengguna, sehingga DOM sesi terautentikasi yang bermasalah belum
bisa diinspeksi langsung.

Pengujian baru menjalankan app.py LANGSUNG pada port 8522 dengan DB_NAME
bi_bmt_test_* yang divalidasi, bukan runpy/wrapper/patch autentikasi. Login
Argon2id memakai akun sintetis di DB tes. Login pertama, refresh lalu login,
dan logout/login kembali selesai; logo termuat, menu Beranda dirender,
ancestor tidak display:none/visibility:hidden/opacity:0, dan CSS login tidak
aktif. Screenshot dan computed styles disimpan pada
`docs/screenshots/beranda-debug/direct-app-diagnostics.json`.

Pada viewport CSS 1508×1600, DPR 1, skala visualViewport 1: sidebar 300 CSS px,
kartu 248 CSS px. Pada 1536×780, DPR 1,25: screenshot menjadi 1920×975 piksel,
sidebar 375 piksel fisik dan kartu 310 piksel fisik. Ini mereproduksi BESAR
komponen pada screenshot pengguna; sidebar kosong belum tereproduksi. DPR
1,25 tidak membuktikan apakah sumbernya zoom Chrome atau scaling OS pengguna.
Tidak ada bukti cache sebagai penyebab. Tidak ada CSS/kode aplikasi yang
berubah pada audit ini, dan tidak mengklaim sidebar sesi pengguna sudah pulih.

Untuk mengambil bukti dari sesi bermasalah, jalankan isi
`scripts/diagnose_sidebar.js` di Console DevTools. Hasilnya hanya viewport,
DPR, ukuran/display/visibility/opacity, parent tersembunyi, deteksi tertutup,
dan jumlah menu; tidak memuat identitas, rekening, atau kredensial.
Sesi Chrome pengguna masih perlu diperiksa dengan hasil diagnostik tersebut.

## Perbaikan sidebar tertutup — 24 Oktober 2026

Penyebab sudah direproduksi pada app.py langsung (akun sintetis, DB_NAME khusus
bi_bmt_test_*), viewport 982×776 CSS px, DPR 1,25. Aturan lama memaksa sidebar
width/min-width 300 px saat native state data-collapsed=true. Native Streamlit
memindahkan sidebar ke x=-300, tetapi lebar flex 300 px tetap terpesan. Hasil
reproduksi: main_x=300 dan filter_x=332, sesuai hasil browser pengguna.
Reproduksi hanya menyisipkan aturan lama di browser pengujian, lalu melepasnya;
tidak mengubah server/data produksi.

CSS executive.css kini mengikat lebar 300 hanya saat data-collapsed=false;
saat true, width/min-width nol sehingga main_x=0 dan filter_x=32. Header/tombol
native tetap tersedia saat tertutup, termasuk desktop. Padding atas menjaga
breadcrumb tidak tertutup header. Aturan mobile yang berulang dirapikan.
Tidak mengubah login, app.py, autentikasi, rumus KPI, maupun layanan database.

Grid kartu menggunakan lebar minimum 260 px dan auto-fit terhadap ruang konten,
bukan memaksakan tiga kolom. Container query filter pada lebar konten <=760 px
membungkus kolom dan memindahkan label di atas kontrol agar tidak bertabrakan.
Pada viewport 982, sidebar terbuka menghasilkan dua kolom (kartu 296 px),
tertutup menghasilkan tiga kolom (292 px). Tinggi kartu pada fixture 248 px.
Pada desktop 1366/1440 sidebar terbuka tetap tiga kartu sesuai referensi.
Ponsel 390 memakai satu kolom dan sidebar overlay native.

Verifikasi: 17 tes Beranda/auth UI/presentasi login lulus pada database tes;
kompilasi lulus. scripts/check_sidebar_layout.py menguji app.py sebenarnya
(tanpa wrapper autentikasi), kondisi sebelum/sesudah, logo termuat, menu benar-
benar terlihat via hit testing, tombol pembuka, filter dalam kolom, ukuran dan
posisi kartu, resize empat viewport, refresh/login, logout/login. Screenshot
memakai data sintetis; tidak menampilkan akun atau portofolio produksi.
JSON hasil: docs/screenshots/sidebar-fix/sidebar-measurements.json.
DPR 1,25 pada 982×776 menghasilkan screenshot sekitar 1228×970 piksel fisik;
angka CSS dan piksel gambar sengaja dibedakan. Tidak memakai zoom/scale CSS.
Fingerprint seluruh isi bi_bmt identik dengan baseline audit sebelumnya.

Perbaikan ini menggantikan kesimpulan audit sebelumnya bahwa sidebar kosong
belum tereproduksi. Reproduksi dan perbaikan kini terverifikasi di lingkungan
tes; sesi pengguna yang sudah terbuka perlu memuat ulang CSS melalui rerun
atau reload/login. Tidak perlu mengganti akun atau menghapus cache/data.

## Audit sidebar dan interaksi — 26 Oktober 2026

Bootstrap CSS bersama dipindahkan ke entrypoint sebelum sidebar/auth I/O;
heading kelompok kini memiliki geometri sendiri dan sorotan mengikuti halaman
pilihan navigasi resmi. Login setelah logout kembali memenuhi viewport.
Cache hanya untuk aset presentasi lokal yang berversi, tanpa cache data akun
atau hasil KPI. Hasil browser tiga viewport, timing sebelum/sesudah, regresi,
dan batas transisi dicatat pada [audit interaksi](EXECUTIVE_INTERACTIONS.md).
