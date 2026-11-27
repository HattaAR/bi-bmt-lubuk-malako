# Konsentrasi Portofolio — redesign 30 Oktober 2026

Siap ditinjau pengguna. Lingkup hanya Konsentrasi; Beranda, Kualitas,
Pemantauan, admin, login, layanan/rumus, URL `/konsentrasi` dan key sesi tetap.
Tidak ada commit/push, migrasi, ETL, atau publikasi produksi.

## Referensi dan kebutuhan keputusan

Referensi desain UI gambar dan HTML yang dibaca:
`references/pimpinan/konsentrasi_portofolio_treemap_sektor_bi_bmt_lubuk_malako/`.
Komposisi treemap/tabel dipertahankan, dengan shell modern, Inter lokal,
teal, kanvas putih dan sidebar ramping dari Beranda terbaru. Ringkasan
kelompok terbesar tidak lagi menjadi kartu besar. Ini bukan salinan piksel
referensi lama; karakter visual mengikuti arahan terbaru pengguna.

| Kebutuhan | Informasi/visual | Tindakan |
|---|---|---|
| Mengetahui porsi kelompok | Treemap sektor/marketing; outstanding atau kontrak, luas proporsional | Ganti ukuran/pengelompokan; filter marketing AND sektor |
| Memeriksa kelompok kecil/nol | Legenda, tooltip nilai penuh, tabel dengan nominal lengkap | Sorot kelompok; sorotan tidak mengubah penyebut |
| Meninjau kondisi kelompok | Jumlah, outstanding, porsi, tunggakan, outstanding KL/D/M, NPF kelompok | Buka Pemantauan pada kelompok dan filter asal |

Pemetaan keputusan mengikuti `HOME_REDESIGN.md` dan dokumen keputusan yang
telah dikonfirmasi pengguna; tidak menambah label bahaya/kesehatan atau tren.
Tanggal posisi unknown tetap dinyatakan di header.

## Implementasi

- `pages/executive/concentration.py`: marker dan shell opt-in, guard executive
  serta satu pembacaan snapshot terlindungi tetap.
- `src/ui/executive/concentration.py`: ringkasan total/kelompok terbesar,
  tabel nominal penuh, identitas motion menurut publikasi, filter,
  pengelompokan dan metrik. Angka berasal dari layanan yang sama.
- `assets/css/concentration.css`: diganti secara terpusat, bukan menumpuk
  override. Treemap 360 px, 340 px pada ruang konten <=1000 px. Filter menjadi
  dua baris ketika ruang menyempit; tabel scroll hanya dalam wadah.
- `assets/js/concentration.js`: DOM dipertahankan bila payload tidak berubah;
  sorotan tersimpan hanya pada host sesi tersebut dan dibersihkan saat
  identitas pengelompokan berubah/kelompok hilang. ResizeObserver yang sudah
  ada tetap satu per mount dan diputus pada cleanup. Label kecil disingkat
  atau disembunyikan, bukan memperbesar bidang.
- `assets/js/motion.js`: opt-in Konsentrasi untuk fade 420 ms dari opacity
  0,85 ke 1. Geometri/label baru diganti bersama, tidak menginterpolasi bentuk
  kelompok berbeda. Signature treemap memakai snapshot, bukan atribut
  sorotan yang berubah. Controller/observer bersama, cancellation dan
  reduced-motion yang sudah ada tetap dipakai; tidak menambah controller.
- `assets/css/executive_modern_shell.css`: hanya menambah marker Konsentrasi
  pada selector opt-in. Halaman lain tidak berganti desain.

Layanan `get_concentration`, transaksi baca-saja/snapshot, rumus NPF dan
`treemap_rectangles` Decimal tidak diubah. Nol tidak mendapat bidang palsu.
Total nol/bobot negatif tidak digambar; tabel tetap mempertahankan nilai.
Unknown mapping berlabel belum terpetakan; unknown kolektibilitas membuat
NPF tidak lengkap. Drilldown memeriksa kelompok dari snapshot dan membawa
kedua ID dimensi; Pemantauan menolak scope publikasi kedaluwarsa.

## Pemeriksaan yang dijalankan

1. 13 tes geometri, agregasi/database, snapshot, baca-saja, UI/guard dan
   presentasi lulus (`tests.test_concentration.TreemapGeometryTests`,
   `tests.test_concentration.ConcentrationTests`,
   `tests.test_concentration_redesign`). Pada eksekusi sandbox pertama,
   finalizer direktori temporer AppTest ditolak Windows setelah tes lulus.
   Satu tes UI/guard terkait diulang dengan izin yang sesuai: lulus dan exit
   bersih. Tidak mengulang suite database lainnya.
2. 4 tes controller/motion scope dan 4 tes presentasi Kualitas lulus. Total
   21 tes unik terarah; bukan klaim seluruh suite proyek dijalankan.
