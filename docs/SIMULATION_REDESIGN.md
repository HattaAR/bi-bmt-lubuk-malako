# Redesign Simulasi Jadwal — 30 Oktober 2026

Simulasi saja memakai shell Inter lokal, putih/teal dan sidebar modern.
Referensi desain UI: `references/pimpinan/simulasi_jadwal_bi_bmt_lubuk_malako/`
(`screen.png`, `code.html`), diselaraskan dengan Beranda/Kualitas terbaru.
Urutan: pilih kontrak anonim → tanggal pertama/jumlah bulan → Hitung → hasil,
grafik sisa pokok, alternatif dan tabel lengkap. Hasil belum dihitung tidak
diganti angka contoh. Pada ruang konten <900 px form/hasil ditumpuk.

## Kontrak data dan grafik

- Layanan `src/services/simulation.py` dan pembaca database tidak berubah.
  Outstanding dari satu publikasi; Decimal, bulan kalender/EOM/kabisat,
  pembulatan reguler turun Rp0,01 dan sisa pembayaran terakhir dipertahankan.
- Grafik **Sisa Pokok dalam Skenario** menyalin saldo/tanggal/pembayaran dari
  `result['schedule']`. Tidak menghitung rumus pembayaran kedua di UI.
- Sumbu horizontal adalah urutan peristiwa, bukan hari: Awal = sebelum
  pembayaran pertama; P1 = setelah pembayaran pertama pada tanggal input yang
  sama, kemudian P2 dst. Tooltip dan tabel memuat tanggal/nominal lengkap.
  Jalur SVG hanya horizontal/vertikal; sumbu nominal mulai nol. Total jadwal
  persis outstanding, saldo akhir nol. Pokok nol menghasilkan garis datar nol.
- Hasil tidak valid/incomplete tidak digambar. Kontrak/input/publikasi berubah
  membatalkan hasil lama. Tidak ada perubahan kontrak, NPF, kolektibilitas,
  prioritas, skor, akad atau data pembayaran aktual.
- Kembali dari detail Pemantauan menyimpan konteks pencarian/filter/sort/halaman
  secara terpisah dari widget yang dibersihkan Streamlit. Konteks dikonsumsi
  sekali sebelum widget Pemantauan dibentuk. Drilldown baru yang mengganti atau
  membersihkan detail mengalahkan konteks lama. Guard dan pemeriksaan versi
  tetap berjalan; tidak menyimpan kredensial pada konteks ini.

## Render dan animasi

`st.html` pada versi terpasang menghapus SVG (diagnosis browser: SVG/path=0).
Grafik lokal dipasang melalui CCv2 `simulation_step_view`, `isolate_styles=False`.
Bridge `assets/js/simulation_step.js` hanya memperbarui HTML lokal ketika berubah;
tidak menambah observer, timer, koneksi atau controller. CSS tetap scoped.
Controller motion yang sudah tersedia menangani hasil/reveal dengan identitas
publikasi, kontrak, pokok, tanggal dan periode; cancel/reduced-motion dipertahankan.
Durasi hasil 240 ms dan reveal 440 ms. Tabel/alternatif tidak beranimasi per baris.

## Pemeriksaan yang dijalankan

- 17 tes awal lulus: 4 matematika, 6 database/UI/snapshot/read-only, 3 grafik,
  4 motion; empat tes UI/grafik diulang setelah renderer CCv2 berubah dan lulus.
- Satu regresi tambahan pemulihan konteks kembali lulus (18 tes unik total).
  AppTest memakai konteks return terisolasi karena registry navigasi dialog
  tidak lengkap dalam harness; tombol/navigasi tanpa patch diuji browser asli.
- Browser Chrome melalui **app.py asli**, akun Argon2id sintetis/database baru,
  port 8544: detail Pemantauan → Simulasi → kembali, pilihan/pencarian kontrak,
  Hitung/Reset, alternatif, tanggal kosong, pembulatan, nol/nominal kecil,
  akhir bulan/kabisat, input cepat dan invalidasi versi lama lulus.
