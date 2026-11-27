# Demo lokal alur Admin — 9 November 2026

Paket **sepenuhnya fiktif** berada di `data/demo/admin/` dan diabaikan Git.
Ini aplikasi asli, login/role dan middleware asli, parser/ETL/publikasi asli.
Tidak memakai port 8501, konfigurasi pengguna atau data/akun `bi_bmt`.

## Menjalankan dan login

Dari root proyek, satu perintah untuk latihan:

```powershell
.\data\demo\admin\JALANKAN_DEMO.cmd
```

Alternatif yang setara:

```powershell
.\.venv\Scripts\python.exe scripts/demo_admin.py serve
```

URL awal paket ini: **http://127.0.0.1:8581**. Port sebenarnya tercatat dalam
`data/demo/admin/private/config.json`; setup memilih port kosong pada rentang
8581–8595. Launcher menolak port yang sedang dipakai dan tidak menghentikan proses
lain. Gunakan satu terminal demo. Penanda **Data Demo · seluruh data fiktif**
terlihat agar browser demo tidak tertukar dengan aplikasi biasa.

Buka file privat berikut sendiri untuk memperoleh akun admin dan pimpinan:

```powershell
notepad .\data\demo\admin\private\AKUN_DEMO.txt
```

Password tidak ditaruh di panduan, argumen launcher atau laporan pengujian.
Admin hanya mengelola data; pimpinan hanya melihat dashboard. Untuk memperlihatkan
hasil publikasi, logout admin kemudian login akun pimpinan di browser demo.
Jangan login akun produksi pada aplikasi demo.

## File dan metadata

Pilih **Pembiayaan Aktif** pada alur Unggah & Validasi. Ketiga file ada di:

```text
data/demo/admin/files/demo_01_valid.xlsx
data/demo/admin/files/demo_02_pembaruan.xlsx
data/demo/admin/files/demo_03_validasi_gagal.xlsx
```

Sheet semua file: `SQLRESULT`. Rekening berupa teks `000DEMO…`, kode marketing
`DM01`–`DM03`, sektor `DS01`–`DS03`; bukan rekening/nama sumber BMT. Nominal berupa
angka, tanggal berupa tanggal Excel. Kamus `referensi/kamus_demo.xlsx`, sheet
`SQLRESULT1`, sudah dikonfigurasi server demo. **Kamus tidak diunggah lewat UI**.
Tidak ada penggabungan baris kontrak dengan kamus.

| Isian | File 01 | File 02 | File 03 |
|---|---|---|---|
| Nama laporan | Demo Fiktif — Posisi Juli 2026 | Demo Fiktif — Posisi Agustus 2026 | Demo Fiktif — Uji Validasi Gagal |
| Waktu ekspor belum diketahui | Tidak dicentang | Tidak dicentang | Tidak dicentang |
| Bulan/tahun ekspor | Agustus / 2026 | September / 2026 | September / 2026 |
| Tanggal ekspor lengkap | 01/08/2026 | 01/09/2026 | 01/09/2026 |
| Tanggal posisi unknown | Tidak dicentang | Tidak dicentang | Tidak dicentang |
| Tanggal posisi | 31/07/2026 | 31/08/2026 | 31/08/2026 |

Cakupan yang sama untuk kedua snapshot:

> DEMO SINTETIS — seluruh pembiayaan cabang fiktif; bukan data BMT.

Tanggal ini bagian dari skenario fiktif, bukan tanggal posisi produksi.
Tanggal ekspor tidak dipakai sebagai pengganti tanggal posisi.

## Urutan presentasi

1. Login **admin demo**, buka Unggah & Validasi. Isi metadata File 01 dan pilih
   `demo_01_valid.xlsx`, lalu **Baca & Periksa File**.
2. Tunjukkan baris/rekening unik, nominal dan temuan nyata. Tidak ada blocking.
   Warning yang tetap ada: urutan angsuran belum diverifikasi dan tunggakan margin
   semuanya nol. Ini bukan kesalahan blocking; indikator terkait tetap dibatasi.
   Tinjau temuan, lalu centang **Saya telah meninjau warning…**.
