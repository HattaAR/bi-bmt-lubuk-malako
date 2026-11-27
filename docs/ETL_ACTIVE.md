# ETL kandidat pembiayaan aktif

Pembaruan 28 Oktober 2026: [ADMIN_UPLOAD.md](ADMIN_UPLOAD.md) menjelaskan
integrasi UI tiga tahap. Reader kini menerima XLS/XLSX dengan aturan tipe dan
validasi yang sama. Loader UI menyimpan metadata eksplisit pada kolom existing
dan scope JSON; metadata ikut identitas kandidat. Pernyataan posisi unknown
di bawah tetap berlaku untuk default CLI/sumber awal, bukan pembatasan bahwa
semua unggahan baru harus unknown. Tidak ada perubahan skema atau raw.

Implementasi dan pemeriksaan: 22 Oktober 2026. Engine yang diuji:
MySQL 8.4.3, 14 tabel InnoDB pada `bi_bmt`. Tidak ada DDL/migrasi.
Dokumen ini melengkapi [DATA_ARCHITECTURE.md](DATA_ARCHITECTURE.md).

## Menjalankan

Dari root proyek pada PowerShell, gunakan Python lingkungan proyek yang sudah
memiliki xlrd, PyMySQL, dan python-dotenv. Kredensial dibaca layanan koneksi
existing dari `.env`; jangan menyalinnya ke perintah atau log.

```powershell
.venv/Scripts/python.exe -m src.etl.load_active --dry-run
.venv/Scripts/python.exe -m src.etl.load_active --load
```

Tanpa flag, perilakunya sama dengan `--dry-run`: membaca dan memvalidasi
Excel tanpa membuka koneksi MySQL. `--load` berarti menyimpan kandidat;
tidak mengisi `dataset_publications` maupun `current_publications`.
CLI ini merupakan alat operator lokal, bukan endpoint unggah atau publikasi UI.

Sumber default eksplisit:

- `data/raw/aktif/1.XLS`, sheet `SQLRESULT`.
- `data/raw/pendukung/SQLRESULT1.XLS`, sheet `SQLRESULT1`.

Opsi: `--active-file`, `--reference-file`, `--active-sheet`,
`--reference-sheet`, `--mapping-version`. Mengubah sheet, isi sumber, atau
versi aturan membentuk identitas kandidat baru. `--mapping-version` adalah
label versi pemetaan yang diterapkan kode, bukan pemilihan algoritma lain.
Jika implementasi pemetaan/validasi berubah, pengembang harus menaikkan konstanta
versi terkait pada `active_candidate.py` sebelum pemuatan berikutnya.

## Komponen dan aturan transformasi

- `src/etl/active_candidate.py`: membaca snapshot byte sumber, SHA-256, parsing,
  kamus, validasi, transformasi, dan ringkasan Python. Parser inti memakai
  `src/etl/validate_active.py`; CLI validator lama tetap tersedia.
- `src/database/active_candidates.py`: metadata sumber dan versi, hubungan sumber,
  dimensi, fakta, temuan, transaksi, penguncian loader, dan rekonsiliasi SQL.
- `src/etl/load_active.py`: CLI dengan output agregat; pesan driver MySQL
  disaring agar nomor rekening/password tidak ikut tercetak.

Nomor rekening serta `kode_group1/2` hanya diterima dari sel bertipe teks.
Normalisasi hanya memangkas spasi di kedua ujung. Nol awal dipertahankan,
bukan ditambahkan. Rekening kosong/numerik, duplikat, serta benturan hasil
normalisasi memblokir pemuatan. Nomor rekening tidak menjadi ID nasabah.

Nominal inti diparse menjadi `Decimal`, harus nonnegatif, tepat sampai dua
desimal, dan muat dalam `DECIMAL(20,2)`. Kosong/ambigu tidak menjadi nol.
`sisa_margin`, `bi_margin`, dan tenor tersimpan terpisah, tanpa pengubahan
satuan atau penambahan margin ke pokok. Atribut opsional tidak valid menjadi
NULL disertai warning. Kode `akad` numerik integral pada ekspor disimpan sebagai
representasi bilangan bulat tanpa penambahan nol; aturan ini tidak diterapkan
pada rekening atau kode kelompok.

