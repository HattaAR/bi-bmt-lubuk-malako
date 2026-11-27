# Aktivasi lokal Analisis Model — 8 November 2026

## Status aktual

Pengguna mengizinkan aktivasi pada aplikasi lokal `bi_bmt` melalui `.\dev`,
termasuk inferensi baca-saja satu record ketika detail dibuka. Konfigurasi privat
`.env` sekarang berisi `BI_BMT_MODEL_UI_ENABLED=1` dan
`BI_BMT_MODEL_UI_DATABASE=bi_bmt`, dengan `DB_NAME=bi_bmt`.
Default dalam kode tetap nonaktif bila konfigurasi eksplisit tidak tersedia.
Tidak ada perubahan layanan, guard, UI, rumus, TLS, skema atau publikasi.

Konfigurasi diverifikasi lewat `scripts/run_dashboard.create_app` dalam mode
pengembangan yang dipakai `dev.cmd`, kemudian pembaca koneksi asli memuat `.env`.
Port tetap 8501 dan middleware sesi asli dipertahankan. Pemeriksaan tersebut tidak
menyalakan server atau membuat sesi login produksi. Saat pemeriksaan akhir port
8501 tidak sedang mendengarkan; tidak ada server pengguna yang dihentikan.

## Environment yang berhasil

Python utama/integrasi **3.13.9**, sedangkan ekspor **3.13.18**. Perbedaan patch
tetap dicatat sebagai keterbatasan; tidak mengganti interpreter.

| Paket | Sebelum | Sesudah |
|---|---|---|
| NumPy | 2.5.4 | 2.4.6 |
| Pandas | 3.0.6 | 2.2.3 |
| python-dateutil | 3.0.0 | 4.0.0 |
| tzdata | 2026.5 | 2026.6 |
| LightGBM | belum terpasang | 4.6.0 |
| scikit-learn | belum terpasang | 1.6.1 |
| SciPy | belum terpasang | 1.16.3 |
| pytz | belum terpasang | 2026.6 |
| threadpoolctl | belum terpasang | 3.7.0 |

Streamlit 1.66.1, joblib 1.6.0, xlrd 2.0.2, driver DB dan autentikasi tetap.
Seluruh daftar versi terpasang cocok dengan environment integrasi yang sudah
diuji. Dry-run resolver menyetujui tepat sembilan perubahan, bukan pemasangan
seluruh lock tanpa pemeriksaan. `pip check` lulus.

`requirements.txt` kini menyertakan `requirements/model-local-delta.txt`:
sembilan versi delta dan pin joblib/xlrd yang sebelumnya sudah cocok. Untuk
mereproduksi pemasangan yang telah dilakukan, bukan untuk dijalankan ulang saat ini:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -c requirements/model-integration-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

Constraint lengkap mempertahankan versi paket aplikasi lain; file delta hanya
menambahkan kebutuhan model yang diperlukan. `.venv` utama dan requirements
berubah dengan izin pengguna. `dev.cmd` dan launcher tidak diubah tahap ini,
meskipun keduanya sudah memiliki perubahan lokal dari pekerjaan sebelumnya.

## Bukti verifikasi

- Hasil sebelumnya dipertahankan: **72 tes**, kegagalan/galat/skipped **0** pada
  `.venv` utama. Cakupan: fitur/inferensi, kontrak UI, launcher, sesi browser,
  relogin, role/revocation, filter/urutan/detail Pemantauan, Metodologi, Simulasi.
  Penulisan fixture hanya pada database sintetis baru yang divalidasi namanya.
- Pemeriksaan dua contoh produksi telah selesai, tanpa mengulang inferensi saat
  finalisasi: publikasi aktif **1**, dataset **34**. Satu record menghasilkan
  `scored`; satu record berstatus sumber `ineligible` menghasilkan `invalid_input`,
  alasan `model_input_status:ineligible`, dan skor **None**, bukan nol.
- Fitur dibaca melalui `read_model_record` dari satu publikasi yang diharapkan.
  `jml_pinjaman` dipetakan dari **original_principal**, bukan outstanding.
  Pembaca memeriksa pointer/dataset dan membaca satu fact ID. Layanan mengikat
  hasil ke record/dataset serta versi model, preprocessing dan policy.
  Record/pointer dibaca ulang setelah inferensi; hasil usang tidak diterima.
- Pemeriksaan produksi adalah operasi operator melalui pembaca/layanan yang
  diizinkan pengguna, **bukan inspeksi login browser produksi** dan bukan bukti
  guard melalui identitas operator yang dibuat-buat. Tidak membuat sesi palsu,
  menambal guard, atau melakukan scoring portofolio. Guard executive aplikasi
  tetap diuji lewat akun sintetis dan middleware resmi pada tahap UI sebelumnya.
