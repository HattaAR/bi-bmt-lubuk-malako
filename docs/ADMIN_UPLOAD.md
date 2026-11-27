# Admin — Unggah & Validasi Data

Implementasi/verifikasi 28 Oktober 2026. Referensi desain UI: pasangan
`screen.png`/`code.html` di `references/admin/unggah_file/`, `periksa_data/`,
dan `terbitkan/`. Satu halaman dengan tiga tahap. Halaman baca-saja
Riwayat Unggahan kini diimplementasikan dan diverifikasi terpisah;
lihat [ADMIN_HISTORY.md](ADMIN_HISTORY.md) untuk sumber, kontrol, dan batasannya.

## Penggunaan

### Redesign 31 Oktober 2026

Gaya putih–teal mengikuti workspace pimpinan terbaru; referensi desain UI
admin tetap menjadi acuan isi/alur. Aktivasi terbatas pada
`src/ui/admin/upload.py` melalui `assets/css/admin_upload_redesign.css`.
Shell bersama diekstrak ke `assets/css/admin_modern_shell.css` pada pekerjaan
Riwayat Unggahan berikutnya (31 Oktober), dengan regresi UI/sidebar pada tiga
viewport; tampilan/alur unggah dipertahankan. Lihat [ADMIN_HISTORY.md](ADMIN_HISTORY.md).
Tidak mengubah layanan, reader, guard, key lama, schema atau navigasi.

- Penanda tahap ringkas, noninteraktif; tahap terkunci menyebut prasyarat.
- Metadata dan unggahan native dirapikan. Waktu ekspor/tanggal posisi tetap
  terpisah, awalnya kosong dan unknown. Historis tetap belum tersedia di alur ini.
- Penghambat berwarna merah, warning kuning, hasil lulus teal; label tekstual
  tetap ada. Detail temuan dan pratinjau mempertahankan lineage tanpa rekening.
- Preview menampilkan rekonsiliasi sumber–database yang benar-benar diperiksa
  layanan. Detail warning serta pemetaan kolom dimuat saat expander dibuka.
- Validasi → **Muat Kandidat** → preview → konfirmasi → **Terbitkan ke Dashboard**
  tetap tindakan terpisah. Kegagalan dan preview kedaluwarsa ditangani layanan
  existing; tidak ada publikasi dari render/rerun biasa.
- Transisi panel 260 ms memakai CSS scoped dan DOM native ber-key. Tidak ada
  observer, timer/controller tambahan, progress palsu atau penundaan data.
  Reduced-motion langsung menampilkan panel.

Verifikasi terarah: 18 tes batas/integrasi/CLI lulus, termasuk rollback,
idempotensi load/publish, preview kedaluwarsa, file berubah, perubahan metadata,
konfirmasi wajib serta penolakan executive/pencabutan role. Browser Chrome
melalui app.py asli menggunakan akun, Excel dan database sintetis di port 8547;
sembilan kombinasi tahap/viewport (1366×768, 1440×900, 982×776 DPR 1,25)
diperiksa, termasuk font Inter yang benar-benar dirender, fokus teal 2 px,
kontras teks aktif, sidebar buka/tutup dan overflow. Kontrol disabled tidak
dihitung sebagai teks aktif dalam pemeriksaan kontras.
Minimum 546 sampel teks aktif: 4,7588:1. Pemeriksaan tambahan setelah perubahan
metadata memastikan 4/4/2 kolom pada tiga viewport, tanpa overflow; expander
pemetaan tidak membentuk detail saat tertutup. Navigasi ke Riwayat mengembalikan
sidebar 240 px dan kanvas existing, tanpa marker desain unggah.

Bukti final berada di `docs/screenshots/admin-upload-redesign/final/`:
`browser.json`, screenshot `stage-{1,2,3}-{width}-full.png`, `blocking-982.png`,
`publish-warning-detail.png` dan `admin-upload-flow.gif`. GIF adalah tangkapan
tersampel dengan durasi frame mengikuti waktu capture, bukan video 60 fps.
GIF final (19 frame, sekitar 3,92 detik) dibuka dan terbukti bergerak di Chrome.
Riwayat Unggahan mempertahankan desain existing dan menjadi pekerjaan berikutnya.

Pemeriksaan dapat diulang pada fixture baru dengan:

```powershell
.venv\Scripts\python.exe scripts/admin_upload_redesign_fixture.py prepare
.venv\Scripts\python.exe scripts/admin_upload_redesign_fixture.py serve
# Terminal lain, hanya untuk fixture tersebut:
.venv\Scripts\python.exe scripts/check_admin_upload_redesign.py --url http://127.0.0.1:8547 --output docs/screenshots/admin-upload-redesign/final
```

Fixture menolak menimpa konfigurasi/bukti yang sudah ada. Untuk pengulangan
terpisah, gunakan lokasi bukti/secret baru di launcher; jangan menghapus
riwayat database agar tes tampak bersih. Tutup server tes melalui marker
`server.stop` milik fixture, lalu jalankan `finalize` untuk pemeriksaan
integritas dan penghapusan secret/deaktivasi akun sintetis. Server pengguna
tidak dihentikan. Untuk melihat aplikasi normal, gunakan `.\dev` dan login
admin; mode runtime memerlukan restart milik operator agar perubahan kode dimuat.

