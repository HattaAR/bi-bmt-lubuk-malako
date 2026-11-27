# Kesiapan LightGBM enam fitur — pembaruan 8 November 2026

## Aktivasi lokal yang diotorisasi — status terbaru

Analisis Model kini diaktifkan untuk detail record `bi_bmt` pada `.\dev`, sesuai
izin pengguna. Environment utama menerima sembilan delta paket teruji; 72 tes
terarah lulus dan dua record produksi diperiksa baca-saja (`scored` dan
`invalid_input` dengan skor None). Tidak ada penulisan produksi atau skor tersimpan.
Lihat [MODEL_LOCAL_ACTIVATION.md](MODEL_LOCAL_ACTIVATION.md) untuk bukti, rollback,
integritas dan keterbatasan inspeksi browser produksi. Subbagian berikut merupakan
riwayat tahap sebelumnya; default kode tanpa flag tetap nonaktif.

## Integrasi UI pengujian — 8 November 2026

[MODEL_UI.md](MODEL_UI.md) mencatat Analisis Model pada detail Pemantauan dan
evaluasi LightGBM Data Uji/confusion matrix pada Metodologi. Default scoring
pengguna tetap nonaktif; hanya fixture database sintetis diaktifkan. Guard dan
pointer diperiksa ulang setelah inferensi, tanpa cache hasil antar-sesi atau
scoring seluruh daftar. 33 tes terarah lulus secara kumulatif dan browser asli
melalui launcher/middleware resmi lulus pada tiga viewport. Simulasi dan Kualitas
tetap bekerja ketika resource model gagal. Produksi, raw, model/ZIP, .venv utama
dan dev.cmd tetap; akun/kredensial/proses fixture sudah dibersihkan.

## Layanan inferensi terisolasi — 8 November 2026

[MODEL_INFERENCE.md](MODEL_INFERENCE.md) mencatat layanan terpusat di
`src/services/model_inference.py`, environment gabungan terpisah
`venv/lightgbm_6fitur_integration/` dan dependency lock yang teruji. Tetap tidak
terhubung UI/database dan tidak memberi skor pada portofolio aktif. Validasi
hash/schema/kelas mendahului load; input invalid, luar envelope training dan
revisi jatuh tempo tanpa tanggal awal terverifikasi tidak diberi skor. Riwayat
revisi unknown tetap limitation. Tidak clipping/imputasi atau mengubah KPI.

26 tes environment/layanan/transformasi lulus secara kumulatif, pip check lulus, dan regresi
estimator tetap 742/742 kelas cocok dengan selisih skor maksimum 0. Python
integrasi 3.13.9 masih berbeda patch dari ekspor 3.13.18; .venv utama tidak diubah.

**Perluasan bukti raw lokal:** notebook lampiran kini tersedia dan dibaca;
SQLRESULT.XLS lokal dapat disejajarkan melalui urutan sumber dan membership ZIP,
tanpa split baru atau pencocokan heuristik. Transformasi lokal seluruh 3.708
record eksperimen menghasilkan hash CSV train/test asli yang cocok, selisih
fitur 0 dan label identik. Delapan raw langsung dari ZIP tetap delapan; bukti
raw → fitur tambahan berasal dari sumber lokal yang dibuktikan hash, termasuk
seluruh 742 raw uji yang selaras. Ini bukan jaminan semua format/parser atau
raw aktif; tidak memprediksi raw lokal dan tidak mengecualikan tenor 300 dari BI.
Bagian sebelumnya di bawah menyimpan batas bukti sebelum pemeriksaan lokal ini.

## Penyelesaian hash split — 8 November 2026

Hash CSV asli dihitung ulang secara independen dari ZIP memakai protokol ekspor
yang diberikan pengguna: enam fitur sesuai urutan metadata, target_terlambat,
indeks disertakan, float `%.17g`, pemisah baris LF, UTF-8 dan SHA-256.
Train **2.966 record** dan test **742 record** cocok tepat dengan metadata dan
manifest. Tidak reset/sort indeks atau menyesuaikan angka; dtype dan alignment y
dipertahankan. Penghambat lama tentang ketiadaan fungsi hash telah selesai.
Empat tes hash terarah, verifier ZIP mode hash saja, dan kompilasi lulus.
Hash lengkap, perintah ulang serta bukti integritas dirujuk di
[MODEL_COLAB_VERIFICATION.md](MODEL_COLAB_VERIFICATION.md).

