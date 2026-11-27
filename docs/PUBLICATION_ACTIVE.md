# Publikasi kandidat aktif

Pembaruan 28 Oktober 2026: publikasi melalui UI admin tersedia dalam
[ADMIN_UPLOAD.md](ADMIN_UPLOAD.md). Preview merekonstruksi metadata laporan
tervalidasi dan memeriksa sumber XLS/XLSX. UI mengirim pointer saat preview
untuk menolak konfirmasi kedaluwarsa di bawah lock. CLI lama tetap default
preview dan tidak memperoleh perilaku publikasi otomatis. Catatan ID/status
22 Oktober di bawah merupakan hasil pemeriksaan historis, bukan keadaan live.

Layanan publikasi menggunakan skema existing MySQL 8.4.3. Tidak ada perubahan
tabel, trigger, atau migrasi pada bi_bmt. Implementasi tidak menjalankan training
atau mengubah Excel. CLI merupakan alat operator lokal dengan akses database,
bukan pengganti autentikasi UI.

## Preview dan publish

Pilih ID kandidat secara eksplisit dari hasil ETL. Contoh untuk kandidat lokal
yang diverifikasi, ID 34 (ID tidak ditanam dalam implementasi):

```powershell
.venv/Scripts/python.exe -m src.etl.publish_active --candidate-id 34 --preview
```

Tanpa `--preview`/`--publish`, mode default tetap preview. Output memuat kandidat,
versi kamus, rekonsiliasi ulang, ringkasan warning, pointer publikasi sebelumnya,
ketersediaan admin, dan kemampuan fitur. Preview tidak menulis data. Preview
yang berhasil dibaca dapat berisi `can_publish=false`; periksa `blockers`.

## Bootstrap admin pertama

