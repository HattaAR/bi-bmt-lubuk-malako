# Verifikasi lokal–Colab LightGBM enam fitur — 5 November 2026

**Hasil: inferensi seluruh 742 record uji dan preprocessing delapan contoh
parity cocok dengan Colab.** Tidak ada perubahan transformasi yang diperlukan.
Hasil ini belum mengaktifkan skor dashboard atau membuktikan seluruh raw data
training/uji sudah melalui preprocessing lokal.

**Penyelesaian 8 November 2026:** hash CSV asli kedua split dihitung ulang
independen dan cocok tepat dengan metadata serta manifest. Penghambat lama
tentang fungsi hash telah selesai; rincian dan batas bukti ada di bawah.

**Kelanjutan layanan 8 November:** lihat [MODEL_INFERENCE.md](MODEL_INFERENCE.md).
Regresi di environment integrasi mempertahankan 742/742 kelas dan maksimum
selisih skor 0. Pemeriksaan baru raw historis lokal membuktikan alignment seluruh
train/test melalui hash asli; cakupan tambahan ini terpisah dari delapan raw
yang disertakan ZIP. Scoring dashboard/produksi tetap tidak aktif.

## Asal bukti dan pemulihan

Arsip privat: `models/lightgbm_6fitur/evidence/evidence_additional.zip`.
SHA-256 arsip:
`b9364ad7451b20ed6fc896f549a626aa89280a73fa5d2616a1aa8cdc87a71ac7`.

Pengguna menjelaskan bahwa model dimuat dari **artefak ekspor asli tanpa training
ulang**; split dipulihkan mengikuti notebook, dan hash train/test cocok dengan
metadata ekspor. raw_evidence berasal dari df_raw, setelah pengecualian tenor 300
dan reset indeks sesuai eksperimen lama. Ini catatan proses pemulihan yang
disampaikan pengguna; manifest belum menjelaskan proses pemulihan itu sendiri.
**Tidak mengklaim sesi Colab asli masih hidup atau bahwa proses pemulihan telah
diamati langsung.** Audit lokal tidak membentuk ulang split berdasarkan seed.

Histori dashboard tetap 3.709 record. Pengecualian satu tenor 300 hanya berlaku
pada eksperimen model (3.708 record), bukan perubahan data/publikasi historis BI.
Indeks setelah reset adalah indeks eksperimen, bukan nomor baris Excel atau ID
kontrak. Arsip tidak menyediakan ID kontrak/nasabah untuk validasi entitas.

## Pembacaan ZIP, hash dan skema

Skrip `scripts/verify_lightgbm_colab.py` membaca ZIP di memori, tanpa extract.
Nama anggota dibatasi tepat empat: manifest.json, train.json, test.json dan
parity_examples.json. Ukuran arsip/anggota/hasil ekspansi serta rasio kompresi
dibatasi; symlink, enkripsi, metode kompresi tak didukung, nama tambahan/path
traversal, duplikasi nama dan duplikasi key JSON ditolak. CRC dan SHA setiap
anggota diperiksa. Model joblib tidak dimuat dari ZIP.

| Berkas | SHA-256 sesuai manifest |
|---|---|
| train.json | ea8f73a0f36ee6b9bb7dd1d0e09606b2d49132bddf465390ba5c323cd886e90a |
| test.json | feca0b9dcb891d5cd857277154ee125c69f5b8580733e17a3d3e8aeb7143d4e7 |
| parity_examples.json | dbf47ed697eeb9200180d4b31ae6f2e9f09e64a10d70c0fc6de6fe5171af93e0 |

Model lokal dimuat dari bytes yang SHA-nya sudah cocok dengan metadata dan
manifest: `30966c55b2fd13cf5a4022ab8962c7b4d82a2e5624fd85ccb3bbe8cf4a0d9c86`.
Fitted estimator, enam nama/urutan fitur, kelas [0,1], objective binary dan 50 tree
tetap cocok. Library audit sesuai ekspor; Python audit 3.13.9 berbeda patch dari
deklarasi Colab 3.13.18, tetapi parity yang diperiksa di bawah berhasil.

