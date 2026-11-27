# Publikasi historis produksi — 3 November 2026

**Status aktual: dataset 53 published, publikasi 2 menjadi pointer historical.**
Publikasi dijalankan melalui layanan resmi setelah izin eksplisit pengguna,
preview yang sama dengan laporan kandidat, dan pemeriksaan admin ID 1 aktif.
Preview sebelum penulisan: ready, can_publish=true, blocking=0 dan rekonsiliasi
lulus. CLI resmi `src.etl.load_historical --publish 53 --admin-id 1`
menghasilkan publication_id=2, reused=false, status=published.

Saat melanjutkan pekerjaan yang terputus, database diperiksa ulang secara
baca-saja: hanya ada satu publikasi untuk dataset 53, dengan published_by=1.
**Tidak ada publikasi ulang, migrasi atau load tambahan.**

## Hasil verifikasi aktual

| Pemeriksaan | Hasil |
|---|---:|
| Pointer historical | Publikasi 2 / dataset 53 |
| Record sumber / lineage berbeda | 3.709 / 3.709 |
| Layak dianalisis | 3.709 |
| Tepat waktu | 2.286 |
| Terlambat | 1.423 |
| Total nominal awal | Rp27.154.601.218,00 |
| Blocking | 0 |
| Kelompok bernilai identik tetap tersimpan | 44 kelompok / 89 record |
| Catatan audit warning | 89 |
| Record tenor 300, baris Excel 2880 | Dipertahankan; layak, tepat waktu; Rp250.000.000,00 |
| Pointer active | Tetap publikasi 1 / dataset 34 / kamus 33 |

Kesamaan nilai mentah seluruh anggota masing-masing kelompok diperiksa dari
database; setiap anggota memiliki ID fakta dan lineage baris tersendiri.
Sesuai konfirmasi BMT, ini pembiayaan berbeda yang nilainya sama, bukan alasan
deduplikasi. Sumber tetap tidak menyediakan ID kontrak: jumlah di atas adalah
record, bukan klaim jumlah kontrak unik. Filter tenor eksperimen tidak diterapkan.

Pembaca dashboard `src.database.historical_analysis.get_historical_summary`
menghasilkan status available dan publikasi 2 / dataset 53. Jumlah rincian durasi
cocok dengan ringkasan 3.709 / 1.423 terlambat. Total nominal diperiksa dengan
Decimal dari fakta versi yang sama. Selama pemanggilan pembaca, audit hook Python
menolak pembukaan XLS/XLSX/XLSM/XLSB; hasil berhasil dengan **0 upaya membuka
spreadsheet**. Tidak ada fallback ke file Excel atau kandidat ready.

## Integritas dan batas penulisan

Fingerprint dibandingkan dengan baseline tepat sebelum publikasi. Perubahan
database hanya status dataset 53 dari ready ke published, satu baris publikasi
historis, dan satu pointer historical. Baris publikasi/pointer lama tetap sama.
Fakta aktif maupun historis, dimensi, sumber, temuan validasi, akun/role,
struktur seluruh 15 tabel dan trigger tetap sama. Hash Excel raw dan dev.cmd
juga sama. Tidak ada perubahan akun, training, server pengguna, commit atau push.

Backup privat sebelum skema/load dan bukti restore tetap dirujuk pada
[laporan tahap kandidat](HISTORICAL_PRODUCTION_CANDIDATE.md); tidak dibuat klaim
backup baru pada tahap publikasi ini.

Bukti lokal, diabaikan Git: `docs/screenshots/historical-production-publication/`
berisi `protected-before.json`, `preview.json`, `preflight.json`, `publish.json`,
`integrity-after.json`, `dashboard-read.json`, dan `resume-verification.json`.
Verifikasi kelanjutan pada 3 November 2026 pukul 20.55 WIB mengonfirmasi hasil
database, lineage, tenor, pembaca tanpa Excel dan fingerprint tersebut kembali.
Tidak ada kredensial atau proses pengujian baru yang dibuat pada kelanjutan ini.

## Cara memeriksa

Dari root proyek:

```powershell
.\.venv\Scripts\python.exe -m src.etl.load_historical --status
.\dev
```

Jika server sudah berjalan, gunakan server tersebut tanpa menjalankan peluncur
kedua. Login sebagai executive dan buka **Analisis Historis**
(`/analisis-historis`), lalu reset filter untuk memeriksa angka tanpa filter.
Tidak perlu mengulang apply-schema, load atau publish.

Verifikasi pada tahap ini mencakup database dan pembaca dashboard aktual;
tidak dilakukan inspeksi visual browser baru atau pengulangan seluruh suite.
Aturan indikator, desain UI, model dan tren antarposisi tidak berubah.
