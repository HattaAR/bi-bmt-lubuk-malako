# Waktu tampil dan animasi pimpinan

17 November 2026 — Marketing tahap kelima memakai penanda stage yang sama:
entry dua panel dan batang horizontal union kontrak/rasio tunggakan, bukan
dot plot NPF legacy. Tidak ada perubahan `assets/js/motion.js`, observer atau
controller. Pilihan marketing hanya mengubah ringkasan/sorotan, tanpa replay
grafik; reset dari cakupan kosong menggerakkan kembali enam batang positif
fixture. RAF/WAAPI, reduced-motion (nol event start), keyboard dan tiga viewport
diperiksa pada aplikasi asli. Empat halaman yang diverifikasi 16 November di
bawah dipertahankan. Bukti: `marketing-stage5/browser/final/{browser.json,
entry-motion.json,reduced-motion.json,empty-reset.json}` di docs/screenshots.

Pembaruan **16 November 2026 — empat halaman revisi** (menggantikan daftar
visual lama di bawah untuk halaman tersebut):

| Halaman | Perilaku yang diperiksa pada aplikasi asli |
|---|---|
| Ringkasan Portofolio | Entry KPI/panel, counter final aksesibel, sepuluh batang pada fixture (termasuk UNKNOWN); scroll/rerun detail sumber tidak replay; kosong → reset kembali menggerakkan sepuluh batang. |
| Pemantauan Pembiayaan | Satu entry daftar per kunjungan, detail native fade 220 ms; tab/pagination tanpa cascade baris. Hasil simulasi fade/pergeseran 240 ms setelah Hitung; input identik tidak replay, perubahan input menghapus hasil lama. |
| Jatuh Tempo Pembiayaan | Entry tiga kartu dan dua panel, reveal horizontal distribusi dan keseluruhan track bertumpuk (proporsi segmen final tetap); kosong → reset menggerakkan kembali 12 batang fixture. Posisi unknown tetap tanpa hasil/animasi data palsu. |
| Konsentrasi Portofolio | Dua panel + reveal batang per kelompok/dimensi; geometri yang tidak berubah tidak replay. Cakupan kosong membersihkan ingatan visual kelompok yang sudah hilang, sehingga keempat batang fixture bergerak kembali setelah reset. |

Implementasi memakai **controller, MutationObserver/IntersectionObserver, RAF
dan WAAPI yang sudah ada**. Penanda `data-bmt-stage`, root/visual key dan
geometri mengikat animasi ke snapshot/filter/kelompok; bukan state bisnis.
Panel/kartu stage 240 ms, batang 500 ms, counter Ringkasan 760 ms. Stagger
kartu maksimal 80 ms; tidak menunggu efek untuk mengaktifkan kontrol. Feedback
warna tombol/tab/link 120 ms, scoped empat halaman/detail, tanpa transisi
ukuran atau outline. Tabel/jadwal tetap statis. Tutup dialog tetap native,
tanpa exit-delay buatan.

**Portal simulasi:** script `st.html` identik tidak selalu dieksekusi lagi pada
rerun fragment dialog. Render signal CCv2 ringan memakai registrasi komponen
yang sama dan hanya memanggil `BMTMotion.present()` pada body detail. Signal
tidak memasang/mengambil alih/dispose controller, tidak menambah observer,
listener atau pemicu rerun, dan signature memuat identitas kunjungan/record/
publikasi/skenario. Batas DOM telah dibuktikan di browser, bukan asumsi iframe.

**Bukti 16 November:** `docs/screenshots/four-page-motion/final/browser.json`
memuat alur simulasi dan empty-reset Konsentrasi;
`review.json` memuat 12 pengamatan halaman × viewport (1366×768, 1440×900,
982×776 DPR 1,25), scroll berulang, fokus 2 px teal, dimensi, drilldown,
reset ketika animasi aktif (dua pekerjaan lama dibatalkan), reduced-motion
empat halaman + detail/hasil simulasi, logout kembali ke layout login, dan regresi
animasi Marketing tanpa perubahan halaman itu. `data-review.json` menutup
empty-reset Ringkasan/Jatuh Tempo, tautan kelompok dua kontrak, dan pergantian
record tanpa skenario lama. RAF mencatat computed transform/opacity WAAPI;
klaim gerak tidak didasarkan hanya screenshot. Angka final sama dengan literal
server, dan reduced-motion menghasilkan nol event start serta konten terbaca.
Fallback controller hilang diperiksa eksplisit pada Ringkasan; markup halaman
lain juga menyimpan bentuk final tanpa CSS awal tersembunyi.

