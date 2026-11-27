# Analisis Historis — redesign 30 Oktober 2026

Status: siap ditinjau setelah verifikasi fungsi/browser, kasus reset dan
integritas akhir selesai. Tidak ada pemeriksaan penting yang masih tertunda.

Lingkup hanya Historis. Marketing sudah selesai dan port tesnya ditutup
sebelum pekerjaan ini. Perubahan lokal/untracked sebelumnya dipertahankan.
Tidak ada commit/push, perubahan produksi, atau redesign halaman lain.

## Referensi, makna dan kesiapan

Gambar dan HTML referensi desain UI yang dibaca/diperiksa secara visual:
`references/pimpinan/analisis_historis_bi_bmt_lubuk_malako/`.
Arahan terbaru pengguna mengganti grafik kolom distribusi hari terlambat
menjadi batang bertumpuk 100% per **durasi kontrak**. Shell, Inter lokal,
teal, border tipis, radius 12 px dan kontrol ringkas mengikuti halaman terbaru.
Tidak membuat tren dari kategori durasi atau menyalin data contoh referensi.

Pemetaan kebutuhan keputusan mengikuti PRD, `kpi_definitions.md`, dan dokumen
keputusan yang telah dikonfirmasi pengguna dalam `HOME_REDESIGN.md`:

| Kebutuhan | Informasi/visual | Batas makna |
|---|---|---|
| Memahami penyelesaian kontrak selesai | Kontrak layak, tepat waktu, terlambat, dikecualikan | Bukan NPF/outstanding aktif atau prediksi |
| Membandingkan pola menurut durasi | Batang 100%, jumlah tepat waktu/terlambat dan n setiap kelompok; tabel lengkap | Penyebut kelompok sendiri; tidak merata-ratakan rasio |
| Menilai keterbatasan analisis | Total sumber/cakupan, tanggal tidak layak, nominal tidak valid dan alasan pengecualian | Alasan dapat tumpang tindih; bukan jumlah record unik |

Pemeriksaan produksi **baca-saja** 30 Oktober: `no_publication`, belum ada
`fact_pembiayaan_historis`. Produksi tetap menampilkan belum tersedia tanpa
angka contoh, query ke tabel yang belum ada, fallback aktif, atau Excel UI.
Pemuatan/publikasi historis produksi adalah pekerjaan operator terpisah.
Tidak menjalankan migrasi, pemuatan kandidat atau publikasi historis produksi.

## Implementasi dan aturan yang dipertahankan

- `pages/executive/historical.py`: marker `historical_redesign`, shell modern,
  filter tahun realisasi/durasi/nominal dan reset dengan key yang sama,
  keadaan tanpa publikasi yang informatif, definisi dan laporan kualitas.
  URL `/analisis-historis`, navigasi, guard executive dan logout tetap.
- `src/ui/executive/historical.py`: empat ringkasan ringkas, sumber/cakupan
  terpisah, satu grafik dominan 100%, tabel rincian durasi dan tooltip jumlah/
  penyebut kelompok. Kelompok kosong tidak memiliki segmen/persentase palsu.
  Tanggal anomali tidak dianggap tepat waktu. Tabel tetap memuat semua ukuran.
- `assets/css/historical.css`: aturan scoped dikonsolidasikan; filter dua
  baris ketika ruang sempit, fokus terlihat dan tabel scroll internal bila
  diperlukan. Aksen tepat waktu teal, terlambat cokelat-jingga, disertai label.
- `assets/css/executive_modern_shell.css`: hanya menambah marker Historis
  pada shell/header modern opt-in.
- `src/ui/executive/motion.py` dan `home.py`: helper `number_markup`
  dipindah ke motion dan diimpor oleh Beranda/Historis. Body fungsi identik
  dengan baseline dan alias menunjuk fungsi yang sama (`counter-contract.json`).
  Tidak mengubah presentasi, rumus atau format angka Beranda.
- `assets/js/motion.js`: controller tunggal yang sama, counter 620 ms,
  reveal komposisi 600 ms dan panel masuk 240 ms; tanpa delay baru. Counter
  tidak mengumumkan angka antara kepada pembaca layar; teks final tetap ada.
  Identitas kelompok durasi stabil, filter/pub menjadi identitas data,
  hover/expander tidak memutar ulang dan reduced-motion langsung final.

Layanan/ETL/skema produksi tidak diubah. Satu `get_historical_summary` melalui
tindakan baca terlindungi menetapkan satu snapshot READ ONLY/REPEATABLE READ.
Filter AND berlaku untuk ringkasan, grafik, tabel dan laporan pengecualian.
Perhitungan KPI/klasifikasi tetap di layanan. Geometri on-time memakai
komplemen persentase terlambat kelompok yang sudah tersedia, dengan Decimal;
tidak menambah batas kelompok atau penyebut baru.

Selesai = `tgl_akhir_trans`; terlambat bila selesai > jatuh tempo awal,
tepat waktu bila sebelum/tepat. Realisasi/jatuh tempo/selesai wajib valid,
jatuh tempo dan selesai tidak boleh mendahului realisasi. Durasi ≤90,
91–180, 181–365, >365 hari; nominal <Rp10 juta, Rp10–50 juta (inklusif),
>Rp50 juta. Ketentuan kosong/anomali dan nominal NULL tetap mengikuti layanan.

## Verifikasi yang benar-benar dijalankan

12 tes unik terarah lulus: 3 presentasi/partisi/batas kelompok, 4 integrasi
baca/filter/snapshot/guard/error aman, 1 klasifikasi tanggal, 4 scope/motion.
Tiga presentasi diulang sesudah penanda kelompok kosong diperbaiki; suite
database/seluruh proyek tidak diulang. Kompilasi file terkait dan diff check
dijalankan. Akun yang dibuat runner dinonaktifkan setelah tes.

