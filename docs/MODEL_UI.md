# Integrasi UI LightGBM enam fitur — 8 November 2026

**Keputusan operasional 15 November 2026:** panel skor disembunyikan dari detail
Pemantauan Pembiayaan dan pemanggilan inferensi dikeluarkan dari alur tersebut.
Layanan, artefak dan bukti evaluasi penelitian dipertahankan. Flag privat dan
dependensi tidak diubah. Catatan aktivasi/pengujian di bawah adalah riwayat
implementasi, bukan pernyataan skor masih ditampilkan pada detail operasional.

**Pembaruan aktivasi lokal:** pengguna telah mengizinkan `.venv` utama dan
konfigurasi privat untuk `bi_bmt`; Analisis Model lokal kini aktif melalui `.\dev`.
Lihat [MODEL_LOCAL_ACTIVATION.md](MODEL_LOCAL_ACTIVATION.md) untuk 72 tes,
dua contoh produksi baca-saja, versi paket, integritas dan rollback. Default kode
tanpa flag tetap nonaktif. Bagian pengujian/default di bawah mendokumentasikan
tahap integrasi UI sebelumnya; bukan pembatalan izin aktivasi lokal terbaru.

## Lingkup dan konfigurasi

Analisis Model berada pada dialog Detail Pembiayaan di Pemantauan, bukan daftar,
KPI atau seluruh portofolio. Model & Metodologi menampilkan evaluasi historis
terverifikasi terpisah dari status integrasi operasional. Tidak ada penyimpanan
skor, migrasi, training, perubahan NPF/kolektibilitas atau prioritas pemeriksaan.

Default tetap **nonaktif**. Dua konfigurasi server harus eksplisit dan sesuai:

```text
BI_BMT_MODEL_UI_ENABLED=1
BI_BMT_MODEL_UI_DATABASE=<nama database yang diotorisasi>
```

Jika flag bukan 1, nama target kosong, atau tidak sama dengan DB_NAME, dialog
hanya menjelaskan bahwa fitur nonaktif. Tidak membaca fitur atau memuat model.
Pada tahap integrasi UI awal, `.env` pengguna, `.venv` utama, requirements.txt dan
dev.cmd tidak diubah; flag hanya dipasang fixture `bi_bmt_test_*`. Aktivasi lokal
sesudahnya dicatat terpisah di MODEL_LOCAL_ACTIVATION, tanpa penyimpanan skor.

## Pembacaan, akses dan freshness

- `src/database/model_input.py` membaca satu fakta aktif berdasarkan kode anonim,
  dataset dan publication_id yang diharapkan, dalam transaksi baca-saja.
  Tidak membaca Excel/rekening atau mengambil nilai kontrak dari sumber kamus.
- Pemetaan: recorded_tenor → bi_jangka_waktu; **original_principal**, bukan
  outstanding, → jml_pinjaman; recorded_margin → bi_margin; dimensi realisasi
  dan jatuh tempo analitik → tanggal fitur. Status input ineligible dipertahankan.
- `analyze_monitoring_model` di src/auth/actions.py memeriksa executive sebelum
  data, sebelum inferensi dan setelahnya. Sesudah inferensi pembaca memulai
  transaksi baru untuk memeriksa ulang pointer serta record. Perubahan konteks
  membatalkan hasil dan meminta pengguna memilih ulang detail.
- Hasil membawa record_id/dataset_id, publication_id, kode anonim, versi/hash
  model, preprocessing dan policy. Tidak disimpan dalam session_state/cache.
  Menutup atau mengganti detail membentuk hasil baru sesuai konteks yang sah.
- `src/services/model_ui.py` hanya memakai ulang resource estimator berdasarkan
  SHA model/preprocessing/policy; tidak menyimpan input, skor, identitas atau role.
  Resource gagal tidak dipertahankan dalam cache. Guard tidak di-cache.