Model dimuat dari artefak tersimpan pada verifikasi sebelumnya; split dipulihkan
mengikuti notebook lalu dibuktikan cocok melalui hash. Proses pemulihan berasal
dari keterangan pengguna, bukan pengamatan sesi asli yang masih hidup.
Inferensi **742/742 kelas cocok, selisih maksimum skor 0** tetap bukti sebelumnya;
preprocessing raw baru dibuktikan pada **delapan sampel**, bukan seluruh 742 raw.
Tidak memuat ulang model, inferensi, training, akses DB atau aktivasi skor pada
penyelesaian hash ini. Environment aplikasi tetap belum diubah; perbedaan patch
Python, probabilitas belum dikalibrasi, kebijakan out-of-range dan riwayat revisi
jatuh tempo tetap menjadi batas integrasi. Bagian bertanggal di bawah menyimpan
riwayat pemeriksaan; status tertunda saat itu tidak menggantikan hasil terbaru.

## Verifikasi bukti Colab — 5 November 2026

[MODEL_COLAB_VERIFICATION.md](MODEL_COLAB_VERIFICATION.md) mencatat hasil terbaru:
742/742 prediksi kelas cocok, selisih maksimum skor 0,0; lima metrik dan confusion
matrix dihitung ulang dan cocok. Delapan contoh preprocessing raw/fitur/prediksi
juga cocok tepat. Seluruh raw 742 record belum diperiksa. ZIP dibaca aman di memori
dan hash anggota/model cocok. Perhitungan independen hash CSV asli yang masih
tertunda pada 5 November telah diselesaikan pada pembaruan 8 November di atas.

Pengguna menjelaskan bukti berasal dari pemulihan: model ekspor asli dimuat tanpa
training, split direkonstruksi sesuai notebook dan hash dilaporkan cocok; raw
evidence dari df_raw setelah eksklusi tenor 300 dan reset indeks. Ini provenance
dari pengguna, belum dijelaskan manifest; **tidak mengklaim sesi Colab asli masih
hidup**. Historis dashboard tetap 3.709 record. Tidak ada scoring dashboard atau
perubahan lingkungan aplikasi. Bagian berikut menyimpan audit 4/3 November;
klaim parity yang dulu tertunda telah dibatasi dan diperbarui sesuai cakupan ini.

## Hasil tahap sebelumnya — 4 November 2026

**Estimator dan transformasi lulus pemeriksaan teknis terisolasi; scoring
dashboard tetap belum diaktifkan.** Belum ada klaim parity Colab atau validasi
probabilitas. Pemeriksaan baru hanya memakai inferensi sintetis di venv audit.

## Konfirmasi pengguna — 4 November 2026

Pengguna mengonfirmasi tenor, nominal awal, margin historis bi_suku_bunga dan
margin aktif bi_margin, serta tanggal jatuh tempo mempunyai definisi dan satuan
yang sama pada kedua sumber. Ini **konfirmasi pengguna**, bukan pembuktian
independen oleh audit. Konfirmasi umum tersebut sudah diterima dan tidak diminta
ulang. Tidak menyimpulkan riwayat perubahan jatuh tempo telah diketahui.
Anomali baris aktif 130 dan dua flag envelope lama tetap dicatat; tidak dikoreksi
atau ditafsirkan otomatis sebagai bantahan konfirmasi tersebut.

## Hasil teknis terbaru

- Venv terpisah: `venv/lightgbm_6fitur_audit/`, diabaikan Git oleh aturan venv/.
  Tujuh paket persis sesuai ekspor berhasil dipasang: LightGBM 4.6.0,
  scikit-learn 1.6.1, NumPy 2.4.6, Pandas 2.2.3, SciPy 1.16.3, joblib 1.6.0,
  xlrd 2.0.2. `pip check` lulus; dependensi transitif tercatat dalam
  `venv/lightgbm_6fitur_audit/installed-lock.txt`.
- Python lokal audit **3.13.9**, ekspor **3.13.18**. Interpreter patch ekspor
  tidak ditemukan di instalasi lokal; versi ini tidak diganti diam-diam.
  Keduanya seri 3.13; pemuatan dan smoke test berhasil pada patch lokal,
  tetapi environment tidak diklaim identik sepenuhnya. `.venv` aplikasi dan
  requirements/dev.cmd tetap dipertahankan.