Enam kolom, urutan, dtype, finite, domain positif/nonnegatif dan integritas int64
diperiksa sebelum konstruksi frame. Tidak ada pemangkasan pecahan agar cocok
int64. Label harus integer 0/1. Training 2.966 (kelas 0=1.828, kelas 1=1.138),
uji 742 (kelas 0=457, kelas 1=285). Indeks unik, kedua split tidak beririsan dan
gabungannya mencakup tepat 0–3.707. Ini pemisahan indeks record, bukan bukti
tidak ada pola fitur identik atau entitas sama pada kedua split.

Rumus dua fitur rasio di array split juga cocok dengan nominal/durasi/tenor
dalam toleransi float yang disebutkan di bawah. Tidak ada tenor 300 dalam kedua
split. Min/max dari **X_train yang disertakan** cocok dengan manifest dan batas
fitur pada booster; khusus hari_per_unit_tenor minimum 7,65, berbeda dari 7,5
pada pembanding seluruh historis sebelumnya.

### Hash CSV split asli — selesai diverifikasi independen

Pengguna memberikan protokol asli `frame_digest(frame)`, dibungkus sebagai
`original_split_hash(X, y)`: enam fitur dalam urutan metadata, ditambah kolom
`target_terlambat` dari Series y berindeks selaras; CSV memakai `index=True`,
`float_format="%.17g"`, `lineterminator="\n"`, encoding UTF-8, lalu SHA-256.
Ini berbeda dari hash bytes berkas JSON dalam ZIP.

Frame dibentuk dari array ZIP sesuai dtype tiap fitur dan label int64. Indeks,
urutan baris dan urutan fitur dipertahankan; tidak reset/sort indeks, membulatkan,
atau mengubah presisi agar cocok. Verifier menolak label yang tidak selaras dan
dtype yang tidak sesuai. Hash hasil hitung lokal cocok tepat dengan metadata
serta `declared`/`observed` manifest:

| Split | Record | SHA-256 CSV hasil perhitungan independen |
|---|---:|---|
| Train | 2.966 | 1fbc0a49da2e4ee54f7e2e6de06ae39f6d4a9a73bc0f3819f0874d2b30c0a9bf |
| Test | 742 | 54a354704c52b5a47208b6ff511aaa2fb73a693c1d2c2217ade50718358bbf07 |

Riwayat 5 November: pemeriksaan awal tertunda karena protokol CSV asli belum
diberikan. Setelah protokol tersedia, kedua hash berhasil dihitung ulang;
ketidakcocokan percobaan encoding sebelumnya bukan bukti split salah. Pemulihan
split mengikuti notebook dan pemuatan model dari artefak adalah keterangan
proses dari pengguna; kesamaan data split kini dibuktikan melalui hash, bukan
bukti bahwa proses pemulihan diamati langsung atau sesi Colab asli masih hidup.

## Evaluasi dihitung ulang

Metrik dihitung dari y_test, predicted_class dan positive_class_score dalam ZIP;
kemudian dihitung kembali memakai hasil inferensi lokal. Keduanya cocok dengan
metadata dan manifest pada toleransi absolut 1e-12, rtol=0.

| Metrik | Hasil lokal dan bukti Colab |
|---|---:|
| Accuracy | 0,6212938005390836 |
| Precision kelas 1 | 0,5043103448275862 |
| Recall kelas 1 | 0,8210526315789474 |
| F1 kelas 1 | 0,6248331108144193 |
| ROC-AUC | 0,7099044109178855 |

Confusion matrix, urutan label [0,1]:

| Aktual → prediksi | 0 | 1 |
|---|---:|---:|
| 0 | 227 | 230 |
| 1 | 51 | 234 |