- Setiap titik/tooltip cocok dengan baris jadwal layanan dan tabel; total tepat,
  saldo nonnegatif dan nol di akhir. Sidebar, Inter aktual, fokus keyboard,
  serta overflow diperiksa pada 1366×768, 1440×900, 982×776 DPR 1,25.
  Overflow horizontal halaman=0 pada ketiganya; 216 sampel kontras ≥5,40:1.
- Reveal nyata tersampel: 328 ms clip kanan 92%, 420 ms 35,37%, 557 ms 6,75%,
  960 ms selesai; angka saldo pada seluruh sampel identik. Klik input membatalkan
  efek/hasil lama; hover tidak replay; reduced-motion langsung final. Kontrol
  tetap bisa dioperasikan selama efek. Ini sampel browser sintetis, **bukan**
  benchmark peningkatan performa atau waktu pasti pada komputer pengguna.
- Regresi terarah Beranda, donut Kualitas, dot plot Marketing dan logout/login
  admin tanpa akses executive lulus. Geometri/font/warna Beranda/Kualitas cocok
  baseline. Kompilasi dan pemeriksaan whitespace dijalankan terarah.

## Bukti dan batasan

Direktori bukti lokal (diabaikan Git): `docs/screenshots/simulation-redesign/`.
`before-{form,result}-1440.png`, `form-{1366,1440,982}.png`,
`result-{1366,1440,982}-full.png`, `zero-outstanding.png`, `login-isolation.png`.
`simulation-motion.gif`: 13 frame, 2.762 ms, 1440×900, interval capture asli;
**GIF tersampel sekitar 4–7 fps**, bukan video real-time/60 fps. Terdekode dan
frame berubah di Chrome (`gif-browser.json`). Alur Hitung → ubah 3 ke 6 bulan
(hasil hilang) → Hitung ulang. Screenshot final memakai klik pointer nyata;
popup kalender tidak menutupi hasil.

Ringkasan tes: `unit-integration.json`, `ui-component.json`,
`return-state-test.json`; browser: `functional.json`, `remaining.json`,
`return-state.json`. Skrip yang dipelihara berada di `scripts/` dan tes di
`tests/`, bukan hanya dalam direktori screenshot.

Margin, biaya, penghematan akad lama dan persetujuan restrukturisasi tetap tidak
tersedia. Kontrol tanggal/selectbox native berbeda detail dari HTML referensi.
Tidak dilakukan UAT pengguna, pengujian ponsel, atau benchmark seluruh aplikasi.
Pemuatan/publikasi historis produksi tetap pekerjaan terpisah.

Untuk melihat: jalankan `./dev` dari root, login executive lalu Simulasi Jadwal.
Mode runtime memerlukan restart server milik pengguna agar kode baru dimuat;
server pengguna tidak dihentikan oleh tugas ini.

## Integritas dan cleanup akhir

`integrity-after.json`: fingerprint isi produksi `bi_bmt` identik baseline;
Excel raw, dev.cmd, autentikasi, entrypoint, layanan/database/ETL dan aset lain
yang dilindungi juga identik. Tambahan empat baris pemulihan konteks pada
`monitoring.initialize` diperiksa persis terhadap source baseline, bukan
mengecualikan seluruh file; tidak ada perubahan tampilan Pemantauan baru.
Baseline asli tidak ditulis ulang. Akun sintetis setiap runner dinonaktifkan,
berkas kredensial browser dihapus setelah pemindaian bukti, Chrome pengujian
ditutup, server milik tugas pada 8544 berhenti dan port tidak lagi listen.
Tidak menghapus dataset/riwayat tes atau menghentikan server pengguna.

File implementasi: `pages/executive/simulation.py`,
`src/ui/executive/{simulation,monitoring}.py`, `assets/css/simulation.css`,
opt-in `assets/css/executive_modern_shell.css`,
`assets/js/{simulation_step,motion}.js`. Fixture/check/runner Simulasi,
helper finalize fixture, tes simulasi dan dokumentasi terkait diperbarui.