- Pointer/role tidak dipoll otomatis saat pengguna diam. Perubahan terdeteksi
  pada interaksi/rerun terlindungi berikutnya, termasuk membuka cakupan analisis.

## Presentasi skor dan keterbatasan

Label detail adalah **Skor model untuk keterlambatan penyelesaian**; nilainya
tetap angka desimal. Penjelasan: “Skor 0–1 menunjukkan kecenderungan model
terhadap penyelesaian setelah jatuh tempo awal. Angka ini bukan label kelas atau
persentase peluang terlambat yang sudah tervalidasi.” Keterangan **skor model
belum dikalibrasi** ditampilkan sekali. Skor tidak menentukan status Lancar/Macet
maupun alasan pembiayaan masuk daftar Perlu Ditinjau. Tidak ada ambang atau
kategori rendah/sedang/tinggi. Status invalid_input, out_of_training_range,
revised_maturity_unverified dan model_unavailable memakai “—” dan penjelasan;
nilai tidak tersedia bukan nol. Kebijakan abstain layanan tidak diubah.

Pada evaluasi dan confusion matrix, kelas 1 = penyelesaian setelah jatuh tempo
awal; kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal. Target ini
bukan kolektibilitas atau keterlambatan angsuran bulanan. Panduan unduhan memakai
istilah yang sama. Pembaruan istilah ini hanya presentasi; model, skor, rumus,
konfigurasi aktivasi, dan aturan Pemantauan tidak diubah.

Skema sekarang tidak menyimpan riwayat revisi jatuh tempo per record. Pembaca
menandainya unknown secara jujur; tidak menciptakan field/not-revised atau tanggal
awal terverifikasi. Penjelasan unknown tetap muncul meski skor tersedia. Status
revised_maturity_unverified didukung renderer dan layanan, tetapi belum ada sumber
status revisi tersimpan untuk memunculkannya secara faktual di browser saat ini.
Kasus penolakannya telah diuji pada layanan dengan input sintetis.

## Verifikasi perjelasan istilah — 8 November 2026

Perubahan terbatas pada teks detail, Dasar daftar, definisi target Metodologi,
dan panduan unduhan. Aturan layanan diperiksa: Perlu Ditinjau memakai
`overdue_principal > 0 OR kolektibilitas KL/D/M`; bukan keluaran estimator.
Label panjang menggunakan metric native yang sama, tanpa CSS atau layout baru.

13 tes terarah lulus secara kumulatif: lima tes presentasi baru, enam kontrak UI
yang relevan dan dua tes presentasi Metodologi. Salah satu tes Metodologi sempat
terhalang izin Temp Windows; hanya tes itu diulang dengan izin dan lulus.
Tidak mengulang audit model, inferensi Colab atau seluruh suite.

`scripts/check_model_wording.py` memakai ulang fixture model yang sudah tersedia,
app.py dan launcher/middleware asli, login form akun sintetis, database baru
`bi_bmt_test_*` dan port 8574. Tidak memakai sesi palsu atau menyentuh konfigurasi
aktivasi pengguna. Browser Chrome headless diperiksa sebelum dan sesudah pada
1366×768, 1440×900 (DPR 1) dan 982×776 (DPR 1,25). Screenshot 982 mempunyai dimensi
piksel 1228×970 karena DPR; ukuran viewport CSS tetap 982×776.

Label lengkap terlihat, tidak ada overflow horizontal dan dialog berada di dalam
viewport pada ketiganya. Skor sintetis tetap sama sebelum/sesudah. Dasar daftar,
ketentuan beririsan, definisi confusion matrix, buka/tutup detail dan logout lulus.
Input invalid, di luar training dan model gagal tetap menampilkan “—” dan alasan;
revisi tanpa tanggal awal terverifikasi juga diperiksa pada tes renderer sintetis.
Screenshot panel/detail discroll di dalam dialog, bukan halaman baru atau mockup.
Bukti privat: `docs/screenshots/model-wording/{before,after}/`, masing-masing
memuat `browser.json`, `detail-{1366,1440,982}.png`, `basis-{1366,1440,982}.png`,
`methodology-evaluation.png` dan status tidak tersedia. Screenshot diperiksa visual;
ini pengujian browser asli, bukan AppTest. Tidak login/menjalankan inferensi produksi
pada tugas istilah ini. Kredensial fixture dibersihkan setelah pemeriksaan.