3. Klik **Muat Kandidat**. Ini terpisah dari validasi dan belum mengubah dashboard.
   Setelah selesai, klik **Lanjut ke Konfirmasi** (preview publikasi).
4. Tinjau kandidat, rekonsiliasi dan sumber aktif sebelumnya. Centang konfirmasi
   dampak publikasi, lalu **Terbitkan ke Dashboard**. Perhatikan hasil publikasi
   sebenarnya; jangan menganggap sekadar preview telah menerbitkan data.
5. Logout, login **pimpinan demo**, buka Beranda/Kualitas. Cocokkan angka File 01.
6. Logout dan login admin kembali. Ulangi dengan File 02 dan metadatanya, lalu
   publikasi. Sumber aktif berubah ke snapshot File 02, bukan gabungan dua bulan.
   Login pimpinan untuk memperlihatkan perubahan KPI/grafik. Tidak mengaktifkan
   fitur tren yang mesin/kesebandingan periodenya belum tersedia.
7. Login admin, buka Riwayat Unggahan: kedua versi tetap ada; File 02 digunakan
   dashboard, File 01 pernah diterbitkan. Kamus tidak menjadi baris pembiayaan lain.
8. Unggah File 03: validator asli menolak nominal outstanding negatif pada baris
   Excel 3 dan rekening berulang pada baris Excel 9 (sama dengan baris 2).
   **Muat Kandidat** tidak dapat digunakan; publikasi aktif File 02 tetap.

Pada file yang gagal, temuan sementara validator juga bisa memuat warning tanggal
posisi sebelum metadata kandidat berhasil ditetapkan. Dua penghambat tetap menjadi
alasan penolakan; warning tersebut tidak berarti file boleh diterbitkan. Riwayat
gagal yang belum tersimpan tidak dibuat-buat menjadi baris riwayat.

Kolom/batas parser dan aturan publikasi tidak diubah agar contoh dapat lolos.
Pembiayaan Lancar dengan tunggakan pada File 01 sengaja dibuat untuk menjelaskan
alasan masuk Perlu Ditinjau; bukan karena skor model.

## Angka yang dicocokkan

| Ukuran | File 01, Juli | File 02, Agustus |
|---|---:|---:|
| Kontrak aktif | 8 | 10 |
| Nominal awal | Rp89.000.000 | Rp119.000.000 |
| Outstanding pokok | Rp63.000.000 | Rp81.000.000 |
| Tunggakan pokok | Rp4.500.000 | Rp1.500.000 |
| Kontrak menunggak | 5 | 3 |
| Kontrak KL/D/M | 4 | 3 |
| Outstanding KL/D/M | Rp15.000.000 | Rp6.000.000 |
| NPF | 23,809524% (UI 23,81%) | 7,407407% (UI 7,41%) |
| L / KL / D / M | 4 / 2 / 1 / 1 | 7 / 1 / 1 / 1 |

NPF = outstanding KL/D/M ÷ outstanding snapshot tersebut × 100%, bukan rata-rata
rasio dan bukan tunggakan ÷ outstanding. Menunggak dan KL/D/M beririsan; jumlahnya
tidak ditambahkan. `expected-kpi.json` menyimpan angka lengkap per file; tes juga
memeriksa total manual di atas secara independen.

## Reset aman dan kembali ke aplikasi biasa

Tekan **Ctrl+C hanya pada terminal demo**. Kemudian dari root proyek:

```powershell
.\.venv\Scripts\python.exe scripts/demo_admin.py reset --confirm-new-demo
.\data\demo\admin\JALANKAN_DEMO.cmd
```

Reset membuat database **baru** dengan nama berpola `bi_bmt_demo_admin_<acak>`.
Pointer/fakta awal kosong, akun demo baru dibuat, dan file kredensial saat ini
diperbarui. **Database/generasi lama tidak dihapus atau dikosongkan**; riwayat demo
sebelumnya tetap tersimpan. Tutup tab lama dan login ulang memakai kredensial
baru. Workbook yang sudah ada tidak ditimpa; isi berbeda akan ditolak, bukan
diam-diam diganti. Tidak ada `DROP DATABASE`, penghapusan riwayat atau reset produksi.