- SHA model diperiksa ulang sebelum load. Loader memakai bytes yang telah
  di-hash melalui BytesIO, sehingga bytes yang diperiksa adalah yang dimuat.
  SHA tetap `30966c55b2fd13cf5a4022ab8962c7b4d82a2e5624fd85ccb3bbe8cf4a0d9c86`.
- Tipe aktual `lightgbm.sklearn.LGBMClassifier`, fitted state benar, enam nama
  fitur dalam urutan metadata, n_features_in_=6, kelas [0,1], kelas positif 1.
  Seluruh 20 estimator_parameters dan lima best_parameters cocok. Objective
  parameter constructor None cocok metadata; **objective_ setelah fit binary**,
  bukan konflik. n_estimators_=50 dan booster berisi 50 tree. Tidak ada warning
  versi saat deserialisasi. Dua belas pemeriksaan estimator lulus.
- Transformasi terisolasi di `src/services/model_features.py` tidak diimpor oleh
  UI atau jalur scoring. Menggunakan nominal awal dan satuan mentah, urutan dan
  dtype metadata; tanpa scaling, imputasi, clipping atau eksklusi tenor otomatis.
  Tenor/nominal int64 harus integral; margin/rasio float64. Numerik finite dan
  positif sesuai aturan; durasi dihitung dari tanggal yang valid.
- Parser input menerima date, datetime tengah malam tanpa timezone, ISO tanggal,
  dd-Mon-yy/yyyy dengan pivot proyek 68/69, dan format slash day-first yang tidak
  ambigu. Timestamp non-tanggal, serial Excel tanpa datemode, NULL/NaT, tanggal
  ambigu dan durasi nonpositif ditolak. Ini kontrak input konservatif, **belum
  dibuktikan setara dengan seluruh perilaku parser notebook mixed/dayfirst**.
- Inferensi tiga input sintetis lulus: skema/tipe tepat, kelas 0/1, dua kolom
  skor finite dalam [0,1], jumlah baris skor 1, dan hasil berulang identik.
  Angka skor adalah keluaran estimator yang belum dikalibrasi. **Nol record
  produksi diberi skor**, tidak ada training atau fit sintetis.

### Rentang dari estimator, terpisah dari pembanding historis

`booster_.dump_model()['feature_infos']` memuat batas fitur yang tersimpan pada
estimator fitted. Ini bukti langsung dari artefak yang hash-nya cocok, sedangkan
keanggotaan X_train dan hash split pada tahap 4 November masih tertunda; keduanya
kini diperiksa dari bukti ZIP. Preprocessing raw lengkap tetap belum dibuktikan.
Tidak menggantinya dengan seluruh data historis.

| Fitur | Min–max tersimpan pada booster fitted |
|---|---|
| bi_jangka_waktu | 1–96 |
| jml_pinjaman | 500.000–500.000.000 |
| bi_margin | 0–6 |
| durasi_kontrak_hari | 14–2.922 |
| nilai_pinjaman_per_hari_kontrak | 1.639,344262295082–5.617.977,528089887 |
| hari_per_unit_tenor | **7,65–31** |

Pembanding historis sebelumnya memiliki min hari/unit **7,5**, sehingga memang
tidak boleh disebut rentang training yang sama. Cakupan aktif 427/426/1 dan
flag baris 316/356 dari audit baca-saja sebelumnya dipertahankan sebagai bukti
audit awal, bukan hasil scoring baru atau persetujuan otomatis seluruh record.

### Notebook, hash split dan satu sel Colab tambahan

Pencarian ulang pada proyek, models dan direktori lampiran Downloads tidak
menemukan notebook atau kode ekspor asli. Bukti pembacaan notebook lama tetap
dirujuk di HISTORICAL_READINESS; tidak mengaku mengeksekusi/membaca ulang file
yang sekarang tidak ditemukan. Transformasi saat ini mengikuti metadata dan
aturan tanggal proyek, dengan batas parity yang dijelaskan di atas.