## Evaluasi historis

Registry src/services/model_evaluation.py membaca metadata tepercaya dengan
SHA metadata dan model dipin dari audit. Tidak memuat estimator untuk merender
metrik. File dengan hash berbeda/tidak tersedia tidak menjadi bukti terverifikasi.
Metrik LightGBM hanya diisi pada mode **Data Uji**; empat algoritma lain dan mode
OOF/Temporal tetap “—”, bukan nol. Confusion matrix berasal dari registry yang sama.

| Ukuran data uji kelas 1 | Nilai terverifikasi |
|---|---:|
| Accuracy | 0,6212938005390836 |
| Precision | 0,5043103448275862 |
| Recall | 0,8210526315789474 |
| F1 | 0,6248331108144193 |
| ROC-AUC | 0,7099044109178855 |

Confusion matrix [0,1] = [[227,230],[51,234]], 742 record uji. Split acak
stratified 80/20 seed 42, training 2.966, total eksperimen 3.708. Label 1 berarti
selesai setelah jatuh tempo awal; label 0 sebelum/tepat waktu. Bukan target
NPF, keterlambatan angsuran bulanan atau prediksi pasti atas kondisi aktif.

Belum ada kalibrasi/validasi temporal; sebagian metrik di bawah 0,70. Eksklusi
tenor 300 hanya pada eksperimen, bukan BI. Tidak mengklaim pemenang lima algoritma
atau data uji tidak pernah dipakai untuk keputusan eksperimen. Raw langsung Colab
tetap delapan sampel; perluasan alignment raw lokal dijelaskan di MODEL_INFERENCE.

## Pengujian dan bukti

Fixture dan browser dipelihara di scripts/model_ui_fixture.py dan
scripts/check_model_ui_browser.py. Launcher fixture menggunakan
scripts/run_dashboard.create_app/launch_options (app.py asli, st.App, route
/bmt/session dan BrowserCookieMiddleware asli). Tidak menanam session login atau
bypass autentikasi pada aplikasi. Browser memasukkan akun sintetis melalui form.
Kegagalan model disuntikkan hanya pada resource fixture server, tanpa mengubah
artefak, loader aplikasi atau guard.

Tes unit/DB/layanan/metodologi: 26 kasus lulus secara kumulatif; 23 lulus pada
putaran awal, tiga tes lama gagal karena izin Temp Windows dan hanya ketiganya
diulang di luar sandbox lalu lulus. Regresi terarah filter/urutan/detail Pemantauan
dan matematika Simulasi: tujuh tes lulus pada database tes terpisah. Ada peringatan
cleanup Temp saat interpreter AppTest selesai di sandbox, bukan kegagalan assertion.

Pemeriksaan browser menggunakan CSS viewport 1366×768, 1440×900, 982×776 DPR 1,25.
PNG pada DPR 1,25 mempunyai dimensi piksel lebih besar daripada CSS viewport.
Bukti privat berada di docs/screenshots/model-ui/; tidak dibagikan sebagai data
produksi. browser.json menyimpan pengukuran dan alur yang lulus; browser-extra.json
menyimpan pemeriksaan BI/Simulasi tambahan setelah tersedia. Screenshot adalah
data sintetis, bukan hasil scoring portofolio BMT.