- Riwayat revisi jatuh tempo tetap unknown; keluaran belum dikalibrasi. Tidak ada
  kategori risiko/ambang baru. Input tidak layak tidak diperbaiki agar berskor.
- Fingerprint seluruh tabel/schema produksi sama dengan baseline sebelum aktivasi.
  Seluruh hash berkas raw/model/ZIP, `dev.cmd`, launcher, `.gitignore`, dan indeks
  Git tetap. Requirements dan hanya dua flag privat merupakan perubahan disengaja.
- Akun sintetis tugas ini telah nonaktif dan hash password NULL; tidak ada proses
  server sementara yang dibuat tahap aktivasi. Model, bukti, `.env` dan backup
  diabaikan Git dan tidak tercatat dalam index; skrip verifikasi dan requirements
  tidak diabaikan.

Bukti privat: `docs/screenshots/model-local-activation/` berisi `tests.log`,
`tests.json`, `production-read-only.json`, dan `integrity-after.json`.
Laporan dua record sempat menyertakan nilai skor; nilai tersebut sudah dihapus.
Laporan akhir dan skrip kini menyimpan status/boolean pemeriksaan saja, bukan skor
atau fitur produksi. Tidak ada prediksi yang disimpan ke database.

Pemeriksaan final dapat dijalankan tanpa mengulang inferensi maupun 72 tes:

```powershell
.\.venv\Scripts\python.exe scripts/check_model_activation.py finalize
```

## Melihat hasil

Dari root proyek:

```powershell
.\dev
```

Buka `http://127.0.0.1:8501`, login akun ber-role executive, lalu
**Pemantauan & Prioritas → Detail Pembiayaan → Analisis Model**.
Record valid menampilkan skor kelas 1 dengan label **skor model belum dikalibrasi**;
record tidak layak menampilkan **—** dan alasan. Metodologi menampilkan evaluasi
historis terverifikasi, terpisah dari skor record aktif.
Jika terminal aplikasi sendiri masih berjalan dengan proses lama, tekan **Ctrl+C**
di terminal tersebut lalu `.\dev` lagi. Dependensi/konfigurasi perlu proses baru;
agent tidak menghentikannya. Tidak perlu terminal/server permanen tambahan.

## Pemulihan fitur dan environment

Snapshot privat sebelum perubahan:
`backups/model-activation-20261108T163849/` (ignored Git). Berisi `.env.before`,
requirements lama, pip freeze/list, versi Python, baseline fingerprint/hash,
empat wheel versi lama beserta hash, dan `ROLLBACK.ps1`.

Untuk mematikan fitur saja tanpa mengganti paket:

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import set_key; set_key('.env','BI_BMT_MODEL_UI_ENABLED','0',quote_mode='never')"
```

Kemudian restart aplikasi sendiri dengan Ctrl+C dan `.\dev`.

Untuk memulihkan seluruh delta environment, tutup aplikasi sendiri terlebih dahulu:

```powershell
& ".\backups\model-activation-20261108T163849\ROLLBACK.ps1"
```

Skrip menolak saat port 8501 masih aktif. Skrip memulihkan **seluruh `.env` dan
requirements dari snapshot** (tinjau bila ada perubahan konfigurasi setelah
aktivasi), melepas lima paket tambahan, memasang empat versi lama secara offline
dengan `--no-index --no-deps`, lalu menjalankan `pip check`. Tidak menyentuh
database, model atau raw. Wheel dapat dibaca dan hash-nya cocok; sintaks PowerShell
skrip tervalidasi. Rollback penuh **belum dieksekusi**, karena aktivasi dipertahankan
untuk tinjauan pengguna. Setelah rollback jalankan `.\dev`.

## Keterbatasan

Inspeksi browser produksi dengan login pengguna belum dilakukan. Bukti browser
UI terdahulu memakai aplikasi/launcher asli, akun sintetis, dan kombinasi versi
integrasi yang kini cocok dengan environment utama. Hasil dua record tidak
menjamin kelayakan seluruh portofolio dan bukan validasi model di lapangan.
Bukti kesesuaian Colab, batas preprocessing, eksklusi tenor 300 hanya pada
eksperimen, dan keterbatasan kalibrasi/temporal tetap mengikuti MODEL_INFERENCE
serta MODEL_COLAB_VERIFICATION; audit/training tidak diulang.