Tes: 16 Python terdahulu tetap menjadi bukti, ditambah satu kasus empty-scope
baru = **17 tes Python unik**, bukan menjumlahkan eksekusi ulang. Sembilan tes
presentasi/helper dan satu regresi dialog yang terdampak CCv2 dijalankan ulang
setelah perubahan terakhir; semuanya lulus. Tes Node render signal lulus
(controller tetap sama, tidak dispose, signal aman ketika controller hilang).
Syntax JS, kompilasi Python dan whitespace diff terkait juga lulus.

Harness browser diperbaiki terpisah dari aplikasi: scroll dibatasi wadah dialog,
menunggu scroll wheel benar-benar berhenti, tombol dipilih menurut nama tindakan
(bukan button pertama yang ternyata pembuka dropdown), dan versi JS server
dicocokkan dengan hash aset saat ini. Memilih opsi yang sama tidak dianggap
harus menghasilkan rerun. Kembali ke dimensi dengan geometri identik memang
tidak diharuskan mengulang reveal. Log kegagalan lama dipertahankan sebagai jejak;
hasil penutup adalah tiga JSON di atas.

Rekaman `final/four-pages-motion.gif` berhasil didekode sampai frame terakhir:
GIF **tersampel**, 18 frame tersimpan dari 48 capture, durasi sekitar 11,5 detik
dengan interval capture aktual, bukan video real-time/60 fps. Frame identik dapat
digabung encoder. Bukti RAF lebih rinci untuk memeriksa gerak/simulasi. Tidak
ada klaim kesamaan persis dengan video lama atau peningkatan waktu muat; sela
rerun native Streamlit masih dapat terlihat dan tidak ditutupi overlay/delay.
Tidak mengulang audit kinerja, model, atau seluruh halaman di luar dampak ini.

Untuk meninjau, jalankan ` .\dev ` dari root proyek dan buka empat menu pimpinan.
Jika proses lama masih memuat komponen JS sebelumnya, pengguna dapat Ctrl+C
dan menjalankan ` .\dev ` kembali; tugas ini tidak menghentikan server pengguna.

Penutupan integritas: fingerprint produksi, 77 berkas terlindungi (termasuk
raw, model/bukti, dependensi, konfigurasi privat, dev.cmd dan launcher), serta
staging cocok dengan baseline awal tugas. Tiga akun browser dan akun pada
empat DB unit pengujian dinonaktifkan/hash password dikosongkan; secret browser
dihapus. Server fixture port 37035 dihentikan setelah command line diverifikasi;
DB dan bukti dipertahankan, akun demo/server pengguna tidak disentuh.
Laporan: `docs/screenshots/four-page-motion/integrity-after.json`.

Bagian berikut merupakan **riwayat pengukuran/visual sebelum revisi halaman**.

Pembaruan 29 Oktober 2026: ritme khusus Beranda kini mengikuti
[HOME_MOTION.md](HOME_MOTION.md). Controller tetap tunggal; pengukuran dan
perilaku legacy halaman lain di bawah merupakan catatan tahap sebelumnya.

Redesign Kualitas 29 Oktober memakai controller yang sama dengan opt-in
`quality`: reveal donut dan batang horizontal; scope metrik hanya donut/total.
NPF/tunggakan mengikuti scope publikasi/filter. Tidak menambah observer atau
controller. Bukti dan batas rekaman: [PORTFOLIO_QUALITY.md](PORTFOLIO_QUALITY.md).

Pemantauan terbaru memakai opt-in `monitor`: satu entry tabel 180 ms per
kunjungan, detail 220 ms; tanpa counter/cascade baris. Portal dialog didaftarkan
eksplisit ke controller yang sama. Data/filter/pagination tidak mengulang entry;
reduced-motion tetap final langsung. Bukti: [MONITORING_REDESIGN.md](MONITORING_REDESIGN.md).