Untuk kembali ke aplikasi biasa, Ctrl+C di terminal demo kemudian:

```powershell
.\dev
```

Jika aplikasi biasa sudah berjalan di terminal lain, cukup kembali ke tab
`http://127.0.0.1:8501`; tidak perlu menghentikan atau menjalankan server kedua
untuk aplikasi biasa. Environment demo hanya berlaku dalam proses launcher demo.

## Isolasi dan verifikasi

Konfigurasi privat/generasi ada di `data/demo/admin/private/`; jangan membagikan
folder ini atau memindahkannya ke static/assets. Akun MySQL demo baru hanya
memiliki SELECT/INSERT/UPDATE/DELETE pada database demo miliknya. Akun aplikasi
dibuat lewat bootstrap admin dan pembuatan executive resmi, tanpa menyalin akun
produksi. Setiap koneksi launcher dicek targetnya; nama target/reset divalidasi.
Skema diambil sebagai definisi DDL tanpa menyalin data; lookup kolektibilitas
dibentuk dari konstanta L/KL/D/M/UNKNOWN. Model dimatikan pada konfigurasi demo.

Ketersediaan teknis tanggal posisi tidak otomatis mengaktifkan mesin tren.
Demo ini alur publikasi aktif saja; unggah historis, transaksi, perubahan kontrak,
penyimpanan skor dan training tidak ditambahkan.

## Hasil pemeriksaan paket

- Dua XLSX valid diterima parser asli (8/10 rekening unik; seluruh kode terpetakan).
  File ketiga ditolak dengan `ACCOUNT_DUPLICATE` dan `CORE_MONEY_INVALID`.
- Browser Chrome pada app.py/launcher/middleware asli menjalankan login admin,
  unggah, validasi, acknowledgement warning, muat kandidat, preview, konfirmasi,
  publikasi, logout dan login pimpinan untuk **kedua file valid**. File gagal
  tidak dapat dimuat/publish; pointer demo tetap versi kedua.
- Dashboard dan layanan KPI cocok dengan total manual/Decimal per snapshot.
  Pemeriksaan screenshot menunggu span angka visual selesai beranimasi, bukan
  hanya teks final pembaca layar. Riwayat menunjukkan dua versi, satu aktif;
  kamus tidak menjadi unggahan pembiayaan tambahan.
- Lima tes terarah memeriksa nama database aman, total manual terpisah, identitas
  fiktif bertipe teks, metadata posisi/cakupan, serta isolasi penanda demo.
- Pemeriksaan integritas membandingkan fingerprint produksi dan hash berkas raw,
  model/ZIP, `.env`, requirements, dev.cmd dan launcher. Login MySQL demo juga
  dibuktikan tidak dapat membaca fakta produksi (query LIMIT 0 ditolak).

Bukti di `data/demo/admin/bukti/`: `browser.json`, `integrity-after.json`,
`file-{1,2}-upload.png`, `file-{1,2}-validation.png`, `file-{1,2}-preview.png`,
`file-{1,2}-dashboard.png`, `history-two-publications.png`, `invalid-blocked.png`.
Pemeriksaan browser paket ini menggunakan desktop 1440×900, bukan pengujian
ulang semua halaman/viewport proyek. Diagnostik awal skrip browser dipisahkan
dari screenshot final; parser maupun UI input tidak diubah untuk mengatasinya.

**Kondisi saat diserahkan:** server demo tidak dibiarkan berjalan. Konfigurasi
saat ini menunjuk generasi baru yang kosong (belum ada kandidat/publikasi), siap
untuk latihan File 01. Launcher CMD, login admin dan pimpinan, penanda demo,
keadaan belum ada publikasi dan logout sudah diperiksa pada generasi kosong
ini. Dua database demo pengujian sebelumnya tetap tersimpan; bukti berada pada
`bukti/demo-generations.json`, `smoke.json`, serta `integrity-after.json`.
Kredensial dalam AKUN_DEMO.txt adalah milik generasi terbaru yang akan diluncurkan.
