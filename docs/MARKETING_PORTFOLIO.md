# Portofolio Marketing

## Tahap keenam — 24 November 2026

**Pertanyaan keputusan:** Portofolio marketing mana yang memerlukan perhatian
atau dukungan pemantauan lebih besar, setelah mempertimbangkan jumlah
pembiayaan yang dikelola dan kondisinya?

| Pertanyaan pimpinan | Indikator dan penyebut | Tampilan | Tindak lanjut |
|---|---|---|---|
| Seberapa besar dan bagaimana kondisi portofolio tiap marketing? | Jumlah kontrak aktif dan sisa pokok. Porsi tiap kolektibilitas dibagi total marketing yang sama menurut satuan pilihan. | Tab Kualitas Portofolio. Jumlah kontrak dan sisa pokok tercantum di samping nama marketing. Batang 100% diurutkan menurut ukuran dalam mode aktif. | Baca komposisi bersama ukuran portofolio untuk memahami cakupan yang dikelola. |
| Berapa kontrak yang perlu diperiksa dan berapa nominal tunggakannya? | Kontrak dengan tunggakan pokok positif atau kolektibilitas Kurang Lancar, Diragukan, atau Macet dihitung sekali. Porsi dibagi seluruh kontrak marketing dalam filter yang sama. | Tab Beban Pemantauan. Batang jumlah Perlu Ditinjau sejajar dengan batang nominal tunggakan pokok. Setiap kolom memakai skala dari nol hingga nilai terbesar di kolomnya. Porsi kontrak tetap terlihat. | Pilih marketing dan klik Lihat pembiayaan untuk membuka Perlu Ditinjau pada publikasi serta filter yang sama. |

Pada contoh sintetis, Marketing A mempunyai **8 dari 40 (20%)** dan Marketing B
**4 dari 10 (40%)**. A mempunyai lebih banyak kontrak yang perlu diperiksa. B
mempunyai porsi yang lebih tinggi. Beban di sini mengukur jumlah kontrak yang
perlu diperiksa. Kunjungan, aktivitas petugas, dan penilaian kinerja memerlukan
indikator tersendiri.

Kedua tab memakai satu publikasi aktif dan filter Marketing/Sektor yang sama.
Grain ialah satu kontrak per ID fakta dalam publikasi. Kelompok **Marketing
tidak diketahui** ikut dalam jumlah dan nominal. Jika kelompok itu mempunyai
ID dimensi, tautan dapat membawa cakupannya secara spesifik. Porsi nominal
ditampilkan sebagai **—** ketika semua outstanding nol atau total terkait
belum dapat ditentukan. Nilai nol yang tercatat tetap ditampilkan sebagai nol.
**Tunggakan margin belum tersedia** karena definisi kolom sumber belum
terverifikasi untuk indikator ini. Sisa margin adalah atribut terpisah.

Aturan peninjauan ada di `src/services/review_criteria.py` dan dibagikan oleh
Marketing, Ringkasan, serta Pemantauan. Tautan membawa ID marketing, filter
sektor, serta ID publikasi yang dibaca. Pemantauan menerapkan semuanya sebelum
pagination dan meminta pemilihan ulang apabila publikasi sudah berganti.

[Bukti Gelombang B](screenshots/viz-final-wave-b/verifikasi-browser.json)
memuat kedua mode komposisi, dua skala Beban Pemantauan, dan tautan kedua tab.

Untuk meninjau, jalankan `.\dev` dari root proyek, masuk sebagai pimpinan,
lalu buka **Portofolio Marketing** (`/portofolio-marketing`).

### Verifikasi tahap keenam

Sebanyak 15 tes terarah lulus. Tes rekonsiliasi MySQL pada publikasi sintetis
menyamakan jumlah, outstanding, tunggakan pokok, kolektibilitas, dan Perlu
Ditinjau antara Marketing dan Ringkasan, serta memeriksa daftar Pemantauan
sebelum pagination. Hasil cocok pada seluruh fixture (52 kontrak, 13 Perlu
Ditinjau) dan cakupan Sektor A (42 kontrak, 7 Perlu Ditinjau). Tes satuan grafik
memeriksa label kontrak dan rupiah, skala 0–100%, serta penanganan outstanding nol.