Belum ditemukan implementasi login/hashing existing ketika bootstrap dibuat.
Mekanisme password lokal kini menggunakan Argon2id melalui
`argon2-cffi==25.1.0` (dependensi pada requirements.txt, terpasang di .venv).
Implementasi mengikuti [API resmi argon2-cffi](https://argon2-cffi.readthedocs.io/en/stable/api.html):
64 MiB memori, time cost 3, parallelism 4, hash 32 byte, salt acak 16 byte.
Hash tersimpan dalam kolom password_hash existing; tidak ada migrasi skema.

Dari root proyek pada terminal PowerShell interaktif:

```powershell
.venv/Scripts/python.exe -m src.auth.bootstrap_admin
```

CLI meminta username, nama tampilan, password, lalu konfirmasi password.
Password dibaca tersembunyi menggunakan getpass, tidak menerima argumen CLI,
tidak dibaca dari pipe/file, dan tidak dicetak. Jika terminal tidak mendukung
input tersembunyi, CLI membatalkan operasi tanpa fallback input ber-echo.
Argumen tidak dikenal ditolak tanpa mencetak ulang nilainya.

Username: 1–100 karakter ASCII huruf/angka/titik/garis bawah/minus, diawali
huruf/angka. Nama tampilan: 1–150 karakter tanpa karakter kontrol. Keduanya
dipangkas spasi pada ujung. Password minimal 12 karakter, maksimal 1024 byte
UTF-8, tidak seluruhnya spasi; password tidak dipangkas atau dinormalisasi.

Layanan menggunakan transaksi dan advisory lock yang sama dengan layanan
database lainnya. Di bawah lock, admin aktif diperiksa ulang; jika sudah ada,
bootstrap ditolak. Username existing ditolak mengikuti unique constraint dan
collation database, termasuk variasi kapitalisasi. Tidak ada UPDATE, reset
password, aktivasi ulang, atau promosi role akun existing. Admin nonaktif tidak
dianggap admin aktif, tetapi username-nya tetap tidak boleh digunakan ulang.
Akun baru dibuat aktif dengan role **admin saja** dalam satu commit; kegagalan
insert akun/role membatalkan seluruh transaksi. Hasil CLI hanya menyebut user_id
dan status, tanpa password atau hash.

`src.auth.passwords.verify_password(encoded_hash, password)` tersedia untuk
login berikutnya: True bila cocok, False bila salah/hash tidak valid/kosong.
Hash harus diambil dari database tepercaya. Fungsi tersebut tidak mengubah akun
atau password. Integrasi login, sesi, guard role UI, dan CLI akun pimpinan kini
tersedia; lihat [AUTHENTICATION.md](AUTHENTICATION.md). Bootstrap tetap
merupakan alat operator lokal dengan akses database.

Setelah bootstrap berhasil, ambil user_id dari hasilnya. Jalankan preview:

```powershell
$adminId = [int](Read-Host 'user_id dari hasil bootstrap')
.venv/Scripts/python.exe -m src.etl.publish_active --candidate-id 34 --published-by $adminId --preview
```

Hanya setelah meninjau hasil dan mendapatkan `can_publish=true`, jalankan:

```powershell
.venv/Scripts/python.exe -m src.etl.publish_active --candidate-id 34 --published-by $adminId --publish
```

ID kandidat dan published_by wajib bilangan bulat positif. Publish memerlukan
flag eksplisit dan pengguna aktif pada `app_users` dengan role `admin` pada
`app_user_roles`. Role executive, pengguna nonaktif, role kosong, atau ID tidak
tersedia ditolak sebelum penulisan. Tidak ada pembuatan admin/password otomatis.

Belum ada akun aplikasi pada bi_bmt saat pemeriksaan 22 Oktober 2026.
Bootstrap tidak dijalankan pada bi_bmt selama implementasi/pengujian.
Penyiapan identitas nyata tetap dilakukan sendiri oleh operator berwenang.

## Pemeriksaan dan transaksi

- Kandidat aktif harus ready; kamusnya harus ready/published dan konsisten.
- Sumber, sheet, hash, ukuran file, versi aturan, dan identitas kandidat diperiksa
  ulang menggunakan validator ETL existing. Sumber raw harus masih tersedia.
- Rekonsiliasi SQL/Python per record dan agregat harus lulus. Kontrol tersimpan
  `RECONCILIATION_PASSED` harus cocok; warning wajib beserta lineage tetap ada.
  Temuan blocking aktif atau kamus menolak publikasi.
- `GET_LOCK` per database sama dengan ETL, lalu transaksi REPEATABLE READ dan
  row lock pada admin, kandidat/kamus, serta pointer. Publikasi bersamaan
  diserialisasi, termasuk ketika pointer belum tersedia.
- Satu transaksi menambah `dataset_publications`, merekam versi kamus dan
  `previous_publication_id`, mengubah kandidat menjadi published, serta
  memperbarui pointer `current_publications` untuk active. Kegagalan rollback
  seluruh penulisan dan mempertahankan publikasi sebelumnya.
- Pengulangan kandidat terbit mengembalikan riwayat yang sama (`reused=true`).
  Mengulang kandidat lama sesudah ada publikasi lebih baru tidak mengaktifkan
  kembali kandidat lama; periksa `is_current`. Admin tetap diverifikasi.

Kamus yang dirujuk publikasi tetap memiliki statusnya sendiri, tetapi dilindungi
guard berdasarkan hubungan `dataset_publications.reference_dataset_version_id`.
Fakta, kamus, metadata sumber milik versi, dan temuan tidak diedit ulang oleh
layanan ETL; perubahan isi memerlukan versi baru. Guard penulisan
`assert_dataset_mutable()` wajib digunakan oleh layanan editor di masa depan
di dalam transaksi/lock yang sama. Skema existing tidak memiliki trigger yang
melarang UPDATE dari SQL administrator; perlindungan ini berada pada layanan
aplikasi. Pembatasan hak akun database deployment tetap diperlukan untuk akses
langsung. Tidak ada trigger atau perubahan privilege yang dijalankan oleh tugas ini.

## Pembacaan dashboard dan tanggal posisi

`src.database.active_portfolio.read_active_portfolio()` membaca satu pointer
active, metadata publikasinya, dan fakta versi tersebut dalam satu snapshot.
Tidak memakai MAX(id), kandidat ready terbaru, atau gabungan beberapa versi.
Belum ada pointer menghasilkan publikasi None dan daftar kosong. Pointer rusak
atau relasi yang menghasilkan daftar parsial ditolak. Hasil tidak menyertakan
nomor rekening lengkap; memakai account_id/public_code untuk navigasi versi.
Guard role UI tetap diperlukan saat pembaca dipasang ke halaman aplikasi.

Posisi unknown tetap membolehkan BI statis. Publikasi tidak mengisi atau
mengonfirmasi position_date: `position_based_features=false` dan
`position_trends=false`. Pengingat berdasarkan posisi tidak diaktifkan.
Tren tetap memerlukan dua posisi confirmed dengan cakupan/definisi sebanding.
Warning tanggal baris 130, angsuranke, serta tunggakan_basil juga dipertahankan;
publikasi tidak mengubah status model ineligible pada record anomali.

## Pengujian terisolasi

Buat nama database baru yang belum ada. Perintah berikut hanya menyalin skema
14 tabel dan lima lookup kolektibilitas, tanpa data portofolio/akun bi_bmt:

```powershell
$testDb = 'bi_bmt_test_publication_' + [guid]::NewGuid().ToString('N')
.venv/Scripts/python.exe -m tests.mysql_support --create $testDb
$env:BI_BMT_TEST_DB = $testDb
$env:BI_BMT_MYSQL_TESTS = '1'
.venv/Scripts/python.exe -m unittest discover -s tests -v
```

Nama test database divalidasi ketat sebagai `bi_bmt_test_*`; bi_bmt dan nama lain
ditolak. Provisioning memerlukan hak CREATE pada server lokal dan menolak
database yang sudah ada, tanpa DROP/DELETE. Identitas admin sintetis hanya
merupakan fixture pada database tes, tanpa password/login yang dapat digunakan.
Riwayat sintetis dibiarkan di database tes, bukan dihapus untuk cleanup.
Jangan memakai CLI publish produksi untuk pengujian; tes menyuntikkan factory
koneksi database tes secara eksplisit.

Tes memakai data sintetis dan validator transformasi existing. Pembacaan XLS
untuk fixture sintetis diganti pada batas pembaca, sedangkan transaksi, constraint,
lock, rekonsiliasi fakta/dimensi, dan pointer memakai MySQL nyata. Preview lokal
terpisah memvalidasi ulang kedua XLS asli tanpa memublikasikan bi_bmt.

Database pengujian awal: `bi_bmt_test_publication_20261022_a1`.
Verifikasi akhir menggunakan database baru
`bi_bmt_test_publication_20261022_final_b1`: **41 tes lulus**, tanpa skip;
kompilasi modul Python juga lulus. Cakupan mencakup publikasi pertama saat
pointer kosong, otorisasi, rollback sebelum/sesudah perubahan pointer,
idempotensi, concurrency, immutable guard, pembaca pointer, penolakan hasil
parsial bila relasi rusak, serta penyaringan pesan driver CLI.

Preview lokal: kandidat 34 ready, kamus 33, 427 rekening unik; ketiga total
tetap 9654562435.00 / 6497629974.00 / 213735116.00, L/KL/D/M = 400/6/9/12,
empat warning, publikasi sebelumnya None. `data_valid=true`,
`active_admin_count=0`, `can_publish=false` dengan blocker ADMIN_REQUIRED.
Tidak ada publikasi nyata pada bi_bmt. Fingerprint isi seluruh 14 tabel
bi_bmt dan jumlah barisnya identik sebelum/sesudah pengujian dan preview.
Kedua tabel publikasi dan app_users/app_user_roles tetap kosong.

Verifikasi tambahan bootstrap: **56 tes lulus tanpa skip** pada suite database
`bi_bmt_test_bootstrap_suite_20261022_c1`. Tujuh tes bootstrap memakai database
baru `bi_bmt_test_bootstrap_*` masing-masing, agar kondisi awal tanpa admin
diperiksa tanpa menghapus akun/riwayat tes sebelumnya. Password fixture dibuat
acak saat tes dan tidak menjadi kredensial contoh aplikasi. Pengujian mencakup
hash/verifikasi, getpass/konfirmasi, penolakan argumen tanpa echo, duplikasi,
admin aktif/nonaktif, rollback kegagalan role, dan dua bootstrap bersamaan.
Kompilasi Python dan CLI --help lulus; tidak menjalankan pembuatan akun
interaktif atau publikasi nyata.

## Berkas implementasi

- `src/database/connection.py`: override database eksplisit untuk koneksi tes.
- `src/database/active_candidates.py`: transaksi/lock bersama dan immutable guard.
- `src/database/publication_checks.py`: validasi ulang dan pemeriksaan admin.
- `src/database/publications.py`: preview dan publikasi atomik/idempotent.
- `src/database/active_portfolio.py`: pembacaan pointer dashboard.
- `src/etl/publish_active.py`: CLI preview/publish eksplisit.
- `src/auth/__init__.py`, `src/auth/passwords.py`, `src/auth/bootstrap_admin.py`:
  helper Argon2id/verifikasi dan CLI bootstrap interaktif.
- `src/database/bootstrap_admin.py`: transaksi penyiapan admin pertama.
- `requirements.txt`: dependensi argon2-cffi.
- `tests/__init__.py`, `tests/mysql_support.py`: paket dan koneksi/provisioning tes.
- `tests/test_active_candidate_mysql.py`: ETL dialihkan ke database tes.
- `tests/test_active_publications.py`, `tests/test_publish_active_cli.py`:
  pengujian layanan dan CLI publikasi.
- `tests/test_passwords.py`, `tests/test_bootstrap_admin_cli.py`,
  `tests/test_bootstrap_admin_mysql.py`: pengujian bootstrap/hashing.
- `docs/superpowers/plans/2026-10-22-bootstrap-admin.md`: rencana dan hasil
  verifikasi bootstrap.
- `docs/DATA_ARCHITECTURE.md`, `docs/ETL_ACTIVE.md`, dokumen ini, dan
  `docs/superpowers/plans/2026-10-22-active-publication.md`: sinkronisasi panduan
  serta pencatatan hasil verifikasi.