Finalisasi tugas: `scripts/finalize_admin_upload_redesign.py` memeriksa hash
sumber/kontrak key, aturan ignore dan port tugas sudah tutup sebelum memakai
finalizer fixture. `integrity-after.json` membuktikan digest bi_bmt dan seluruh
hash terlindungi (termasuk Excel raw/dev.cmd) tetap sama. Akun sintetis telah
dinonaktifkan, secret dihapus, dan proses port 8547 milik tugas dihentikan melalui
marker setelah command/PID diverifikasi. Database/riwayat pengujian tidak dihapus.
Ini verifikasi sintetis headless; UAT dengan operator BMT belum dilakukan.

### Langkah operasional

1. Login admin aktif. Isi nama/cakupan laporan, waktu ekspor jika diketahui,
   serta tanggal posisi hanya jika telah dikonfirmasi sumber. Kedua tanggal
   awalnya kosong; tidak memakai tanggal komputer/unggah/publikasi. Unggah
   `.xls`/`.xlsx` dengan sheet `SQLRESULT`, pilih **Baca & Periksa File**.
2. Tinjau jumlah baris/rekening unik, nominal awal, outstanding, tunggakan,
   blocking dan warning beserta dampaknya. Pratinjau lima baris menggunakan
   lineage tanpa rekening. Akui warning lalu **Muat Kandidat** secara eksplisit.
   SQL/Python direkonsiliasi sebelum ready. Ini belum menerbitkan data.
3. **Lanjut ke Konfirmasi** memeriksa preview kandidat/kamus dan publikasi
   sebelumnya. Centang konfirmasi lalu **Terbitkan ke Dashboard**. Bila pointer
   berubah sejak preview, perbarui preview dan konfirmasikan kembali.

Perubahan file (termasuk menghapusnya) atau metadata membatalkan validasi,
load/preview dan persetujuan lama di sesi; versi yang sudah tersimpan tidak
dihapus/ditimpa. Tab, checkbox, expander dan rerun biasa tidak menjalankan ETL
ulang. Logout/pencabutan akses membersihkan konteks sesi.

## Layanan dan keamanan

- `src/auth/admin_actions.py` memakai guard status/role terkini. Executive
  ditolak. Identitas admin berasal dari sesi, bukan field UI. Loader juga
  memeriksa admin aktif dengan row lock di transaksi; publikasi memakai
  pemeriksaan admin, advisory lock dan transaksi existing.
- Validator/parser Decimal, tanggal, identitas teks, kamus many-to-one, loader,
  rekonsiliasi per-record dan publikasi atomik digunakan kembali. Tidak ada
  SQL/rumus KPI dalam UI, DDL atau migrasi produksi.
- Metadata kanonik disimpan pada kolom versi existing dan scope JSON. Metadata
  ikut identitas aktif; kamus tetap reusable. Lookup mendukung ingestion key
  JSON dan identitas CLI lama. Nama sama dengan metadata/file berbeda dapat
  membentuk versi baru. CLI lama tetap posisi unknown secara default.
- Preview membangun kembali metadata dan memvalidasi sumber/fakta. Publikasi
  UI memeriksa pointer preview di bawah lock. Klik ulang idempotent; versi lama
  tidak diaktifkan kembali. Rollback mempertahankan publikasi sebelumnya.
  Putus koneksi di sekitar commit tidak dianggap otomatis gagal/berhasil;
  periksa ulang lewat layanan idempotent.
- Maksimum 50 MiB, basename/ekstensi/karakter/nama perangkat Windows dibatasi.
  Signature, sheet, kolom, duplikasi, nominal dan tanggal diperiksa. XLS memakai
  xlrd; XLSX memakai openpyxl. Formula XLSX, VBA, embedded object, external-link
  package, ZIP terenkripsi/ekspansi berlebihan ditolak. XLS legacy dibaca sebagai
  nilai tersimpan; xlrd tidak menjalankan VBA/formula. Bukan antivirus penuh.
- Salinan immutable/hash di `data/uploads/`, di luar static/assets publik.
  Sumber dan kamus harus dipertahankan untuk validasi ulang publikasi. Berkas
  raw tidak ditulis ulang. Izin direktori privat, retensi dan backup perlu
  dikelola operator; UI tidak menghapus sumber otomatis.
- Kamus default `data/raw/pendukung/SQLRESULT1.XLS`, sheet `SQLRESULT1`.
  Override server eksplisit: `BI_BMT_REFERENCE_FILE`, `BI_BMT_UPLOAD_DIR`.
  Pengujian menunjuk keduanya ke berkas sintetis. Tidak ada input path bebas
  dari UI atau join baris kontrak aktif/referensi.

Historis, transaksi, upload kamus dan pengubahan mapping belum tersedia dalam
UI ini. Dasar CLI historis terpisah tidak dianggap workflow admin siap. Tidak
ada training, skor model, atau asumsi tanggal posisi.