Pengukuran 26 Oktober, verifikasi capture akhir 27 Oktober 2026 melalui
`app.py` asli, Streamlit 1.66.1 dan
Chrome 155.0.8059.86. Seluruh akun, pergantian role/publikasi, serta fixture
berada di database pengujian. Angka pada bukti visual adalah data sintetis,
bukan portofolio BMT. Referensi desain UI dan rumus bisnis dipertahankan.

## Perubahan dan penyebab yang dibuktikan

Satu render Beranda sebelumnya membuat lima koneksi fisik untuk lima
pemanggilan layanan/guard. `read_session()` kini meminjamkan satu koneksi
secara berurutan selama isi halaman; pemeriksaan identitas pada entry point
tetap independen. Profil render normal menunjukkan dua koneksi fisik,
lima checkout, dan empat pemanggilan `read_principal`: pemeriksaan akses
tidak dikurangi. Setiap lease melakukan rollback agar guard berikutnya
memulai transaksi baru. Snapshot layanan tetap ditetapkan dalam transaksi
pembaca yang sama.

Scope menggunakan `ContextVar`, identitas thread dan status selesai;
lease bersamaan/nested atau konteks di thread lain memperoleh koneksi baru.
Metode lease memeriksa thread juga ketika dipanggil melalui referensi metode
yang telah disimpan. Koneksi fisik ditutup dalam `finally`, termasuk saat
rerun/stop/error. Tidak ada cache koneksi, principal, password atau role.
Pemanggilan dengan database eksplisit melewati peminjaman. Kode pembentuk
konteks TLS, opsi CA dan verifikasi hostname tidak diubah pada pekerjaan ini;
batas konfigurasi TLS lokal tetap mengikuti `EXECUTIVE_INTERACTIONS.md`.

Kerangka judul/ruang hasil dikirim sebelum sidebar dan query halaman,
kemudian dibersihkan ketika hasil siap atau terjadi kegagalan. Tidak memakai
angka nol atau hasil lama sebagai placeholder. Median kemunculan kerangka
pada pengukuran akhir sekitar 143–241 ms sejak klik. Ini belum berarti semua
grafik/komponen async sudah siap pada saat kerangka dibersihkan.

Bootstrap lewat `st.html` sebelumnya tidak muncul sebagai script pada DOM
browser, meskipun flag JavaScript terdapat pada pesan server. Pengendali
dipindah ke API resmi CCv2 `st.components.v2.component`, dengan
`isolate_styles=False`. Batas DOM diperiksa langsung: ownerDocument sama,
root bertipe document (9), `stMain` dapat dijangkau dan bukan iframe.
Tidak mengandalkan asumsi bahwa komponen terisolasi dapat menjangkau induk.

## Perilaku animasi

Pengendali lokal bersama menggunakan RAF/Web Animations API selama 500 ms,
ease-out, tanpa query, network request atau rerun per frame. Fingerprint
mencakup publikasi, dataset, kamus, filter, kelompok, metrik dan isi visual.
Hover, sorotan lokal dan rerun tanpa perubahan tidak mengulang animasi.
Pergantian halaman/hasil membatalkan pekerjaan sebelumnya; token route,
snapshot dan node mencegah frame lama menulis ke hasil baru. Observer,
listener dan RAF dibersihkan pada unmount/logout. Visual di bawah viewport
dapat mulai ketika terlihat.

Persentase utama mulai dari nol hanya setelah data tersedia. Nilai akhirnya
adalah literal terformat dari server, bukan hasil pembulatan JS yang berbeda.
Pembaca layar mendapat nilai final statis; angka antara `aria-hidden`.
Reduced-motion langsung menampilkan nilai final dan menghentikan pekerjaan
yang sedang berjalan. Tabel nominal/persentase tidak dianimasikan.

| Halaman | Visual yang tersedia dan diverifikasi |
|---|---|
| Beranda | Counter NPF, fade kartu, batang komposisi tumbuh dari kiri |
| Kualitas Portofolio | Counter NPF, fade kartu, reveal dua batang komposisi; lebar kategori tetap |
| Konsentrasi | Counter porsi kelompok, fade treemap dengan geometri bidang tetap |
| Marketing | Counter NPF gabungan, dot fade pada posisi final, batang tunggakan tumbuh dari kiri |
| Historis | Counter persentase, batang durasi tumbuh dari bawah; fixture historis sintetis |
| Simulasi | Fade hasil, batang perbandingan tumbuh dari kiri; nominal/jadwal tetap |
| Pemantauan, Riwayat & Tren, Model & Metodologi | Kerangka awal; tidak menambahkan animasi atau angka grafik yang datanya tidak tersedia |