Fixture SQL lengkap dibuat hanya di database baru `bi_bmt_test_*`, memakai
definisi tabel yang sudah tersedia sebagai penyiapan skema tes. Tidak
menjalankan CLI migrasi, loader kandidat, atau layanan publikasi produksi.
Tidak menyentuh Excel raw. Akun browser memakai login Argon2id normal melalui
**app.py asli**, port 8543; tidak menambahkan bypass pada aplikasi.

- Ringkasan/grafik/tabel cocok dengan hasil layanan untuk tahun, durasi,
  nominal, kombinasi dan reset. Partisi sumber = di luar filter + cakupan
  tak dapat ditentukan + dalam cakupan; dalam cakupan = layak + dikecualikan.
- Snapshot tetap sama ketika pointer berubah pada transaksi lain; baca-saja
  menolak INSERT; tanpa publikasi tidak memakai data aktif.
- Sebelum/tepat/setelah jatuh tempo, batas 1/7/8/30/31/90/91 hari, durasi
  0/90/91/180/181/365/366, dan batas nominal diperiksa tanpa perubahan aturan.
- Semua tepat waktu, semua terlambat, hanya tanggal tidak layak, hasil kosong,
  kelompok kosong dan penyebut nol lulus. Pengecualian/nominal NULL tetap
  dilaporkan. Tooltip/ARIA menyebut jumlah, pembilang dan penyebut kelompok.
- Viewport 1366×768 DPR1, 1440×900 DPR1, 982×776 DPR1,25: overflow halaman=0,
  Inter lokal termuat, logo benar-benar terlukis, sidebar buka/tutup, main x=0
  saat tertutup, fokus keyboard terlihat. 192 sampel kontras teks lulus,
  minimum 5,405:1. Pemeriksaan fokus memakai input Tab nyata.
- Angka teramati 0 → 14 → 25 menuju final 31 pada filter sintetis; penutup
  reveal menyusut dari 1104 → 409,5 → 105,7 px, proporsi akhir tetap. Filter
  cepat membatalkan job lama; reduced-motion langsung final. Tidak ada klaim
  peningkatan performa dari perubahan animasi ini.
- Regresi browser Beranda/Kualitas/Marketing: geometri/font/warna baseline
  yang diperiksa sama, animasi batang/donut/dot berjalan dan counter selesai
  pada nilai tepat. Logout/login tidak membawa CSS/offset Historis; admin
  tidak mendapat navigasi executive.

### Kasus reset yang diperbaiki

Reproduksi browser semula: pilih durasi ≤90, tiga kelompok menjadi kosong,
reset. Controller mengingat geometri positif lama, tetapi kelompok kosong
tidak terdaftar; akibatnya tiga kelompok yang kembali tidak beranimasi
(`0`, seharusnya `3`). Kini semua kelompok mencatat identitas/geometri,
termasuk nol, tetapi kelompok nol tidak mendapat animasi data. Saat reset,
tiga kelompok berubah beranimasi dan kelompok ≤90 yang tetap tidak mengulang.
Verifikasi akhir `reset-motion.json`: **3/3**, tanpa observer/timer tambahan
atau perubahan nilai. Bukti lain yang tidak terdampak tetap dipakai.

## Bukti visual dan keterbatasan

Folder: `docs/screenshots/historical-redesign/`.

- `final-{1366,1440,982}.png`: viewport asli berisi data sintetis.
  `*-full.png` memperpanjang tinggi viewport untuk seluruh halaman, dengan
  lebar/DPR tetap. Bukan screenshot pada tinggi viewport asli. Capture final
  menunggu animasi bidang yang baru masuk viewport selesai; mask akhir nol.
- `no-publication-{1366,1440,982}.png`: kondisi belum tersedia dengan akun
  sintetis di DB tes. Status produksi dikonfirmasi terpisah baca-saja dalam
  `production-status.json`; screenshot bukan login pada akun produksi.
- `quality-report.png`, `all-on-time.png`, `all-late.png`, `only-exclusions.png`,
  `empty-selection.png`, `keyboard-*.png`, `login-isolation.png` melengkapi bukti.
- `historical-motion.gif`: 1440×900, 10 frame tersimpan, sekitar 2,78 detik,
  filter durasi → tiga kelompok kosong → reset. Interval capture asli
  dipertahankan. **GIF tersampel, bukan video real-time/60 fps**; dekode dan
  perubahan frame di Chrome dibuktikan dalam `gif-browser.json`.

Fingerprint isi `bi_bmt` dan file terlindungi (termasuk Excel raw, dev.cmd,
autentikasi, database/ETL dan halaman yang tidak diubah) sama dengan baseline
sebelum tugas (`integrity-after.json`). Akun integrasi dinonaktifkan oleh
runner; kedua akun browser fixture dinonaktifkan, file rahasia sementara
dihapus, port 8543 ditutup (`cleanup.json`). Hanya proses pengujian milik
tugas yang dihentikan. Database/riwayat tes tidak dihapus.

Tidak ada UAT pengguna/pengujian ponsel. Ketersediaan produksi masih menunggu
alur historis terpisah; redesign tidak memenuhi prasyarat pemuatan itu secara
otomatis. Distribusi hari keterlambatan tetap tersedia dari layanan tetapi
tidak menjadi grafik tambahan dalam halaman ini sesuai fokus terbaru.

Melihat hasil: jalankan `.\dev` dari root, login executive, buka Analisis
Historis. Runtime lama perlu direstart oleh pengguna agar kode baru dimuat;
proses pengguna tidak dihentikan. Produksi akan menunjukkan belum tersedia.
