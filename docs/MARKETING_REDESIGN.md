# Portofolio Marketing — redesign 30 Oktober 2026

Catatan berikut adalah riwayat. Keputusan tahap kelima 17 November 2026 mengganti
dot plot NPF/tabel dengan dua batang horizontal union Perlu Ditinjau dan rasio
tunggakan/outstanding serta ringkasan pilihan. Implementasi dan verifikasi terkini:
[MARKETING_PORTFOLIO.md](MARKETING_PORTFOLIO.md).

Status: siap ditinjau setelah verifikasi fungsi/browser dan integritas akhir.

Lingkup: Marketing saja, menggunakan gaya Beranda/Kualitas/Konsentrasi terbaru.
Referensi desain UI gambar/HTML yang dibaca dan diperiksa secara visual:
`references/pimpinan/portofolio_marketing_bi_bmt_lubuk_malako/`.
Layout perbandingan dot plot/bar dan tabel dipertahankan; Inter lokal,
sidebar abu-abu ramping, kanvas putih, teal, border tipis, radius 12 px dan
kontrol ringkas menggantikan styling lama. Tidak menyalin data atau target
contoh. Tidak menambah model, tren, penilaian terbaik/terburuk atau fitur baru.

## Kebutuhan keputusan dan informasi

| Kebutuhan | Informasi dan visual | Tindakan |
|---|---|---|
| Membandingkan kondisi pembiayaan | Dot plot NPF tiap marketing, sumbu mencakup nol; referensi NPF gabungan | Filter marketing AND sektor, reset |
| Membandingkan nominal tertunggak | Satu grafik batang horizontal menggantikan dot plot | Pilih jenis grafik; sorot marketing |
| Memahami konteks rasio | Tooltip jumlah kontrak, outstanding KL/D/M dan total outstanding marketing; tabel nominal lengkap | Buka Pemantauan dengan marketing/sector asal |

Mengikuti pemetaan keputusan dalam `HOME_REDESIGN.md`, PRD, dan definisi KPI.
NPF marketing = outstanding KL/D/M marketing / outstanding marketing pada
filter yang sama. NPF gabungan dari total nominal cakupan, bukan rerata rasio.
Kontrak menunggak dan KL/D/M dapat tumpang tindih. Ukuran portofolio dan NPF
tidak menjadi penilaian tunggal pegawai. Tanggal posisi unknown tetap di header.

## Perubahan

- `pages/executive/marketing.py`: shell/marker opt-in, guard dan satu tindakan
  baca snapshot tetap. URL `/portofolio-marketing` dan key sesi/widget tetap.
- `src/ui/executive/marketing.py`: ringkasan ringkas, tooltip nilai penuh serta
  jumlah kontrak, referensi nominal gabungan, tabel delapan kolom dengan nominal
  penuh. Tidak ada SQL/rumus KPI baru. Skala Decimal yang sudah tersedia tetap.
  Kosong, nol dan unknown tidak mendapat rasio palsu. Garis gabungan hilang
  bila NPF tidak lengkap/tidak tersedia; alasan tetap terlihat.
- `assets/css/marketing.css`: stylesheet dikonsolidasikan, tanpa override
  bertingkat. Satu geometri label/track/grid/sumbu melalui properti CSS bersama.
  Nama panjang dibungkus, nilai rata kanan; tabel boleh scroll internal.
- `assets/js/marketing.js`: DOM dan sorotan lokal sesi dipertahankan jika
  payload sama; kelompok yang hilang tidak mempertahankan sorotan lama.
  Tidak ada cache global identitas/data, query, timer atau observer baru.
- `assets/css/executive_modern_shell.css`: menambah marker Marketing pada
  selector opt-in; halaman lain dan login tidak berganti desain.
- `assets/js/motion.js`: opt-in Marketing memakai controller yang sudah ada:
  dot fade 340 ms, plot/label fade 240 ms, batang tumbuh 540 ms dari baseline.
  Tidak menginterpolasi persen menjadi rupiah atau menggeser titik ke posisi
  sementara. Kemunculan ringkasan hanya saat masuk; metrik/filter memperbarui
  grafik terkait. Cancellation/reduced-motion dan cleanup bersama tetap.

`read_marketing_portfolio` tetap memakai `get_concentration(group_by='marketing')`
dengan satu snapshot READ ONLY/REPEATABLE READ. Guard aktif/role, publikasi,
kamus, filter, callback whitelist dan validasi versi drilldown tidak diubah.
Tidak membaca Excel saat interaksi. Nomor rekening tidak masuk layanan/UI ini.

## Verifikasi terarah