Pada 4 November, SHA model terverifikasi; SHA train/test belum dapat diperiksa
karena array dan algoritma hash ekspor belum tersedia. Status tersebut kini
terselesaikan melalui ZIP dan protokol asli; lihat pembaruan 8 November.
Tidak membuat ulang train/test berdasarkan seed. CSV/confusion matrix yang
sudah cocok pada audit awal tidak dihitung ulang dengan record produksi.

**Satu sel siap salin:** `scripts/export_colab_lightgbm_evidence.py`. Salin seluruh
isinya ke satu sel pada sesi Colab ekspor yang sama. Sel meminta nama variabel
model, X_train/X_test/y_train/y_test asli serta folder artefak; tidak menebak
nama variabel atau melakukan split/fit ulang. Pilih juga frame raw historis
berindeks selaras jika tersedia, serta fungsi hash asli ekspor dengan signature
(X,y) bila masih ada. Jangan memasukkan nama variabel hasil split baru.

Sel memverifikasi SHA sebelum load, versi paket, kesamaan booster/parameter/kelas
model sesi dengan artefak, urutan/dtype X, alignment X/y dan eksklusi tenor 300.
Arsip privat `evidence_additional.zip` berisi train/test beserta label dan indeks,
rentang X_train sebenarnya, kelas/skor uji/metrik, serta contoh raw → fitur →
skor untuk parity. Tidak memasukkan rekening/nama; indeks tidak diklaim sebagai
nomor baris Excel tanpa kolom lineage eksplisit. Artefak lama tidak ditimpa.

Setiap file bukti mendapat SHA dengan protokol JSON baru yang eksplisit. Hash
split lama hanya dinyatakan verified jika fungsi hash asli tersedia dan hasilnya
benar-benar cocok; jika tidak, statusnya None/tidak terverifikasi. Kecocokan
metrik dan jumlah terhadap metadata dicatat termasuk bila berbeda. Bukti yang
berbeda tidak diam-diam dinyatakan setara. Arsip memuat data keuangan penelitian:
simpan privat di bawah models/, jangan commit atau bagikan sebagai data publik.

Sel tersebut diuji lokal menggunakan split/raw **sintetis** dan estimator yang
sama: hash berkas arsip cocok, raw/fitur/skor sintetis cocok, ketiadaan fungsi hash
lama ditandai belum terverifikasi, dan jumlah sintetis yang berbeda dari metadata
tidak diberi status cocok. Ini uji sel ekspor, bukan bukti parity Colab nyata.

### Tes, integritas dan langkah berikut

Empat belas tes unit/estimator pada audit venv lulus; satu tes sel Colab juga
lulus. Total **15 tes terarah**. Tes sel sempat berhenti karena izin fixture
TemporaryDirectory Windows dalam sandbox; hanya kasus tersebut diulang di luar
sandbox dan lulus. Tidak melonggarkan assertion. Kompilasi modul dan pip check
dijalankan terpisah. Tidak mengulang suite UI atau seluruh audit database awal.

```powershell
.\venv\lightgbm_6fitur_audit\Scripts\python.exe scripts/inspect_lightgbm_export.py
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -m unittest tests.test_model_features tests.test_model_export_technical -v
.\venv\lightgbm_6fitur_audit\Scripts\python.exe -m tests.test_colab_model_evidence
```

Bukti baru: `docs/screenshots/model-technical-readiness/estimator.json`,
`synthetic-smoke.json` dan baseline/integritas. Bukti audit awal di folder
model-readiness tetap disimpan. Tidak ada server, kredensial atau akun tes baru.
Sebelas pemeriksaan integritas akhir lulus: isi/skema DB, raw, dev.cmd, paket
dan berkas lingkungan aplikasi, empat artefak asli, serta indeks Git tetap sama.
Venv/artefak privat diabaikan dan tidak ter-track; modul/skrip/tes terpelihara
tidak ikut terabaikan. Empat folder sementara kosong milik kegagalan sandbox
dibersihkan; venv audit dipertahankan sesuai kebutuhan tugas.

Penghambat pada akhir tahap 4 November (lihat penyelesaiannya di atas): bukti parity preprocessing dan
skor dari sesi ekspor, verifikasi split/hash/label/skor uji, perbedaan patch
Python, serta kebijakan penggunaan jatuh tempo bila pernah direvisi. Konfirmasi
umum definisi/satuan sudah selesai; hanya kontradiksi konkret yang perlu dibahas.
Pengecualian tenor 300 pada eksperimen tetap tanpa alasan bisnis terkonfirmasi,
seluruh metrik tidak mencapai 0,70 dan probabilitas belum dikalibrasi.