ROC-AUC sekarang dihitung dari skor kontinu dan label yang benar-benar
disertakan, bukan hanya mencocokkan dua angka deklarasi. Accuracy/precision/F1
tetap di bawah 0,70; tidak mengklaim seluruh target tercapai. Split acak ini
bukan validasi temporal atau bukti generalisasi ke portofolio aktif.

## Inferensi dan preprocessing: cakupan berbeda

| Pemeriksaan | Cakupan | Hasil |
|---|---:|---|
| Inferensi X_test enam fitur | 742 record | 742 kelas cocok; selisih kelas 0 |
| Skor kelas 1 lokal–Colab | 742 record | Maksimum selisih absolut 0,0 |
| Raw → enam fitur lokal | 8 contoh | Maksimum selisih absolut 0,0 |
| Raw → prediksi/skor lokal | 8 contoh | Semua kelas cocok; maksimum selisih skor 0,0 |

Toleransi skor: atol=1e-12, rtol=0. Integer fitur harus sama tepat; float fitur
atol=1e-12, rtol=1e-12. Toleransi tidak diperbesar untuk meloloskan hasil.
Contoh parity juga dicocokkan ke indeks dan fitur test.json, sehingga tidak
sekadar membandingkan contoh yang tidak terkait split uji.

**Pada pemeriksaan ZIP 5 November, preprocessing seluruh 742 raw uji belum
diperiksa** karena ZIP hanya menyertakan delapan contoh raw. Array enam fitur seluruh split telah diperiksa,
tetapi itu berbeda dari membuktikan ekstraksi tanggal/margin seluruh raw data.
Tidak ada koreksi atau clipping data, tidak ada perubahan parser agar bukti lolos.
Tanggal anomali aktif tetap tidak layak berdasarkan aturan yang sudah diuji.

Skor tetap keluaran estimator yang belum dikalibrasi. class_weight balanced,
tidak ada uji kalibrasi/threshold operasional baru, dan tidak ada klaim prediksi
pasti atau penilaian kesehatan BMT. Pengecualian tenor 300 pada pelatihan tetap
tanpa alasan bisnis terkonfirmasi dan tidak diterapkan ke data BI.

## Pemeriksaan terarah dan integritas

Enam tes baru berbasis ZIP/schema sintetis lulus: membaca hash di memori,
penolakan hash berubah, path/nama tak sah, model binding/key JSON ganda,
pecahan pada int64, serta urutan/NULL/nonfinite/label/indeks yang tidak valid.
Tes ditulis dan gagal sebelum verifier diimplementasikan, kemudian lulus.
Verifikasi artefak nyata di atas juga dijalankan melalui venv audit existing.
Suite model/UI sebelumnya yang tidak berubah tidak diulang.

```powershell
.\venv\lightgbm_6fitur_audit\Scripts\python.exe scripts/verify_lightgbm_colab.py
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -m tests.test_colab_bundle_verification
```

Bukti agregat privat: `docs/screenshots/model-colab-verification/verification.json`.
Baseline dan pembandingan integritas tersimpan terpisah dari bukti Colab asli.
Skrip tidak mempunyai akses database dan tidak melakukan training atau menulis
prediksi; hanya pemeriksaan integritas terpisah yang membaca fingerprint DB.
Model/ZIP berada di models/ yang diabaikan Git; venv audit juga diabaikan.
Tidak membuat akun, kredensial atau proses server baru.
Sebelas pemeriksaan integritas akhir lulus: isi/skema DB, raw, dev.cmd,
dependensi aplikasi dan berkas terlindungi, model/ZIP asli, serta indeks Git
tetap sama. Artefak/venv tidak ter-track; verifier dan tes tidak ikut diabaikan.
Pengecekan ignore awal sempat salah membandingkan path Windows yang di-quote
Git dengan path literal. `git check-ignore -v` membuktikan aturan benar; hanya
pemeriksaannya diulang dengan path POSIX dan keluaran NUL-separated (`--stdin -z`).
Tidak mengubah .gitignore atau staging untuk meloloskan pemeriksaan.