Kamus dibentuk hanya dari pasangan kode/deskripsi SQLRESULT1. Pasangan identik
dideduplikasi; satu kode dengan beberapa label memblokir kandidat. Tidak ada
join kontrak SQLRESULT1 dengan kontrak aktif. Kode belum terpetakan tetap
tersimpan dalam `recorded_marketing_code`/`recorded_sector_code` dan menunjuk
anggota dimensi unmapped. Setiap versi kamus memiliki satu anggota unmapped
dengan kode internal kosong dan label `Belum terpetakan`; itu bukan kategori
bisnis baru. Kode kelompok numerik tidak diterka menjadi kode teks.

Tanggal memakai parser validator existing: tahun dua digit 00–68 berarti
2000–2068, 69–99 berarti 1969–1999. Aturan ini eksplisit, tidak mengoreksi
tahun berdasarkan konteks kontrak. Tanggal invalid atau jatuh tempo mendahului
realisasi tidak menghapus kontrak maupun nominalnya. Jatuh tempo analitik dan
durasi yang tidak valid menjadi NULL; model input menjadi `ineligible`.
Record lain berstatus `not_checked`, bukan klaim fitur model sudah layak.
Hari pada dimensi tanggal menggunakan ISO weekday 1=Senin sampai 7=Minggu.

`position_date` tetap NULL dengan status `unknown`. Tanggal unggah, waktu
komputer, dan tanggal maksimum sumber tidak digunakan sebagai tanggal posisi.
Metadata periode permintaan/ekspor tidak diisi otomatis oleh loader ini.

## Transaksi, lineage, dan idempotensi

Satu transaksi mencakup `source_files`, `dataset_versions`, `dataset_sources`,
`dim_marketing`, `dim_sektor`, `dim_rekening`, `dim_tanggal`,
`fact_pembiayaan_aktif`, dan `validation_findings`. Kolektibilitas memakai
dimensi existing. Kegagalan validasi, SQL, perubahan file setelah persiapan,
atau rekonsiliasi menyebabkan rollback. MySQL strict mode dan InnoDB diwajibkan.
File Excel asli tidak ditulis ulang atau disalin ke lokasi publik.

Identitas deterministik mencakup hash sumber aktif/referensi, sheet,
schema version, mapping version, validation version, dan sistem sumber.
Identitas disimpan dalam `report_name` dan `scope_description`. Versi kamus
memiliki identitas tersendiri dari hash/sheet referensi dan versi aturan.
Metadata sumber dengan hash sama digunakan kembali; path/nama yang tersimpan
adalah path/nama pada pencatatan pertama, tidak ditimpa saat sumber yang sama
dijalankan dari lokasi lain. Nomor rekening pada dimensi menggunakan sistem
sumber `BMT`; public code dibuat acak dan tidak mengandung rekening.

Karena skema existing belum mempunyai unique ingestion key, seluruh pemuatan
melalui `load_candidate()` diserialisasi dengan `GET_LOCK` per database,
sebelum transaksi dimulai. Lock dilepas saat operasi selesai. Identitas yang
berulang ditemukan kembali, direkonsiliasi, dan dikembalikan tanpa menambah
metadata, fakta, atau temuan. Status existing `published` tetap dipertahankan.
Versi existing selain ready/published atau isi yang berbeda ditolak,
bukan diperbaiki/ditimpa otomatis. Penulisan SQL dari alat lain yang melewati
layanan ini tidak dilindungi advisory lock; calon layanan publikasi harus
mengikuti koordinasi transaksi sendiri. Tidak ada retry otomatis atas commit
yang hasilnya tidak diketahui: jalankan ulang sumber yang sama untuk memeriksa
identitas existing, bukan memaksakan versi baru.

Fakta memiliki lineage source file, sheet, baris Excel, serta versi dataset.
Nilai mentah tanggal anomali, tipe sel, dan datemode disimpan sebagai JSON teks
dalam `validation_findings.message`; tidak membutuhkan kolom baru. Sumber raw
berhash tetap menjadi acuan nilai asli lainnya. Pesan/log CLI hanya mencetak
rule, sumber, baris, dan nama field, tanpa nomor rekening lengkap.

Sebelum kandidat menjadi ready dan commit, SQL diperiksa terhadap hasil Python:
jumlah baris, rekening unik, total ketiga nominal, kategori kolektibilitas,
pemetaan kelompok, versi kamus, seluruh nilai fakta per record, serta
hash/sheet/peran sumber. Hasil disimpan sebagai temuan information
`RECONCILIATION_PASSED`. Warning tetap disimpan; ready bukan publikasi atau
pernyataan semua fungsi/model sudah valid.

## Hasil pada sumber awal