Rencana minimal: audit arsip Colab tersebut, uji parity tanpa training ulang,
tetapkan versi preprocessing/environment yang terverifikasi, lalu minta
otorisasi terpisah sebelum menambahkan jalur inference aplikasi atau penyimpanan
skor. Modul transformasi dan skrip sekarang tidak mengubah KPI, kolektibilitas,
publikasi, atau halaman. Tabel model di arsitektur tetap rancangan.

## Riwayat audit awal — 3 November 2026

Bagian berikut menyimpan temuan sebelum konfirmasi pengguna dan sebelum venv
audit. Status terbaru serta penyelesaian penghambat ada di atas.

Audit awal belum memuat estimator karena library aplikasi belum lengkap;
tidak melakukan prediksi, training atau pemasangan paket pada tahap tersebut.

## Artefak dan kompatibilitas

Keempat berkas di `models/lightgbm_6fitur/` dibaca: model binary untuk fingerprint,
metadata JSON, evaluasi CSV, dan versi library. SHA-256 model:

`30966c55b2fd13cf5a4022ab8962c7b4d82a2e5624fd85ccb3bbe8cf4a0d9c86`

Hash sama dengan `metadata_model.json`, diperiksa sebelum deserialisasi apa pun.
Ini membuktikan kesamaan byte dengan hash deklarasi, bukan bukti model akurat
atau tanda tangan kriptografis penerbit. Sumber artefak dipercaya berdasarkan
pernyataan pengguna bahwa ia mengekspornya sendiri. Versi pada file teks dan
metadata sama. Peluncur dev.cmd menggunakan Python dari `.venv` yang diaudit.

| Komponen | Ekspor | Environment aplikasi |
|---|---|---|
| Python | 3.13.18 | 3.13.9 |
| LightGBM | 4.6.0 | Belum terpasang |
| scikit-learn | 1.6.1 | Belum terpasang |
| NumPy | 2.4.6 | 2.5.4 |
| Pandas | 2.2.3 | 3.0.6 |
| SciPy | 1.16.3 | Belum terpasang |
| joblib | 1.6.0 | 1.6.0 |
| xlrd | 2.0.2 | 2.0.2 |