Tidak ada garis atau donut/pie berbasis data yang tersedia pada halaman
ini; tidak membuatnya hanya untuk mendemonstrasikan animasi. Publikasi
historis produksi tetap pekerjaan terpisah. Tren tetap nonaktif sampai
tanggal posisi dan kesebandingan cakupan dapat dibuktikan.

## Pengukuran browser

Median **5 sampel per tindakan**, setelah pemanasan, fixture 427 kontrak
yang sama, Chrome/launcher profiler yang sama, 1440×900 CSS px, DPR 1,
zoom/visualViewport scale 1. Pengukuran melalui login native dan navigasi
resmi `app.py`, bukan halaman pengganti. Urutan scroll otomatis yang sama
membuat KPI, grafik lalu tabel terlihat; timestamp diambil setelah dua frame
terlukis dan handler kontrol tersedia. Kolom tabel mencakup scroll ini,
bukan klaim ketiganya terlihat sekaligus pada layar. Tidak ada suite lain
yang dijalankan bersamaan saat sampel waktu akhir.

| Tindakan | KPI awal → akhir | Grafik awal → akhir | Tabel siap awal → akhir | Animasi selesai akhir |
|---|---:|---:|---:|---:|
| Kualitas | 775,9 → 667,7 | 808,1 → 710,7 | 842,3 → 725,8 | 1190,4 |
| Beranda | 777,1 → 700,5 | 800,5 → 746,4 | 832,6 → 771,3 | 1215,0 |
| Konsentrasi | 701,6 → 660,9 | 734,6 → 690,1 | 770,0 → 725,7 | 1173,9 |
| Marketing | 691,7 → 653,7 | 725,0 → 686,7 | 759,3 → 721,6 | 1170,8 |
| Historis | 744,7 → 692,6 | 770,7 → 710,9 | 804,5 → 744,7 | 1194,4 |
| Filter | 771,0 → 734,9 | 791,4 → 752,8 | 826,1 → 785,8 | 1247,0 |
| Reset | 694,7 → 714,2 | 720,8 → 735,2 | 746,0 → 763,4 | 1246,3 |

Seluruh waktu dalam ms sejak klik; akhir animasi terpisah dari konten siap.
Kontrol dapat digunakan selama animasi. Reset **tidak lebih cepat**: median
tabel bertambah 17,4 ms (2,3%). Lima navigasi turun sekitar 5–14%; ukuran
sampel kecil dan variasi Windows/profiler tetap ada. Ini bukan SLA atau
pengukuran koneksi pertama/browser dingin. Berkas final yang sah:
`screenshots/page-motion/before/timings.json`, `final/timings.json` dan
`final/browser-checks.json`. Folder `after*`/`probe*` adalah percobaan
debugging sebelumnya dan bukan hasil penerimaan akhir.

## Pemeriksaan terarah

- Delapan tes `tests.test_read_session` lulus setelah pemeriksaan metode
  lintas thread ditambahkan; empat `tests.test_page_motion` lulus.
- Tiga `tests.test_read_session_mysql` lulus pada database khusus tes:
  guard tetap fresh, pencabutan role dalam render yang sama, snapshot
  lama konsisten selama pemuatan lalu publikasi baru terbaca berikutnya.
- Regresi terarah: tiga tes AuthUI (admin/logout, expiry/revocation/sesi
  independen, guard halaman langsung), dua Beranda (filter/reset dan
  empty/zero/unknown), satu Kualitas (filter/reset) dan satu Simulasi
  (invalidasi hasil saat input/kontrak/publikasi berubah) lulus. Tes
  Kualitas yang semula gagal membuat tempfile di sandbox diulang sendiri
  di lingkungan yang mendukung tempfile, lalu lulus. Suite 61 tes lama
  tidak diulang. Sebelumnya 21 tes KPI/AuthMySQL ikut terjalankan melalui
  import kelas fixture dan lulus; import diperbaiki agar tidak ikut lagi.