3. Kompilasi Python file yang berubah dan `git diff --check` lulus.
4. Chrome headless memakai **app.py asli**, login Argon2id sintetis, database
   `bi_bmt_test_*`, port 8541. Filter, kedua ukuran/pengelompokan, reset,
   sorotan, rapid metric clicks, reduced-motion, empty/zero/unknown mapping,
   serta kedua dimensi drilldown dan total tujuan terhadap layanan lulus.
   Hover nyata tidak menambah event animasi. Penggantian metrik dan filter
   saat fade masih aktif membatalkan job lama; nominal, label, ukuran dan
   opacity akhir cocok dengan pilihan terakhir (`hover-cancel.json`).
5. Luas dari inline asli cocok dengan bobot; dimensi aktual juga diperiksa
   dengan toleransi kuantisasi layout Chromium 1/64 CSS px. Kegagalan awal
   skrip berasal dari serialisasi CSSOM enam digit signifikan, bukan geometri.
   Toleransi tes Decimal tidak diubah. Bidang nol tidak dibuat.
6. Ketiga viewport: 1366×768 DPR1, 1440×900 DPR1, 982×776 DPR1,25.
   Logo benar-benar terlukis menurut hit testing, sembilan menu terlihat,
   sidebar buka/tutup berfungsi, main x=0 saat tertutup, overflow halaman=0.
   Label bidang yang terlihat tidak beririsan; tooltip tetap memuat nilai
   tepat; keyboard Enter mengaktifkan sorotan dan outline fokus terlihat.
   279 sampel warna teks lulus 4,5:1; minimum 5,405:1. Inter lokal termuat.
7. Regresi browser: geometri/font/warna Beranda, Kualitas, Pemantauan sama
   dengan baseline; animasi batang Beranda, donut Kualitas, dot Marketing
   mulai dan selesai. Nilai counter akhir tepat. Logout kembali ke login
   tanpa offset/marker Konsentrasi; admin tidak mendapat navigasi executive.

## Bukti dan batas pengukuran

Bukti lokal: `docs/screenshots/concentration-redesign/`.

- `before-1440.png`, `final-1366.png`, `final-1440.png`, `final-982.png`:
  viewport asli. Varian `*-full.png` memperpanjang tinggi viewport untuk
  seluruh halaman, lebar/DPR tetap; tinggi tersebut bukan viewport asli.
- `final.json`, `remaining.json`, `drilldown-final.json`: pengukuran dan hasil
  interaksi; `keyboard-*.png`, `empty-selection.png`, `zero-outstanding.png`,
  `login-isolation.png`: bukti kondisi terkait.
- `concentration-motion.gif`: 1440×900, 23 frame tersimpan, sekitar 6,17 detik.
  Alur ganti metrik → pengelompokan → metrik → filter → reset. Interval capture
  asli dipertahankan; GIF tersampel, **bukan video real-time/60 fps**.
  `gif-browser.json` membuktikan Chrome mendekode dan menampilkan frame berbeda.
- Satu sampel pergantian metrik: DOM/nilai baru tersedia sekitar 266 ms,
  opacity terukur 0,871 saat animasi aktif, sorotan dapat dipakai saat itu;
  opacity akhir 1 sekitar 682 ms sejak klik. Durasi efek 420 ms. Ini pengukuran
  sintetis tunggal, bukan benchmark peningkatan seluruh aplikasi atau sesi
  pengguna. Kontrol tidak menunggu efek selesai.

Fingerprint isi produksi `bi_bmt` sama dengan baseline sebelum tugas, begitu
juga 108 file yang dilindungi termasuk Excel raw, dev.cmd, autentikasi,
layanan data/ETL dan halaman lain. `integrity-after.json` lulus. Kedua akun
browser fixture dinonaktifkan, file rahasia sementara dihapus, dan port
pengujian 8541 ditutup (`cleanup.json`). Hanya proses pengujian milik tugas
yang dihentikan; proses pengguna tidak disentuh.

Bidang sangat kecil mengandalkan tooltip/legenda/tabel, dan nama panjang
dipendekkan pada bidang. Tabel delapan kolom perlu scroll internal pada 982 px.
Tidak ada pengujian ponsel/UAT pengguna. Tidak menambah fitur tren, model,
indikator bahaya atau layanan data baru.

## Reproduksi dan melihat hasil

```powershell
.\dev
```

Login executive lalu buka Konsentrasi Portofolio. Mode runtime membutuhkan
restart proses milik pengguna agar perubahan Python/komponen dimuat; proses
pengguna tidak dihentikan oleh tugas ini. Fixture dan pemeriksaan dapat
disiapkan ulang dengan `scripts/concentration_redesign_fixture.py` serta
`scripts/check_concentration_redesign.py` pada port terpisah; rahasia fixture
tidak dicetak dan tidak dipakai pada produksi. Database tes dipertahankan
sebagai bukti, tanpa penghapusan riwayat.