### Pemeriksaan akhir hash — 8 November 2026

Empat tes `OriginalSplitHashTests` lulus dalam satu putaran pada venv audit:
bytes CSV persis dan input tidak berubah; sensitivitas urutan, indeks, label
dan satu bit float; penolakan dtype/alignment keliru; serta penolakan data berubah
meskipun manifest masih menyatakan verified. Kompilasi kedua file juga lulus.
Verifier mode hash saja dijalankan pada ZIP aktual dan lulus. Enam tes ZIP/schema
serta hasil inferensi 742 record dan delapan parity sebelumnya dipertahankan,
tidak dijalankan ulang pada tahap ini.

```powershell
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -m unittest tests.test_colab_bundle_verification.OriginalSplitHashTests -v
.\venv\lightgbm_6fitur_audit\Scripts\python.exe scripts/verify_lightgbm_colab.py --split-hashes-only
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -m py_compile scripts/verify_lightgbm_colab.py tests/test_colab_bundle_verification.py
```

Bukti lanjutan privat di `docs/screenshots/model-split-hash-verification/`:
`split-hashes.json`, `tests.json`, `integrity-before.json` dan `integrity-after.json`.
Mode ini memeriksa SHA model tanpa deserialisasi atau inferensi; tidak mengakses
database. Bukti inferensi lama tidak ditimpa walaupun status hash pada JSON lama
masih mencatat pekerjaan tertunda saat dibuat; laporan hash baru menyelesaikannya.
Pemeriksaan integritas lanjutan membandingkan model, ZIP, raw, dev.cmd, berkas
lingkungan/paket aplikasi, lock audit dan indeks Git terhadap baseline 5 November.
Tidak mengulang fingerprint database: tugas ini tidak membuka koneksi database.
Delapan pemeriksaan integritas lanjutan lulus, mencakup SHA **18 berkas**,
kesamaan daftar raw/artefak, paket aplikasi, indeks Git, bukti inferensi lama,
serta aturan ignore dan status tracking. Model/ZIP/venv tetap privat; verifier
dan tes tidak diabaikan. Tidak ada kredensial atau proses tes baru untuk dibersihkan.

## Status dan rencana integrasi minimal

Kesesuaian estimator lokal–Colab terbukti untuk seluruh data uji yang diberikan,
dan transformasi lokal cocok pada delapan sampel. Inti ini dapat menjadi dasar
tahap integrasi terkontrol. **Aplikasi belum diaktifkan untuk scoring**: environment
utama masih tidak memiliki library model dan tidak diubah dalam tugas ini.

1. Pertahankan identitas model/split yang sudah diverifikasi independen serta
   dokumentasi pemulihan; tidak perlu meminta ulang fungsi hash atau split.
2. Gunakan bukti raw lokal tambahan di MODEL_INFERENCE: alignment seluruh
   train/test kini dibuktikan hash tanpa meminta ekspor Colab baru. Tetap bedakan
   delapan raw langsung dalam ZIP dari preprocessing raw sumber lokal yang selaras.
3. Environment integrasi terpisah dan dependency lock kini diuji tanpa mengubah
   environment aplikasi utama. Perbedaan patch Python sudah dicatat;
   jangan memperluas klaim di luar hasil parity yang benar-benar diuji.
4. Setelah diotorisasi, gunakan satu layanan loader/model dan transformasi yang
   sudah ada, satu snapshot publikasi aktif, identitas record/dataset/model,
   status ketidaklayakan dan kebijakan out-of-range yang eksplisit. Jangan
   memasukkan model ke KPI/kolektibilitas atau memakai tanggal revisi seolah
   riwayat jadwal awal sudah diketahui.
5. Mulai dengan pengujian integrasi sintetis; aktivasi dashboard dan penyimpanan
   skor tetap tindakan terpisah. Tidak ada migrasi atau tabel scoring dibuat kini.