## Verifikasi dan batas visual

- Enam tes integrasi MySQL lulus: file XLSX sintetis nyata → kandidat → preview
  → publish; metadata/confirmed position, warning/blocking, idempotensi,
  executive/revocation, rollback, stale preview dan perubahan sumber. Hasil
  ini dipertahankan pada kelanjutan, tidak diulang tanpa perubahan relevan.
- **48 tes regresi terarah lulus**: parser/ETL lama, rekonsiliasi, immutable
  version, transaksi/idempotensi/concurrency publikasi, auth/direct guard/
  logout, serta AppTest bahwa rerun tidak mengulang ETL dan edit membuang hasil.
- Lima tes CLI lama lulus: default dry-run/preview tidak menulis, publish wajib
  actor eksplisit dan pesan driver sensitif disaring. Satu tes positif BIFF8/OLE
  sintetis lulus dengan xlrd asli. Tidak memakai raw BMT sebagai fixture atau
  memasang library penulis XLS. Batas tahun ekspor MySQL DATE diuji red/green.
- Chrome melalui **app.py asli**, login Argon2id admin/executive sintetis dan
  database `bi_bmt_test_*`: unggah sampai hasil publikasi, pratinjau, edit
  metadata, logout penuh dan Beranda executive. Tidak ada bypass autentikasi.
- Tiga tahap × 1366×768 DPR1, 1440×900 DPR1 dan 982×776 DPR1,25. Inter lokal
  dibuktikan `CSS.getPlatformFontsForNode`, tanpa overflow halaman. Sidebar
  ditutup menghasilkan main x=0 dan pembuka terlihat; setelah dibuka logo/menu
  kembali dalam viewport. File duplikat setelah preview membatalkan hasil dan
  memblokir load. Final styling diuji terpisah setelah perubahan CSS terakhir.
- HTML pembanding dirender pada viewport/DPR sama dengan Tailwind/font lokal,
  tanpa mengedit referensi. Full-page capture memperpanjang tinggi dengan
  lebar/DPR tetap; `*-viewport.png` mempertahankan tinggi asli. Tanpa zoom/scale.

Penyesuaian: Inter bersama menggantikan Plus Jakarta Sans pada sebagian HTML;
uploader/date input tetap native Streamlit. Tanggal kosong dan temuan/jumlah
mengikuti data, bukan contoh. Muat Kandidat dan konfirmasi tambahan menjaga
pemisahan operasi. Tidak menyalin label contoh atau klaim “aman”. Sebagian
ikon HTML pembanding tidak terlukis offline; ikon mengacu screen.png asli.

## Bukti dan perintah

Berkas utama yang berubah/ditambahkan:
`pages/admin/upload.py`, `src/ui/admin/layout.py`, `assets/css/admin.css`, `app.py`,
`src/auth/ui.py`, `src/auth/admin_actions.py`, `src/services/admin_upload.py`,
`src/etl/excel_reader.py`, `src/etl/validate_active.py`,
`src/etl/active_candidate.py`, `src/database/active_candidates.py`,
`src/database/publication_checks.py`, `src/database/publications.py`.
Tes, fixture/browser script dan dokumentasi terkait ikut ditambahkan/diselaraskan;
tidak ada dependensi aplikasi baru.

`docs/screenshots/admin-upload/` diabaikan Git dan hanya memuat fixture sintetis:

- `final/browser.json`: alur lengkap, login/logout dan pengukuran HTML target.
- `visual-final/`: styling terakhir, sembilan geometri dan screenshot tiga tahap.
- `edges/edges.json`, `duplicate-blocked-982.png`: sidebar/penggantian file.
- `targeted-tests.log`, `integrity-before.json`, `integrity-final.json`.

Gunakan peluncur proyek existing. `dev.cmd` tidak diubah. Mode runtime perlu
restart milik operator agar perubahan kode dimuat. Server pengguna tidak
dihentikan dan tidak ada load/publikasi bi_bmt dalam pengujian.

```powershell
.venv\Scripts\python.exe scripts/test_admin_upload.py
$env:PYTHONPATH='tests'
.venv\Scripts\python.exe -m unittest test_load_active_cli test_publish_active_cli -v
```

Script pertama hanya membuat database tes baru, tanpa DROP/DELETE riwayat.
Tes batas XLS yang ditambahkan terpisah sesudah log 48 tes akan ikut dalam
pengulangan script berikutnya. Fixture/browser launcher hanya alat tes,
bukan import/bypass aplikasi. Kredensial sementara dibersihkan seusai verifikasi.

Hasil akhir integritas: digest isi 14 tabel bi_bmt identik, tujuh Excel raw dan
dev.cmd/login CSS/koneksi/motion JS identik. Kredensial sementara tidak tersisa
atau ditemukan di artefak teks; kedua akun fixture dinonaktifkan. Server milik
tes 8531 berhenti melalui marker shutdown sendiri. Pada database browser
sintetis tetap ada satu publikasi, dua versi aktif dan 24 fakta (12 per versi),
sehingga pengulangan alur tidak menggandakan publikasi/fakta.