- Browser: 27 kombinasi sembilan halaman × tiga viewport
  (1366×768, 1440×900 DPR 1, 982×776 DPR 1,25); tanpa overflow halaman,
  logo 40 CSS px dan dua heading kelompok sidebar terukur. Buka/tutup
  sidebar diperiksa di ketiganya. Ukuran PNG DPR 1,25 berbeda dari viewport.
- Lima belas pemeriksaan interaksi/lifecycle pada
  `interactions-final/browser-checks.json` lulus: counter intermediate dan
  final, proporsi komposisi, sorotan saat animasi, tidak replay pada hover/
  rerun sama, filter cepat/reset, pergantian metrik bolak-balik, drilldown
  marketing dibandingkan layanan, publikasi berubah termasuk kategori
  unknown tanpa angka palsu, pencabutan role, logout/login, reduced-motion,
  serta simulasi 31-Jan → 29-Feb → 31-Mar 2024.
- Bukti frame memeriksa computed transform/opacity dan posisi/geometri,
  bukan sekadar jumlah pemanggilan animasi. Komposisi tidak berubah lebar
  segmennya; dot tidak bergeser; luas treemap tetap. Konsol error kosong.
- Kompilasi Python dan `node --check assets/js/motion.js` lulus.

Perintah terarah (MySQL membuat database tes sendiri):

```powershell
.venv/Scripts/python.exe -m unittest tests.test_read_session tests.test_page_motion
$env:BI_BMT_MYSQL_TESTS = '1'
.venv/Scripts/python.exe -m unittest tests.test_read_session_mysql
```

Browser memakai launcher profiler yang hanya mengizinkan database tes;
akun sintetis dan metadata fixture harus disiapkan melalui helper pengujian
yang sudah ada. Script tidak menyediakan bypass autentikasi aplikasi utama.
Tidak menyimpan ulang password dalam perintah atau dokumentasi. Kredensial
browser sementara dibersihkan setelah audit; script browser tidak dapat
dijalankan ulang tanpa fixture/kredensial tes baru yang sah.

## Bukti visual dan batas

### Sidebar: temuan lanjutan 27 Oktober

Capture lama memperlihatkan sebagian sidebar putih, tetapi snapshot DOM
menunjukkan logo/teks berada di dalam viewport, tidak terpotong/tertutup,
opacity 1 dan warna teks normal. Resize viewport memulihkan raster pada
percobaan lama. Percobaan berikutnya tanpa resize juga terlukis lengkap;
perbandingan aktivasi tab tidak membuktikan bahwa tab latar penyebabnya.
Karena itu **tidak menyimpulkan bug Chrome/GPU tertentu atau masalah cache**.

Defek sinkronisasi script terbukti terpisah: sesudah klik, selector hasil
lama dan status `notRunning` masih dapat memenuhi predicate sebelum rerun
baru mulai. Salah satu screenshot berlabel final ternyata masih menampilkan
kerangka loading. Pada logout, input password dapat muncul ketika status
masih `running` dan node sidebar lama belum dibuang. Keberadaan DOM maupun
status Python yang terbaca sebelum klik bukan bukti halaman final.

`check_motion_finish.py` sekarang mengamati siklus **running → notRunning
yang baru**, menolak hasil stale dan kerangka loading, menunggu font/dua
paint browser, lalu memeriksa ulang kesiapan setelah capture. Logo, merek,
menu Beranda dan kedua heading diperiksa pada piksel PNG sesuai DPR,
hit-test, clipping dan seluruh ancestor yang tersembunyi. Tidak menyuntik
CSS, me-resize untuk memaksa repaint, menambah delay aplikasi, atau mengubah
sidebar/login. Foreground diperjelas untuk capture final, tanpa klaim bahwa
aktivasi tab menyelesaikan penyebab internal capture lama.

Delapan belas capture tersinkronisasi (Beranda/Kualitas/Konsentrasi × tiga
viewport × normal/reduced-motion) lulus raster dan pemeriksaan hasil siap,
tanpa overflow. Tidak ada Web Animation yang menargetkan sidebar. Logout
final tidak mempunyai runtime animasi, node sidebar, angka animasi atau
offset kiri. Tiga tes `tests.test_motion_capture` lulus: raster putih tetap
ditolak walaupun rect DOM valid, koordinat DPR digunakan, dan rect di luar
gambar ditolak. Import helper diperbaiki setelah tes pertama gagal import;
hanya tiga tes baru ini yang diulang, bukan suite lama.