Hasil browser final: delapan pemeriksaan utama lulus, meliputi daftar tidak
melakukan scoring, pergantian valid/invalid/out-of-range/failure/recovery,
pagination, pembatalan versi lama, dua konteks browser terpisah, pencabutan role,
admin → executive/logout, dan satu record per inferensi. Lima pemeriksaan tambahan
lulus: filter marketing/sektor cocok layanan, Simulasi menghasilkan 12 baris saat
model gagal, Kualitas tetap berfungsi, evaluasi/confusion matrix terlihat, dan logout.
Tidak ada overflow horizontal pada tiga viewport. Dialog menggunakan scroll
internal agar penjelasan dan tombol tetap dapat diakses.

Kendala pemeriksa browser yang diperbaiki: Enter pada username mengirim form
sebelum password; marker DOM/sidebar muncul sebelum konten selesai; metric di
bawah area scroll tidak masuk innerText sampai terlihat; perintah CDP membuat
konteks browser harus dikirim ke browser, bukan sesi page; date input memerlukan
blur/klik native. Tidak melemahkan autentikasi, validasi tanggal atau assertion.
Evaluasi dan nilai final diperiksa setelah konten benar-benar terlihat.
`failure.json`, failure*.png dan score-diagnostic.json adalah bukti debugging
antara yang sengaja dipertahankan, bukan status akhir. Hasil akhir merujuk
browser.json, browser-extra.json, tests-final.json, regression.json dan
integrity-after.json; daftar screenshot final ada pada result-index.json.

Integritas akhir: fingerprint isi dan skema seluruh tabel produksi sama dengan
baseline, raw/model/ZIP/dev.cmd/berkas terlindungi identik, paket .venv utama dan
indeks Git tetap. Semua penulisan hanya database tes. Server fixture pada port
8563 dihentikan melalui sentinel khusus setelah kepemilikan exec session dipastikan;
port terverifikasi tertutup. Tiga akun fixture dinonaktifkan dan password_hash
dikosongkan, diverifikasi lewat query; kredensial privat dihapus. Akun regresi
juga dinonaktifkan. Riwayat/database sintetis dan bukti tidak dihapus.
Tidak ada commit/push, perubahan publikasi produksi, training atau scoring produksi.

## Meninjau dan aktivasi berikutnya

Untuk mengulangi fixture setelah cleanup, pindahkan bukti sebelumnya ke arsip
privat terlebih dahulu: prepare sengaja menolak menimpa fixture/secret yang ada.
Gunakan venv/lightgbm_6fitur_integration yang sudah teruji; semua dependensi dipin
di requirements/model-integration-lock.txt. Jangan memasang lock ini langsung ke
.venv pengguna tanpa pekerjaan perubahan environment yang disetujui.

Setelah hasil UI ditinjau dan **aktivasi produksi diizinkan secara terpisah**,
operator dapat memakai environment integrasi sebagai deployment yang teruji pada
port kosong, tanpa mengubah dev.cmd. Contoh berikut **tidak dijalankan pada tugas ini**:

```powershell
$env:DB_NAME='bi_bmt'
$env:BI_BMT_MODEL_UI_DATABASE='bi_bmt'
$env:BI_BMT_MODEL_UI_ENABLED='1'
.\venv\lightgbm_6fitur_integration\Scripts\python.exe scripts/run_dashboard.py --port 8564
```

Pastikan port kosong dan lingkungan lokal/deployment sesuai kebijakan cookie/TLS
proyek. Jangan menghentikan server lain. Rollback fitur: set flag menjadi 0 dan
restart proses deployment milik operator. Tidak perlu migrasi atau tabel skor.
Untuk menjalankan melalui `.\dev` dengan environment utama, diperlukan langkah
terpisah: backup/freeze environment, terapkan versi kompatibel yang sudah diuji,
lalu verifikasi regresi dan launcher; hal tersebut tidak dikerjakan otomatis.
Saat ini `.\dev` pengguna tetap default tanpa scoring. Bukti screenshot dapat
ditinjau tanpa mengaktifkan inferensi pada data produksi.