- 15 tes unik lulus: 3 presentasi redesign, 3 skala/satuan sumbu, 5 integrasi
  Marketing (penyebut sendiri, agregat gabungan, filter/drilldown, snapshot,
  kosong/nol/unknown, guard/reset/error aman), dan 4 motion/scope bersama.
  Tes presentasi diulang setelah caption terakhir berubah; bukan suite penuh.
  Integrasi menulis hanya ke database baru `bi_bmt_test_*`; akun yang dibuat
  oleh runner dinonaktifkan setelah selesai (`unit-integration.json`).
- Chrome headless melalui **app.py asli**, login Argon2id sintetis, port 8542.
  Grafik/tabel/ringkasan dan garis gabungan diperiksa terhadap layanan pada
  filter marketing, sektor, kombinasi, dan reset. Kedua filter tujuan drilldown
  Pemantauan benar; sorotan tidak mengubah nilai/penyebut.
- 1366×768 DPR1, 1440×900 DPR1, 982×776 DPR1,25: overflow halaman 0, sembilan
  menu dan logo benar-benar terlukis, sidebar buka/tutup dan keyboard Enter/
  fokus jelas. Inter lokal termuat. Label/nilai tidak bertabrakan. 249 sampel
  kontras teks lulus 4,5:1; minimum 5,475:1.
- Satu marketing, outstanding nol, hasil kosong, unknown mapping, unknown
  kolektibilitas dan seluruh nilai nol diperiksa. Kasus publikasi khusus
  dibuat hanya pada DB sintetis, pointer tes dipulihkan tanpa menghapus
  riwayat. NPF tidak tersedia tidak diubah menjadi 0%; batang nol tidak
  mendapat panjang palsu.
- Hover dan rerun pencarian menu tidak mengulang animasi atau mengganti DOM
  grafik. Klik metrik saat batang aktif membatalkan job lama. Filter cepat
  berakhir pada nominal/label pilihan terakhir. Reduced-motion langsung final.
- Frame terukur batang: skala 0,110 → 0,606 → 0,898 → 1; panjang final tepat.
  Posisi titik terhadap sumbu meleset maksimum 0,012 CSS px, garis referensi
  0,007 CSS px (kuantisasi browser). Perubahan jenis grafik tetap langsung
  memakai satuan baru, tanpa interpolasi kontrak/persen/nominal.
- Regresi browser Beranda/Kualitas/Konsentrasi: geometri/font/warna baseline
  sama; animasi batang, donut, treemap dan nilai counter akhir tetap benar.
  Logout/login kembali tidak membawa offset atau marker Marketing; admin
  tidak mendapatkan navigasi executive. Kompilasi dan diff check dijalankan.

## Bukti dan keterbatasan

Folder lokal: `docs/screenshots/marketing-redesign/`.
`functional.json`, `remaining.json`, `motion-final.json` dan `unit-integration.json`
menyimpan hasil; `before-1440.png`, `final-{1366,1440,982}.png` dan
`final-arrears-{1366,1440,982}.png` adalah screenshot viewport asli.
Varian `*-full.png` memperpanjang tinggi viewport untuk seluruh halaman,
lebar/DPR tetap; bukan pengambilan pada tinggi viewport asli.

`marketing-motion.gif` adalah rekaman Chrome tersampel pada 1440×900,
dengan interval frame asli dipertahankan: ganti grafik → sektor → NPF →
marketing → reset. **Bukan video real-time/60 fps.** Metadata akhir tersimpan
di `recording.json`; dekode dan perubahan frame Chrome di `gif-browser.json`.
Rekaman final: 25 frame tersimpan, sekitar 7,06 detik.

Kontrol tetap dapat digunakan saat efek berjalan. Satu sampel batang baru
terpasang sekitar 332 ms sejak klik dan kemudian dibatalkan untuk menguji
respons pergantian metrik. Durasi efek terpisah 240/340/540 ms; angka tersebut
bukan waktu seluruh proses atau bukti peningkatan performa. Tidak mengulang
benchmark aplikasi atau mengklaim hasil sintetis mewakili sesi pengguna.

Pada 982 px tabel lengkap perlu scroll internal. Nama panjang dibungkus;
tooltip native menjelaskan nilai tepat. Tidak menguji ponsel atau UAT pengguna.

Fingerprint `bi_bmt` dan seluruh file terlindungi (termasuk Excel raw,
dev.cmd, autentikasi, layanan/ETL dan halaman lain) sama dengan baseline
sebelum tugas (`integrity-after.json`). Akun integrasi dinonaktifkan oleh
runner, kedua akun browser fixture dinonaktifkan, file rahasia sementara
dihapus, dan port 8542 ditutup (`cleanup.json`). Tidak menghentikan server
pengguna atau menghapus database/riwayat tes. Tidak ada commit/push.

Untuk melihat: jalankan `.\dev` dari root, login executive, buka Portofolio
Marketing. Runtime lama perlu direstart oleh pengguna agar kode/komponen baru
dimuat; tugas tidak menghentikan server pengguna. Berhenti di Marketing untuk
tinjauan, tidak melanjutkan redesign halaman lain.