Chrome melalui launcher resmi `scripts.run_dashboard` memeriksa kedua tab pada
1440×900, 982×776 DPR 1,25, dan 480×860. Pemeriksaan mencakup perubahan satuan,
pesan tunggakan margin, animasi normal dan reduced-motion, serta pembatasan
akses. Tautan menghasilkan 8 kontrak untuk A, 4 untuk B, dan 1 untuk marketing
tanpa nama. Filter B dan Sektor A bersama-sama menghasilkan 2 kontrak. Daftar
A tetap berjumlah 8 pada kedua halaman pagination. Tautan dari publikasi lama
meminta pemilihan ulang. Proses uji dihentikan dan akun sintetis dinonaktifkan.

- [Kualitas Portofolio](screenshots/marketing-stage6/kualitas-1440.png)
- [Beban Pemantauan](screenshots/marketing-stage6/beban-1440.png)
- [Layar sempit](screenshots/marketing-stage6/kualitas-480.png)
- [Daftar Perlu Ditinjau dari Marketing A](screenshots/marketing-stage6/pemantauan-a-1440.png)
- [Bukti browser dan hash sumber](screenshots/marketing-stage6/browser.json)

Reproduksi menggunakan `BI_BMT_TEST_SCHEMA_SOURCE` yang menunjuk ke skema
sintetis yang sudah ada dengan nama `bi_bmt_test_*`. Runner membuat database
tes baru dari skema tersebut dan memilih port lokal tersendiri.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.check_marketing_stage6_browser
```

## Riwayat tahap kelima — 17 November 2026

Pertanyaan keputusan: **“Portofolio marketing mana yang membutuhkan dukungan
pemantauan lebih besar?”** Halaman membantu pembagian tindak lanjut, bukan
penilaian kinerja individu, rekomendasi penagihan atau kesimpulan sebab-akibat.
Keputusan ini menggantikan tampilan dot plot NPF/tabel duplikatif lama di bawah.

Susunan tahap kelima: laporan/tanggal posisi → filter Marketing/Sektor → ringkasan
seluruh cakupan → urutan grafik → dua batang horizontal (Perlu Ditinjau dan
rasio tunggakan/outstanding) → pemilih marketing → ringkasan pilihan/konteks
kolektibilitas → dua tindakan Pemantauan. Dua panel berdampingan pada 1366/1440
px, bertumpuk pada 982 px. Tidak ada tabel/gauge/donut atau kategori risiko baru.
Putih–teal/Inter/sidebar existing dipertahankan; CSS scoped Marketing saja.

### Definisi dan sumber

- Satu `current_publications` aktif, fakta dari 1.XLS; kamus SQLRESULT1 hanya
  pemetaan ID/nama. Tidak membaca Excel dari UI.
- Jumlah kontrak = jumlah ID fakta unik per snapshot. Reader memeriksa grain;
  duplikasi ID dalam hasil ditolak, bukan dihitung dua kali atau dibuang diam-diam.
- Kontrak menunggak: tunggakan pokok > 0. Kontrak KL/D/M: kategori sumber termasuk
  KL, D atau M. **Perlu Ditinjau = union**, bukan penjumlahan kelompok tersebut.
  Lancar dengan tunggakan tetap termasuk. Kategori UNKNOWN tetap dihitung dan
  ditampilkan, tanpa diubah menjadi Lancar atau kategori risiko.
- Rasio tunggakan = SUM(tunggakan pokok marketing) / SUM(outstanding marketing)
  pada sektor/filter yang sama × 100%. **Bukan NPF**; bukan rata-rata rasio record
  atau penilaian marketing. Tunggakan tidak ditambahkan ke outstanding.
- Setiap grafik memakai satu skala mulai nol. Tooltip grafik jumlah menyajikan
  seluruh kontrak, menunggak, KL/D/M dan union; tooltip rasio menyajikan nominal
  pembilang/penyebut tepat dan rumus. Label terlihat memakai format Indonesia.
- Nol berbeda dari tidak tersedia: outstanding nol → rasio `—` dengan alasan.
  Jika semua rasio unavailable, ujung skala juga `—`, bukan hasil 0%. Nominal
  NULL/negatif/nonfinite/tidak valid menghasilkan total terkait/rasio unavailable
  dan jumlah record bermasalah; tidak diimputasi. Jika tunggakan invalid dan
  kategori bukan KL/D/M, jumlah pasti peninjauan juga unavailable; jumlah minimum
  yang memenuhi kondisi dan jumlah belum pasti dijelaskan. Data schema saat ini
  membatasi sebagian input invalid di database; kasus NULL/nonfinite diuji pada
  layanan/presentasi, bukan dimasukkan ke produksi.
- Identitas marketing menggunakan ID dimensi, bukan nama: nama sama diberi
  penanda ID, nama kosong “Tidak diketahui”, pemetaan belum lengkap ditandai.
  Mapping default unknown dari ETL tetap memiliki ID kamus. Bila identitas ID
  memang tidak tersedia, tombol tidak mengirim cakupan Semua sebagai pengganti.
- Tanggal posisi unknown tetap “Tanggal posisi belum dikonfirmasi”; komposisi
  snapshot tidak disebut kondisi hari ini. Tidak membuat tren/target/insight model.

### Arsitektur dan state

`src/database/marketing_analysis.py` menjalankan transaksi READ ONLY / REPEATABLE
READ, membaca pointer sekali, memeriksa versi kedua kamus, lalu memanggil
`src/services/marketing_groups.py`. Validasi nominal/agregat/rasio memakai helper
Konsentrasi yang sudah ada. `get_concentration` legacy dan analisis Konsentrasi
tahap keempat tidak diubah. Guard `read_marketing_analysis` memeriksa executive
sebelum **dan sesudah** membaca. Tidak ada cache principal/hasil lintas pengguna.

Pemilih native memvalidasi ID terhadap hasil terbaru dan mengganti pilihan invalid
secara eksplisit, bukan hanya menghapus key. Callback membaca key terkini, bukan
nilai pilihan yang ditangkap pada render sebelumnya. Semua/Perlu Ditinjau membawa
ID marketing, filter sektor, serta expected publication. Pemantauan memakai reader
yang sudah ada; filter dan ringkasannya berlaku sebelum pagination. Publikasi lama
ditolak. Reset menghapus filter dan mengembalikan urutan awal. Nilai ringkasan tidak
berasal dari halaman tabel Pemantauan yang sedang terlihat.

Controller animasi **tidak diubah**: penanda stage existing memberi entry panel,
reveal batang, identitas per marketing/geometri/scope, dan absensi cakupan kosong.
Pemilihan marketing/sorotan/hover tidak mengulang data; reduced-motion tanpa gerak.
Nilai final tersimpan di HTML sehingga kegagalan animasi tidak menyembunyikan isi.
Komponen grafik CCv2 lama tidak lagi digunakan halaman ini; kontrol memakai
Streamlit native, tanpa listener/controller baru. Skor model tetap tidak dipakai.

### Verifikasi aktual

- 11 tes baru tahap kelima: union/rasio, ID sama/unknown, empty/zero/invalid,
  duplikasi grain, rekonsiliasi database/pagination, filter dan snapshot saat
  pointer berubah, guard sebelum/sesudah pencabutan role, callback terbaru/reset/
  logout, markup/escape dan unavailable. Sembilan lulus pada laporan implementation,
  satu callback lulus pada callback-final, satu presentasi invalid lulus pada
  invalid-final; pengulangan bukan tes unik tambahan.
- Regresi layanan legacy Marketing/Konsentrasi, tes presentasi yang disesuaikan
  dengan keputusan baru, dan formatter sumbu lulus. Runner awal juga mengumpulkan
  kelas KPI/auth yang diimpor (33 eksekusi, 32 lulus dan satu callback AppTest gagal).
  Kegagalan itu ditelusuri ke registrasi navigasi AppTest; callback sekarang diuji
  dengan target switch_page ditangkap dan state tepat diperiksa. Navigasi riil
  dibuktikan terpisah melalui browser, bukan dianggap lulus dari mock. Tes callback
  terkait saja dijalankan ulang dan lulus; tidak menghitung 33 sebagai tes unik baru.
- Browser `app.py` + launcher/middleware resmi, Chrome dan akun/database sintetis:
  1366×768, 1440×900, 982×776 DPR 1,25; Inter aktual, sidebar/logo terlihat, tanpa
  overflow/tabel duplikatif. Kedua drilldown, sektor kombinasi, nama sama/kosong,
  pilihan invalid setelah filter, reset empty, pagination, stale publication,
  logout/login executive lain dan penolakan admin lulus. Bukti:
  `docs/screenshots/marketing-stage5/browser/final/browser.json`.
- RAF/WAAPI computed transform membuktikan animasi masuk; memilih marketing tidak
  menaikkan jumlah animasi, reset kosong menggerakkan enam batang positif fixture,
  reduced-motion nol event start. Fokus keyboard terlihat. Tidak mengulang audit
  performa atau menjanjikan seluruh rerun bebas jeda.
- Fixture independen: 20 kontrak, outstanding Rp13.500, tunggakan Rp695, 8 union.
  Marketing besar 13 kontrak/outstanding Rp13.000/tunggakan Rp600/4 union/rasio
  4,615…%; marketing kecil 4/Rp300/Rp75/3/25%; nama kosong 2/Rp200/Rp20/1/10%;
  belum terpetakan 1/Rp0/Rp0/0/rasio unavailable. Ini data sintetis, bukan UAT BMT.
- Perbaikan skala all-unavailable terakhir diuji unit dan browser terarah;
  `zero-only.json` serta `zero-scope-*.png` melengkapi bukti browser sebelumnya.
  Schema/ETL/publikasi, metadata tanggal, model, dependensi dan launcher tidak diubah.

Cara meninjau: dari root jalankan **`.\dev`**, login executive dan buka
**Portofolio Marketing** (`/portofolio-marketing`). Bila proses lama masih memuat
modul lama, pengguna dapat Ctrl+C lalu `.\dev` kembali. Tugas tidak menghentikan
server pengguna. Tidak memerlukan migrasi/backfill atau aktivasi model.

Penutupan: fingerprint seluruh tabel/schema produksi, 82 berkas terlindungi
dan staging cocok dengan baseline awal tugas (`marketing-stage5/integrity-after.json`).
Tiga akun browser dinonaktifkan/hash password dikosongkan, secret privat dihapus;
akun pada tujuh DB unit milik pengujian juga diverifikasi retired. Database dan
bukti tes dipertahankan. Command line pemilik port 18534 dicocokkan dengan
`scripts/marketing_stage5_fixture.py serve`, lalu server dihentikan melalui
stop-file; port tidak lagi listen. Akun demo dan server pengguna tidak disentuh.

Bagian berikut adalah riwayat sebelum keputusan tahap kelima.

Redesign dan verifikasi terbaru 30 Oktober 2026:
[MARKETING_REDESIGN.md](MARKETING_REDESIGN.md). Ukuran dan tampilan dalam
catatan implementasi 24–25 Oktober di bawah adalah versi sebelumnya.

Halaman `/portofolio-marketing` mengikuti pasangan referensi desain UI
`references/pimpinan/portofolio_marketing_bi_bmt_lubuk_malako/{screen.png,code.html}`.
Susunan: header/filter, ringkasan cakupan, dot plot NPF atau batang tunggakan,
tabel marketing, serta catatan analitik. Inter lokal dan sidebar bersama 256 px
dipertahankan. Referensi HTML memakai Plus Jakarta Sans dan sidebar 240 px;
kontrol native Streamlit berbeda dalam detail, sehingga bukan salinan piksel.

## Data, rasio, dan interaksi

- `read_marketing_portfolio` memeriksa executive aktif sebelum/sesudah membaca.
  Layanan memakai ulang `get_concentration(group_by='marketing')`, agregasi
  kategori dan definisi KPI yang tersedia. Tidak ada query/rumus bisnis baru
  dalam UI, penulisan data, cache global hasil/identitas, atau pembacaan rekening.
- Satu current_publications ditetapkan per pemuatan dalam transaksi READ ONLY /
  REPEATABLE READ; filter marketing AND sektor berlaku pada ringkasan, grafik,
  tabel dan garis pembanding. Nominal Decimal dan filter berparameter.
- NPF marketing = outstanding KL/D/M marketing / outstanding marketing dalam
  cakupan filter × 100%. NPF gabungan = total outstanding KL/D/M cakupan / total
  outstanding cakupan × 100%, bukan rata-rata persentase marketing.
- Tabel menambahkan kontrak menunggak (>0 tunggakan pokok), sesuai kebutuhan
  pengguna. Ini berbeda dari kontrak KL/D/M. Nominal penuh tersedia pada tooltip.
  ID dimensi membedakan label yang sama; unmapped ditandai, tidak dihilangkan.
- NPF kosong/penyebut nol/kolektibilitas unknown ditampilkan tidak tersedia
  dengan alasan. Unknown tidak dianggap Lancar. Garis NPF gabungan tidak digambar
  bila NPF total belum lengkap. Nominal tetap ditampilkan. Tidak ada publikasi,
  hasil filter kosong, dan kegagalan koneksi memiliki pesan aman.
- Pilihan grafik tersimpan pada sesi pengguna. Callback CCv2 menerima whitelist
  ukuran; backend mengirim kembali HTML sesuai pilihan. Sorotan grafik hanya
  mengubah penandaan tabel; tidak mengubah filter, nilai, atau melakukan SQL.
- Drilldown memakai helper bersama `open_group_monitoring`: memeriksa executive,
  ID yang ada pada snapshot hasil, dan cakupan marketing/sektor. Pemantauan
  membuka Semua Pembiayaan. Jika publikasi berubah, pemeriksaan versi yang sudah
  tersedia menolak cakupan lama dan meminta pemilihan ulang.
- Tanggal posisi NULL tetap belum dikonfirmasi. Tidak ada tren, target, skor,
  peringkat evaluatif, klaim kesehatan, atau indikator waktu yang dibuat-buat.

Metodologi belum tersedia, sehingga tidak ada tautan palsu. Tanggal ekspor dan
label Data ilustrasi pada referensi tidak disalin. Catatan menyatakan perbedaan
rasio/nominal tanpa menilai marketing terbaik/terburuk. Screenshot uji berisi
akun dan portofolio sintetis; bukan data aktual ataupun UAT pengguna.

## Menjalankan

```powershell
.venv/Scripts/python.exe -m streamlit run app.py
```

Login sebagai executive dan pilih Portofolio Marketing. Tidak ada akun otomatis.

## Verifikasi 24–25 Oktober 2026

16 tes terdampak lulus pada implementasi awal (`tests/marketing-tests.log`):
MarketingPortfolioTests, ConcentrationTests, tes sidebar, dan guard tindakan.
Tes mencakup penyebut marketing yang berbeda, NPF gabungan berbobot, agregat
nominal/kontrak menunggak, filter/irisan, snapshot saat pointer berubah,
kosong/nol/unknown, escape label, belum ada publikasi, reset, akses dan error aman.
Semua penulisan memakai helper database baru bi_bmt_test_*.

Saat dilanjutkan, 16 tes tersebut diperiksa dari log dan tidak diulang tanpa
perubahan terkait. Empat regresi tambahan lulus (`tests/marketing-resume-regression.log`):
executive/dua role eksplisit, URL anonim tidak terdaftar, guard halaman langsung,
serta expiry/pencabutan role/sesi independen. Kompilasi Python terkait lulus.

Pemeriksaan grafik batang pada 982 px menemukan label rupiah sumbu bertumpuk.
Formatter sumbu kini memakai satuan bersama (misalnya Rp juta), dengan nilai
tick singkat dan nominal lengkap pada tooltip/nilai batang. Tiga tes formatter
tambahan lulus (`tests.test_marketing_axes`, `tests/marketing-axis-tests.log`),
termasuk domain nol/negatif/pecahan dan sumbu persentase. Rumus KPI tidak berubah.

Browser Chrome headless menjalankan app.py asli dan login Argon2id sintetis pada
DB pengujian. Tidak ada bypass autentikasi atau halaman fixture pengganti.
`scripts/check_marketing_visual.py` memeriksa 1366×768, 1440×900, 982×776 DPR 1,25,
sidebar buka/tutup dan logo/menu terlihat. Seluruh enam keadaan viewport lulus
sebelum percobaan login ulang berhenti. Tidak ada overflow horizontal halaman;
scroll tabel dibatasi di wadahnya. Font aktual Inter lokal, judul 26 px, plot
260 px untuk empat marketing uji, padding panel 24 px, radius 12 px.
HTML/aplikasi dibandingkan pada 1440×1600 CSS px, DPR 1, visualViewport.scale=1.
Screenshot seluruh halaman memakai lebar/DPR yang sama dan tinggi diperbesar.

Pemeriksaan lanjutan hanya mengulang interaksi yang belum selesai:

1. Diagnosis membuktikan script semula mengirim keyDown/keyUp Enter tanpa event
   aktivasi native yang lengkap: tidak ada click. Dengan virtual key 13 dan
   text carriage return, Chrome menghasilkan click trusted dan grafik berganti.
   Sinkronisasi state aplikasi tidak perlu diubah.
2. Pilihan grafik dibandingkan dengan hasil layanan fixture; sorotan menjaga
   total; filter/reset dan drilldown terbukti menerima Marketing Uji A + Sektor
   Uji I serta seluruh baris yang sesuai. Bukti: `interaction-checks.json`.
3. Refresh membuang identitas WebSocket dan kembali ke login. Dialog bawaan
   Streamlit Page not found pada URL terlindungi sempat menutupi form; script
   kini menutupnya dengan Escape seperti pemeriksaan Kualitas yang tersedia.
   Login ulang dan logout lulus: `auth-checks.json`. Autentikasi tidak diubah.
4. Pemeriksaan sumbu batang pada ketiga viewport memakai pengukuran glyph teks,
   bukan hanya batas wadah, untuk memastikan jarak antarlabel minimal 4 px.
   Bukti akhir tersimpan di `axis-checks.json` dan screenshot
   `marketing-arrears-full-{1366,1440,982}.png`.

Screenshot: `docs/screenshots/marketing/marketing-full-{1366,1440,982}.png`,
`marketing-arrears.png`, `target-html-1440.png`, dan regresi halaman sebelumnya.
Navigasi Beranda/Kualitas/Konsentrasi serta drilldown Konsentrasi ke Pemantauan
juga dijalankan. Matriks viewport tidak diulang setelah lulus; run terarah
melengkapi kegagalan harness, bukan mengganti pemeriksaan dengan fixture.

Reproduksi browser membutuhkan fixture opt-in `tests.prepare_marketing_browser`,
DB_NAME pengujian dari `tests/executive_visual_config.json`, server app.py port
8522 dan referensi lokal `scripts/serve_reference.py` port 8523. Rahasia sintetis
`tests/.login-browser-secret.json` diabaikan Git dan dihapus setelah pemeriksaan.
Mode `BI_BMT_MARKETING_INTERACTIONS_ONLY=1`, `BI_BMT_MARKETING_AUTH_ONLY=1`,
atau `BI_BMT_MARKETING_AXIS_ONLY=1`
membatasi pemeriksaan ulang. Tidak ada pengujian ponsel pada tahap ini.

Rekonsiliasi baca-saja 25 Oktober: publikasi aktual 1/dataset 34 (ID hasil baca,
bukan konstanta), lima marketing, 427 kontrak, outstanding Rp6.497.629.974,00,
tunggakan Rp213.735.116,00, 62 kontrak menunggak, outstanding KL/D/M
Rp260.089.849,00, NPF gabungan 4,0028418060%. Semua jumlah agregat marketing
sama dengan total cakupan. Tanggal posisi tetap unknown. Fingerprint bi_bmt
identik dengan baseline:
`17451e2368b46fc8379bb2882362369463d0a070e585107aa3bab4aca31324fb`.
