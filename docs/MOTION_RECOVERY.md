# Animasi dan waktu tampil — 2 November 2026

Desain, formula, query, guard, dan snapshot publikasi dipertahankan. Pengujian
melalui `app.py` asli, launcher development, akun/database sintetis port 8550.

## Temuan dan perubahan

- Beranda masih menghasilkan event animasi pada baseline; tidak terbukti seluruh
  controller hilang. Pada Konsentrasi hanya treemap yang beranimasi: tidak ada
  counter angka dan tidak ada panel masuk. Fade 0,85→1 sangat samar.
- Ringkasan nominal/porsi terbesar dan persentase setiap bidang kini memakai
  counter bersama, dengan nilai akhir Decimal dari formatter. Luas treemap,
  tooltip, legenda dan tabel tidak diubah. Tabel tidak dihitung per frame.
- Konsentrasi mengikuti lifecycle modern: panel hanya saat masuk halaman,
  angka/treemap setelah data atau metrik berubah; sorotan tidak memutar ulang.
  Counter rupiah/kontrak memakai satuan yang benar, bukan fallback persen.
- Panel masuk memakai fade 0,45→1 dan gerak 8 px; treemap fade/gerak 5 px.
  Angka sekitar 760 ms, treemap 560 ms, panel 320 ms. Tidak ada sleep/delay query,
  overlay, controller tambahan, atau pengubahan geometri.
- Pemindaian modul development terbukti memakan 745–1.347 ms pada baseline,
  sementara pembacaan data fixture 14–152 ms. Definisi UI dan layanan dipersiapkan
  saat launcher development mulai, tanpa mengeksekusi halaman atau membaca data.
  Ini memindahkan impor pertama dari navigasi ke startup, bukan cache otorisasi.
  Pemindaian pertama/login masih mahal; bukan perbaikan menyeluruh semua waktu muat.
- Pada simpan sumber beruntun, mode fast rerun sempat mencatat `KeyError` saat
  impor. Development kini memakai opsi resmi `runner.fastReruns=false` agar run
  berikutnya mengantre pada runner yang sama. RunOnSave tetap aktif, runtime
  tanpa --dev tidak diubah. Uji simpan CSS/modul, refresh dan logout sesudahnya
  lulus; bukan jaminan hot reload serentak pada banyak sesi pengguna.

## Pengukuran setara

Chrome headless 982×776 CSS px, DPR 1,25, database/akun/urutan navigasi sama.
`first_ms` adalah panel masuk DOM; `done_ms` adalah status script notRunning,
bukan durasi animasi atau jaminan raster semua bagian di bawah layar.

| Tahap | Sebelum: DOM / script (ms) | Sesudah: DOM / script (ms) |
|---|---:|---:|
| Beranda, kunjungan pertama setelah login | 1.110 / 1.124 | 552 / 559 |
| Beranda, median dua kunjungan ulang | 403 / 411 | 277 / 287 |
| Konsentrasi, median tiga kunjungan ulang | 350 / 352 | 325 / 327 |

Konsentrasi sudah dibuka saat login, sehingga angka tersebut bukan cold visit.
Tabel memakai hasil `after-serialized.json` setelah konfigurasi rerun final;
`after.json` menyimpan eksperimen sebelumnya. Sampel kecil ini menunjukkan
perbaikan Beranda dalam fixture, belum membuktikan seluruh halaman lebih cepat.
Startup/login dapat tetap memerlukan beberapa detik untuk watcher modul.
Keamanan, watcher perubahan kode dan runOnSave tidak dimatikan demi angka ini.
Hasil sintetis ini bukan pengukuran sesi browser pengguna.

Kontrol metrik digunakan saat animasi berjalan, lalu diuji klik cepat. Pergerakan
angka dan event akhir direkam terpisah dari kesiapan script. Counter/treemap
berjalan tanpa rerun atau query pada setiap frame; efek dapat selesai setelah
script siap. Batas akhir selalu teks formatter yang sama dengan layanan.

## Verifikasi dan bukti

- 22 tes terarah launcher, Konsentrasi, motion, Beranda dan Kualitas lulus.
  Setelah koreksi elemen counter agar font nominal tetap 23 px, delapan tes
  Konsentrasi/motion diulang dan lulus. Kompilasi modul berubah lulus.
- Browser: metrik dua arah, kombinasi filter marketing/sektor, reset, sorotan,
  klik cepat, reduced-motion, nilai akhir, serta regresi Beranda/Kualitas.
- Tampilan 1366×768, 1440×900, dan 982×776 DPR 1,25; tanpa overflow halaman.
  Fokus keyboard, pewarisan font ringkasan, dan tidak adanya animasi sidebar
  diperiksa. CSS/layout tidak diubah untuk menutupi masalah angka.
- Refresh dan simpan CSS/modul UI otomatis mempertahankan login/controller;
  logout menghapus controller. File uji sementara dikembalikan ke byte semula.
- `docs/screenshots/motion-recovery/before.json`, `after-serialized.json`, `final.json`,
  `lifecycle.json`, `server-timings.jsonl`, dan `frames.json` menyimpan bukti.
  `final-1366.png`, `final-1440.png`, `final-982.png` memakai data sintetis.
  `motion.gif` adalah GIF tersampel dengan durasi frame pengambilan, bukan video
  real-time 60 fps. Pemutaran/filter/metrik/reset dapat diperiksa di sana.

Verifikasi integritas terakhir cocok dengan baseline produksi dan 75 berkas
terlindungi (pengecualian hanya aset motion yang memang diotorisasi). Excel raw,
database produksi, dan dev.cmd tidak berubah. Akun fixture dinonaktifkan,
kredensial dihapus, dan server pengujian 8550 ditutup melalui marker miliknya.
Server pengguna tidak dihentikan. Peringatan transport Windows ketika browser
uji ditutup tetap dapat terjadi; tidak sama dengan kegagalan render aplikasi.

## Melihat hasil

Karena launcher berubah, restart sekali dari terminal milik pengguna:

```powershell
# Ctrl+C pada terminal aplikasi, lalu:
.\dev
```

Setelah itu, simpan perubahan UI seperti biasa. Prefers-reduced-motion tetap
menghasilkan nilai final langsung. Runtime tanpa --dev tetap tersedia dan
memerlukan restart setelah perubahan sumber, seperti sebelumnya.