Ketiadaan tiga library sudah menghalangi pemuatan `LGBMClassifier`. Perbedaan
versi lain tidak otomatis membuktikan kerusakan, tetapi kompatibilitasnya belum
dibuktikan. Dokumentasi resmi [scikit-learn 1.6](https://scikit-learn.org/1.6/model_persistence.html)
tidak mendukung pemuatan model antarversi scikit-learn dan menyarankan environment
beserta dependensi yang sama. Tidak mencoba mengatasi ini dengan upgrade/downgrade.

Solusi terkecil yang disarankan: sediakan **venv audit terpisah** yang mereplikasi
versi ekspor, lalu inspeksi artefak yang hash-nya sudah cocok. Environment aplikasi
yang berjalan tetap utuh. Setelah hasil inspeksi tersedia, tentukan dependency
lock aplikasi yang telah diuji; jangan sekadar memasang versi terbaru. Venv audit
dan pemasangan itu belum dijalankan dalam tugas ini.

Metadata menyatakan estimator saja, bukan pipeline. Karena estimator belum
dimaterialisasi, `feature_name_`, `n_features_in_`, `classes_`, parameter aktual,
objective, jumlah tree dan fitted state **belum diverifikasi terhadap objek**.
Urutan/kelas di bawah adalah spesifikasi metadata, bukan hasil introspeksi model.

## Pemetaan enam fitur

Urutan wajib, dengan pemetaan ke fakta aktif dari `1.XLS`:

| Urutan / fitur | Data aktif atau transformasi | Tipe ekspor | Status makna/satuan |
|---|---|---|---|
| 1. bi_jangka_waktu | recorded_tenor | int64 | Angka tercatat tersedia; satuan tenor harus dikonfirmasi sama dengan historis |
| 2. jml_pinjaman | original_principal | int64 | Nominal awal, bukan outstanding; nilai aktif bulat dan positif, konfirmasi satuan rupiah ekspor tetap diperlukan |
| 3. bi_margin | recorded_margin | float64 | Historis memakai salinan bi_suku_bunga tanpa konversi; kesetaraannya dengan bi_margin aktif belum terbukti |
| 4. durasi_kontrak_hari | maturity_date − realization_date, dalam hari | int64 | Durasi valid tersedia pada 426 record; jatuh tempo aktif tercatat belum terbukti merupakan jadwal awal yang belum direvisi |
| 5. nilai_pinjaman_per_hari_kontrak | original_principal / durasi_kontrak_hari | float64 | Satuan rupiah/hari; mewarisi validitas nominal dan tanggal |
| 6. hari_per_unit_tenor | durasi_kontrak_hari / recorded_tenor | float64 | Hari per unit tenor mentah; jangan menganggap unit selalu bulan |

Audit membaca pointer active **publikasi 1 / dataset 34 / kamus 33** sekali dalam
transaksi READ ONLY / REPEATABLE READ. Lineage metadata membuktikan sumber fakta
utama `1.XLS`, sheet SQLRESULT, hash
`103704a0cd0e6fbd62611f658ea9441010bbd98c260ed1dc0d489125768bbbf7`.
SQLRESULT1 tercatat sebagai reference_dictionary saja; tidak mengambil nominal,
tenor, margin atau tanggal darinya. Tidak mengambil rekening/nama pribadi.

Pertanyaan audit awal dan status setelah konfirmasi pengguna:

- Kesamaan definisi/satuan margin historis dan aktif telah dikonfirmasi pengguna
  4 November; tidak membagi 100 atau memakai sisa_margin sebagai pengganti.
- Kesamaan definisi/satuan tenor dan nominal telah dikonfirmasi pengguna.
  Kode B/M tetap tidak diterjemahkan menjadi satuan baru oleh transformasi.
- Kesamaan definisi/satuan tanggal jatuh tempo telah dikonfirmasi pengguna;
  riwayat revisi tanggal per record tetap tidak tersedia. Tanggal anomali tetap
  ditolak, tanpa penggantian dengan tanggal komputer atau tanggal posisi.

## Cakupan aktif baca-saja

| Pemeriksaan | Jumlah |
|---|---:|
| Seluruh record aktif terpublikasi | 427 |
| Lolos aritmetika, finite, tipe bilangan dan tanggal sesuai metadata | 426 |
| Tidak lolos tanggal/durasi | 1 |
| Tenor / nominal / margin kosong | 0 / 0 / 0 |
| Durasi analitik NULL | 1 |
| Tenor nol / durasi nol | 0 / 0 |
| Negatif, nonfinite, pecahan yang melanggar int64 pada input diperiksa | 0 |
| Di luar salah satu envelope historis pembanding (dari 426 valid) | 2 |
| Di dalam seluruh envelope historis pembanding (dari 426 valid) | 424 |
| Dinyatakan layak scoring end-to-end | Belum ada; kompatibilitas dan semantik belum terkonfirmasi |

Baris Excel asli **130** memiliki finding MATURITY_BEFORE_REALIZATION. Tanggal
jatuh tempo analitik dan durasi tetap NULL; ini bukan dua record gagal yang
berbeda dan bukan bukti tanggal sumber kosong. Raw tenor 720 pada record itu
tidak diperbaiki. Status existing tetap 426 not_checked dan 1 ineligible;
audit tidak mengubah status tersebut. Angka 426 bukan persetujuan scoring.

Metadata tidak menyertakan min/max atau keanggotaan **2.966 record training**.
Hash train/test tersedia tetapi berkas dan cara kanonisasi hash tidak diberikan.
Karena itu jumlah di luar rentang training sebenarnya **tidak dapat ditentukan**
untuk 427 record, bukan nol. Tidak merekonstruksi split dari tebakan seed saja.

Sebagai diagnosis terpisah, audit menggunakan **3.708 record historis terpublikasi**
(dataset 53, publikasi 2), setelah mengecualikan tenor 300 hanya dari pembanding
eksperimen. Ini bukan perubahan data dashboard atau bukti identik dengan train/test
ekspor. Semua nilai identik lainnya tetap dipertahankan.

| Fitur | Aktif numerik valid: min–max | Historis pembanding: min–max |
|---|---|---|
| bi_jangka_waktu | 1–96 | 1–96 |
| jml_pinjaman | Rp1.000.000–Rp500.000.000 | Rp500.000–Rp500.000.000 |
| bi_margin mentah | 0,01–6 | 0–6 |
| durasi_kontrak_hari | 31–2.922 | 14–2.922 |
| nilai_pinjaman_per_hari_kontrak | 1.013,790146–4.065.040,650407 | 1.639,344262–5.617.977,528090 |
| hari_per_unit_tenor | 10,25–46 | 7,5–31 |

Dua record di luar envelope pembanding: baris Excel **316**, nominal per hari
sekitar 1.013,790146 di bawah 1.639,344262; dan **356**, hari per unit tenor 46
di atas 31. Tidak di-clipping, diimputasi atau dikoreksi. Flag ini diagnosis
domain input, bukan prediksi risiko atau kepastian di luar training sebenarnya.

## Preprocessing minimal yang masih harus diimplementasikan dan diuji

1. Gunakan satu snapshot publikasi aktif dan identitas record/versinya. Ambil
   field fakta terverifikasi tanpa join kontrak ke historis/kamus/transaksi.
2. Terapkan parsing tanggal proyek yang eksplisit. Metadata ekspor menyebut
   mixed/dayfirst dan menolak tanggal ambigu; pipeline executable beserta contoh
   parity belum tersedia. Jangan mengganti parser ETL atau tahun dua digit tanpa
   bukti bahwa hasilnya sama dengan training. Tanggal anomali tetap tidak layak.
3. Validasi tenor, nominal dan durasi positif; margin tidak negatif; semua finite.
   Tolak NULL dan nol pembagi. Pastikan field int64 benar-benar integral dan
   dalam rentang; jangan melakukan cast yang memangkas pecahan diam-diam.
4. Hitung tiga fitur turunan dengan rumus tabel, tanpa konversi margin/tenor yang
   belum dikonfirmasi; urutkan tepat enam kolom dan konversi float64 hanya pada
   batas input estimator. Tidak ada scaling atau imputasi menurut metadata.
5. Uji parity dengan contoh input/output preprocessing **dari ekspor yang sama**,
   termasuk tanggal, pecahan, nol, nonfinite dan batas rentang. Simpan versi schema
   fitur dan alasan ketidaklayakan. Helper aritmetika audit ini bukan pipeline
   produksi yang telah disetujui.

## Evaluasi dan keterbatasan bukti

CSV memiliki satu baris LightGBM / 6 fitur dan sama dengan metadata:

| Metrik | Nilai deklarasi |
|---|---:|
| Accuracy | 0,6212938005 |
| Precision kelas 1 | 0,5043103448 |
| Recall kelas 1 | 0,8210526316 |
| F1 kelas 1 | 0,6248331108 |
| ROC-AUC | 0,7099044109 |

Confusion matrix berlabel [0,1] = [[227,230],[51,234]]: TN=227, FP=230, FN=51,
TP=234, total 742. Accuracy/precision/recall/F1 dihitung ulang dan cocok.
ROC-AUC hanya cocok antara CSV/metadata; tidak dapat dihitung ulang tanpa label
serta skor kontinu uji. Kelas metadata [0,1], positive_class=1 sesuai definisi
proyek: selesai setelah jatuh tempo awal. Kelas aktual estimator masih tertunda.

Metadata menyatakan split acak stratified 80/20, seed 42, train 2.966 / test 742,
CV StratifiedKFold 5 shuffle, tuning F1 kelas 1, best CV F1 0,5982947545 ±
0,0144949087. Itu deklarasi ekspor, bukan CV/OOF yang dijalankan ulang. Tidak ada
bukti baru bahwa test tidak pernah dipakai berulang untuk seleksi, tidak ada
uji temporal, prediksi OOF, kalibrasi atau threshold eksplisit dalam artefak.
Notebook lama yang sebelumnya diaudit tidak lagi ditemukan pada dua path lampiran
sebelumnya dalam pemeriksaan ini; riwayat pembacaannya ada di HISTORICAL_READINESS.
Jangan menyamakan notebook lama dengan source code ekspor ini tanpa fingerprint.

Nominal/target bukan metrik lima algoritma; audit tidak memilih model terbaik.
Sebagian metrik di bawah 0,70. class_weight=balanced menurut metadata, dan
[dokumentasi LightGBM 4.6](https://lightgbm.readthedocs.io/en/v4.6.0/pythonapi/lightgbm.LGBMClassifier.html)
memperingatkan pembobotan kelas dapat menghasilkan estimasi probabilitas yang
buruk. Skor tidak boleh disebut probabilitas tervalidasi atau keputusan otomatis.

Eksperimen mengeluarkan tenor 300 tanpa alasan bisnis terkonfirmasi, menjadi
3.708 record. Record baris historis 2880 yang tepat waktu tetap ada di dashboard;
filter model bukan aturan BI. Data tanpa ID kontrak/nasabah juga membatasi
validasi berbasis entitas; split acak dapat menempatkan nilai fitur identik pada
kedua bagian, tetapi overlap split belum dapat diperiksa tanpa membership.

## Rencana integrasi minimum setelah penghambat diselesaikan

1. Inspeksi objek dalam environment cocok: tipe LGBMClassifier, fitted state,
   feature_name_/n_features_in_/classes_, parameter serta identitas model sama
   metadata. Jangan menampilkan metrik kandidat sebagai hasil model aktif.
2. Dapatkan konfirmasi BMT atas satuan/makna serta bukti rentang/membership
   training, source/preprocessing ekspor dan contoh parity. Dokumentasikan
   kebijakan out-of-range dan tenor 300; jangan menghapus record BI.
3. Implementasikan satu layanan model terpusat dan satu transformasi fitur
   teruji di src/services; bukan loader di halaman atau upload pickle bebas.
   Cache artefak berdasarkan hash/versi bila diperlukan; bukan identitas/role.
   Semua hasil harus terikat record, dataset dan versi preprocessing/model.
4. Jika kelak diotorisasi, uji inference pada database sintetis terlebih dahulu.
   Pisahkan skor dari KPI/kolektibilitas dan biarkan kegagalan model tidak
   menghambat BI. Tabel model_versions/model_scores pada DATA_ARCHITECTURE masih
   rancangan, belum ada pada 15 tabel aktual; penyimpanan skor membutuhkan
   rancangan/migrasi dan izin tugas terpisah. Tidak dibuat sekarang.

## Pemeriksaan dan batas tugas

Skrip audit yang dapat diulang, tanpa deserialisasi/prediksi dan hanya membaca DB:

```powershell
.\.venv\Scripts\python.exe -m scripts.audit_lightgbm_readiness
.\.venv\Scripts\python.exe -m tests.test_model_readiness_audit
```

Tes memakai record/file sintetis dan unittest stdlib; pytest belum terpasang
di environment aplikasi dan tidak dipasang otomatis. Tujuh tes terarah mencakup
urutan/satuan rumus, NULL versus pembagi nol, tanggal/int64, nonfinite/negatif,
konsistensi confusion matrix, batas klaim envelope, dan hash salah menolak audit
sebelum akses database. Tidak ada fixture yang menulis ke bi_bmt.
Enam tes lulus pada putaran tujuh tes; satu tes hash berhenti karena izin folder
Temp Windows dalam sandbox. Hanya tes tersebut dijalankan ulang di luar sandbox
dan lulus. Ini kegagalan pembuatan fixture, bukan ketidaksesuaian hash artefak
nyata. Hasil tujuh tes merupakan hasil kumulatif, bukan satu putaran tanpa galat.

Bukti agregat di `docs/screenshots/model-readiness/audit.json`; baseline dan
pembandingan akhir di `integrity-before.json` / `integrity-after.json`, diabaikan
Git. Empat artefak diabaikan aturan models/** atau *.joblib; git ls-files tidak
memuatnya. Indeks Git diperiksa hash tanpa mengubah staging/riwayat. Fingerprint
seluruh tabel/skema/trigger, pointer, akun, raw, dev.cmd, requirements dan artefak
dibandingkan sebelum/sesudah. Tidak ada server, akun atau kredensial tes dibuat.

Tidak dilakukan browser/UI test karena tampilan tidak diubah. Pemuatan estimator,
parity inferensi, validasi rentang training sesungguhnya serta kesetaraan semantik
masih tertunda; selesainya audit tidak berarti persetujuan integrasi.