SHA-256 sumber aktif:
`103704a0cd0e6fbd62611f658ea9441010bbd98c260ed1dc0d489125768bbbf7`.
SHA-256 sumber kamus:
`4c7467d42f38855177a976c99b848ec3182858cba2e0dc6c16b7001b8eddcf72`.

Kandidat aktif ID **34**, status **ready**; kamus ID **33**, status **ready**.
ID dapat berbeda pada database lain; rollback pengujian dapat meninggalkan
celah auto-increment dan tidak dianggap kegagalan integritas.

| Kontrol SQL/Python | Hasil |
|---|---:|
| Baris / rekening unik | 427 / 427 |
| jml_pinjaman | 9654562435.00 |
| saldo_nominatif | 6497629974.00 |
| tunggakan_pokok | 213735116.00 |
| L / KL / D / M | 400 / 6 / 9 / 12 |
| Marketing / sektor belum terpetakan | 0 / 0 |

Empat warning tersimpan:

1. `MATURITY_BEFORE_REALIZATION`: Excel baris 130, raw jatuh tempo
   `25-Jun-85`, raw realisasi `25-Jun-25`; maturity date key dan durasi NULL,
   model input ineligible. Nominal tetap masuk kontrol 427 kontrak.
2. `POSITION_DATE_UNKNOWN`: posisi belum dikonfirmasi.
3. `INSTALLMENT_SEQUENCE_UNVERIFIED`: angsuranke tidak digunakan untuk
   urutan angsuran atau fitur model; sumber memuat anomali.
4. `MARGIN_ARREARS_ALL_ZERO`: tunggakan_basil tidak dipakai sebagai bukti
   tidak adanya tunggakan margin.

Pemuatan ulang menghasilkan ID 34 yang sama, `reused=true`. Pemeriksaan
dari koneksi baru menemukan 2 metadata sumber, 2 versi, 3 hubungan sumber,
427 fakta, 4 warning, dan 1 information. Kedua tabel publikasi tetap kosong.

## Pengujian dan batasan

Layanan publikasi terpisah didokumentasikan di
[PUBLICATION_ACTIVE.md](PUBLICATION_ACTIVE.md). Kandidat tetap tidak diterbitkan
oleh CLI ETL. Guard layanan juga melindungi kamus ready yang sudah dirujuk
publikasi, walaupun status kamus itu sendiri bukan published.

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -v
$env:BI_BMT_TEST_DB='bi_bmt_test_nama_database_khusus'
$env:BI_BMT_MYSQL_TESTS='1'
.venv/Scripts/python.exe -m unittest discover -s tests -v
```

Pengujian menggunakan `unittest` bawaan Python karena pytest belum tersedia
di lingkungan proyek; tidak ada dependensi baru yang dipasang. Tanpa variabel
opt-in, tes MySQL dilewati. Seluruh tes MySQL kini wajib memilih database
khusus `bi_bmt_test_*`; koneksi tes ke bi_bmt ditolak. Lihat petunjuk pembuatan
database tes pada dokumen publikasi. Tes ETL memakai skema existing yang disalin
dan data sintetis, selalu rollback. Tes publikasi menyimpan riwayat sintetis
hanya di database khusus; tidak membersihkannya dengan DELETE/DROP.
Cakupan ETL meliputi parsing,
kamus, unknown, tanggal, presisi nominal, pemisahan versi pemetaan,
idempotensi, published immutable, salah dimensi dengan total nominal tetap,
rollback kegagalan rekonsiliasi/perubahan sumber/kendala SQL, advisory lock,
serta dry-run dan penyaringan pesan error CLI.

Hasil verifikasi akhir: **23 tes lulus** (12 transformasi, 9 integrasi MySQL,
2 CLI); kompilasi modul Python lulus. Pemeriksaan ulang dari koneksi baru
setelah tes tetap menemukan kandidat 34 ready, 427 fakta dengan ketiga total
kontrol yang sama, dua versi, empat warning, satu information, 14 tabel
InnoDB, serta kedua tabel publikasi kosong. Hash kedua berkas sumber tetap sama.

Uji ini bukan UAT atau pemeriksaan visual. Penjadwalan ETL,
historis/transaksi, dan training/scoring model berada di luar cakupan.
Belum diuji pada MariaDB atau versi MySQL lain. Loader tidak membuat dump
database; kebijakan backup terkontrol pada arsitektur tetap diperlukan sebelum
operasi publikasi dan deployment berikutnya.