Bukti final: `screenshots/page-motion/paint-final-synced/paint-checks.json`
dan PNG dalam folder tersebut. Folder `paint-final` adalah verifikasi
sebelum penantian siklus baru diperbaiki; jangan gunakan sebagai screenshot
hasil final. Pointer publikasi fixture 427 dipakai sementara hanya di DB tes
dan dikembalikan dalam `finally`, tanpa menghapus riwayat.

**Batas diagnosis:** kekosongan raster sidebar dari capture lama tidak
berhasil direproduksi lagi secara konsisten, termasuk dengan animasi mati.
Race script capture terbukti dan sudah diperbaiki; penyebab internal setiap
bercak putih pada capture lama belum dapat dipastikan. Tidak mengklaim
perbaikan CSS aplikasi atau bug browser spesifik berdasarkan bukti ini.

Buka [penampil screenshot/frame](screenshots/page-motion/review.html).
Rangkaian PNG memiliki timestamp aktual; bukan video dengan FPS tetap.
Counter Kualitas terekam dari 0,00% melalui 29 nilai berbeda menuju 75,02%
(**sintetis**). Frame Marketing, Historis, Simulasi, treemap dan komposisi
Beranda mencatat properti terlukis sebelum/sesudah. Tahap browser dilanjutkan
setelah perbaikan selector harness reset; tidak diklaim satu rekaman utuh.

Masih mungkin terlihat pergantian kosong singkat antara kerangka dan
komponen async, terutama pemuatan pertama CCv2. Belum mengubah arsitektur
sembilan halaman menjadi slot persisten/fragment. Tidak mengklaim seluruh
transisi mulus, semua tindakan lebih cepat, ataupun mengukur cold-start.
Integritas produksi/tujuh Excel raw diperiksa kembali pada
`screenshots/page-motion/integrity-final.json`.

Fingerprint akhir 27 Oktober cocok dengan baseline seluruh 14 tabel
`bi_bmt` dan tujuh Excel raw. Scan artefak teks tidak menemukan username/
password sintetis, kedua file kredensial browser sementara tidak ada,
dan server pengujian milik agent pada port 8522 dihentikan. Konfigurasi
fixture tetap dipertahankan; tidak menghapus akun/riwayat database tes.
Pengukuran waktu lama tidak diulang: loop waktunya sudah mengamati awal
run baru (`ran`), berbeda dari predicate capture statis yang diperbaiki.

## Berkas implementasi

Kelanjutan 2 November: pemulihan counter/rangka masuk Konsentrasi dan diagnosis
mode development didokumentasikan di [MOTION_RECOVERY.md](MOTION_RECOVERY.md).
Pengukuran tersebut memakai launcher dev baru; jangan dibandingkan langsung
dengan median runtime lama sebagai klaim semua halaman lebih cepat.

- Runtime: `src/database/read_session.py`, `src/database/connection.py`,
  `src/ui/executive/page_runtime.py`, `src/ui/executive/motion.py`, `assets/js/motion.js`,
  `assets/css/motion.css`, `assets/css/executive.css`, `app.py`, `src/auth/ui.py`.
- Anotasi presentasi: `src/ui/executive/layout.py`, `portfolio_quality.py`,
  `concentration.py`, `marketing.py`, `historical.py`, `simulation.py`,
  `pages/executive/simulation.py`. Layanan KPI dan rumus tidak diubah.
- Pengujian/bukti: `tests/test_read_session.py`, `test_read_session_mysql.py`,
  `test_page_motion.py`, `scripts/check_page_motion.py`,
  `check_motion_interactions.py`, `check_motion_finish.py`,
  `build_motion_review.py`, `tests/test_motion_capture.py`, rencana dan
  dokumentasi ini. Pada kelanjutan 27 Oktober hanya script capture,
  pemeriksaan raster baru dan dokumentasi yang diubah; kode aplikasi
  animasi, autentikasi dan koneksi tidak diubah lagi.
