# Konsentrasi Portofolio — tahap keempat

Keputusan pengguna 16 November 2026 menggantikan desain treemap/tabel sebelumnya.
Pertanyaan: **“Pada kelompok mana dana BMT terkonsentrasi, dan di mana tunggakan terkumpul?”**
Halaman `/konsentrasi` membantu memilih kelompok untuk pemeriksaan dan pembahasan,
bukan menyimpulkan sektor buruk, penyebab tunggakan, atau batas penyaluran otomatis.
Catatan implementasi 30 Oktober di CONCENTRATION_REDESIGN.md disimpan sebagai riwayat.

## Snapshot dan sumber

`src/database/concentration_analysis.py` mengambil pointer aktif sekali dalam
transaksi READ ONLY / REPEATABLE READ, memeriksa versi kamus setiap fakta dan
menerapkan marketing AND sektor. Ketiga dimensi dihitung dari baris fakta yang
sama; tidak membaca Excel. `read_concentration_analysis` memeriksa executive
sebelum/sesudah layanan. Semua nominal memakai Decimal, tidak ada cache global
identitas/hasil. Layanan Konsentrasi sektor/marketing lama tetap dipertahankan
untuk Portofolio Marketing; rumusnya tidak diubah.

Nama laporan dibaca dari metadata dengan fallback ramah pengguna; kode/hash
tidak menjadi judul. Posisi unknown tetap “Tanggal posisi belum dikonfirmasi”.
Analisis ini komposisi snapshot, bukan analisis waktu atau kondisi hari ini.

## Kelompok dan satuan

- **Sektor ekonomi:** ID dimensi pada kamus publikasi. Nama kosong menjadi
  Tidak diketahui; ID berbeda dengan label sama tidak digabungkan. Kode sumber
  tidak dikenal tetap dipertahankan lewat mekanisme dimensi unknown yang ada.
- **Nominal awal (`original_principal` / `jml_pinjaman`):**
  Rp0 ≤ x < Rp10.000.000; Rp10.000.000 ≤ x ≤ Rp50.000.000;
  x > Rp50.000.000. Batas memakai kelompok numerik existing Analisis Historis,
  tanpa menyalin label evaluatif mikro/menengah/tinggi. Nol sah. NULL/negatif/
  tidak numerik/nonfinite masuk kelompok tidak diketahui, tanpa membuang saldo
  valid record tersebut. Fakta terpublikasi saat ini melarang nominal NULL;
  kondisi defensif itu diuji pada fungsi murni, bukan dengan melonggarkan skema.
- **Tenor tercatat:** nilai positif tepat (termasuk pecahan) per kode
  `satuan_waktu_angsuran` / `installment_unit_code`. Nilai nol/negatif/kosong/
  tidak valid masuk tenor tidak diketahui. Kode kosong disajikan terpisah;
  kode tidak terpetakan tidak dikonversi. **Kode periode angsuran belum terbukti
  sebagai satuan tenor**, dan B/M belum dipetakan resmi. Tidak ada rentang
  bulan/minggu atau konversi asumtif. Kelompok adalah kombinasi deskriptif nilai
  dan kode sumber, bukan perbandingan durasi yang telah dinormalisasi.

Setiap record masuk tepat satu kelompok pada masing-masing dimensi. Tanggal/
tenor anomali tidak otomatis menghilangkan outstanding valid. Nilai nominal
saldo yang tidak tersedia/tidak valid tidak diisi nol: total terkait menjadi
“—”, jumlah record bermasalah dijelaskan. Tidak ada eksklusi tersembunyi.

## Indikator dan visual

| Ukuran | Pembilang | Penyebut |
|---|---|---|
| Kontribusi outstanding | Outstanding kelompok | Total outstanding cakupan |
| Kontribusi tunggakan | Tunggakan pokok kelompok | Total tunggakan cakupan |
| Rasio tunggakan kelompok | Tunggakan pokok kelompok | Outstanding kelompok |

Persentase dikali 100. Dua ukuran tunggakan **bukan NPF**. Tunggakan bagian dari
outstanding, tidak ditambahkan kembali. Penyebut nol/tidak tersedia menghasilkan
“—” beserta alasan. Seluruh tunggakan nol diberi keterangan tidak ada tunggakan
tercatat; kontribusinya tidak dibuat 0%. Tidak ada threshold, skor atau tren.

Setiap tab membandingkan porsi sisa pokok dan porsi tunggakan dengan dua titik
per kelompok pada satu sumbu persentase mulai 0%. Batas atas mencakup titik
terbesar pada tab aktif. Titik terisi menunjukkan porsi sisa pokok dan titik
cincin menunjukkan porsi tunggakan. Keduanya tetap terlihat saat nilainya sama.
Nominal rupiah dan rasio tunggakan terhadap sisa pokok kelompok ditampilkan
di luar skala grafik. Tooltip dan label aksesibilitas menyebut penyebut
masing-masing porsi.

## Pemantauan

Pilihan kelompok + **Lihat pembiayaan** membaca state widget terbaru pada callback.
Semua Pembiayaan dibuka dengan kelompok, marketing, sektor, dan ID publikasi asal.
Predicate SQL berparameter memakai aturan `concentration_groups.sql_group_scope`;
diterapkan sebelum ringkasan seluruh cakupan, pengurutan dan pagination. Label
filter aktif ditampilkan; Reset menghapus kelompok dan publikasi terkait.
Publikasi berubah ditolak sebagai stale_scope, bukan mengambil kelompok dari
versi baru diam-diam. Aturan Perlu Ditinjau dan tautan Ringkasan/Jatuh Tempo
tetap dipertahankan. Tidak ada pemanggilan model atau penulisan data.

### Perbaikan pemilih kelompok pada browser

Saat filter menghilangkan kelompok yang sedang dipilih, penghapusan key dengan
`pop` saja tidak selalu mengganti nilai widget native yang masih hidup di browser.
Bukti sebelum perbaikan (`failure-state.json`): grafik dan ringkasan sudah berubah
ke sektor tanpa nama (2 kontrak), tetapi pilihan masih “Usaha Fiktif A”. Callback
menolak key yang tidak terdapat pada hasil terbaru sehingga tombol tidak berpindah.
Tidak ada query atau guard yang dilonggarkan untuk mengatasi masalah ini.

Perbaikan: opsi terbaru divalidasi sebelum `selectbox`; key tidak valid diisi
eksplisit dengan kelompok pertama yang tersedia, sedangkan key valid dipertahankan.
Tombol tetap membaca nilai widget terbaru dan memeriksa keanggotaannya dalam hasil
snapshot. Hasil kosong tidak merender grafik atau tombol kelompok lama. Sektor
tanpa nama diberi label “Tidak diketahui”, tetapi predicate tetap memakai ID
dimensi asal. Tidak ada penggabungan berdasarkan tebakan nama.

AppTest picker lulus sebelum maupun sesudah perbaikan; **AppTest tidak mereproduksi
bug frontend ini**. Penutup bug memakai browser asli dengan launcher/middleware.
Browser sesudah perbaikan menunjukkan pilihan “Tidak diketahui” dan drilldown
2 kontrak, outstanding Rp1.700,00, tunggakan Rp170,00. Kasus pilihan valid yang
masih tersedia setelah filter juga lulus (1 kontrak / Rp800,00 / Rp80,00).

## Verifikasi dan bukti

Hasil aktual tahap keempat dicatat pada
`docs/screenshots/portfolio-summary/concentration-stage4-*.json` (tes) serta
`docs/screenshots/concentration-stage4/browser/final/` (browser/screenshot).
Fixture sepenuhnya sintetis: 15 kontrak, outstanding Rp5.000,00, tunggakan
Rp450,00; sektor pertama 13 kontrak/Rp3.300,00/Rp280,00 dan sektor kedua
2 kontrak/Rp1.700,00/Rp170,00. Marketing pertama + sektor pertama: 9 kontrak.
Data tersebut sengaja kecil untuk rekonsiliasi, bukan angka produksi.

Runner dan fixture yang dipelihara:
`scripts/concentration_stage4_fixture.py`, `scripts/check_concentration_stage4.py`,
`tests/concentration_stage4_support.py`, `tests/test_concentration_stage4.py`.
Semua penulisan fixture hanya menerima database `bi_bmt_test_*`; browser memakai
app.py dan launcher/middleware resmi, tanpa bypass login. Bukti integritas
memakai `docs/screenshots/concentration-stage4/integrity-before.json` yang dibuat
sebelum implementasi; bukan baseline yang dibuat ulang setelah perubahan.

### Hasil aktual dan cakupan pengulangan

- 21 kasus tes unik akhirnya lulus: enam aturan murni, enam integrasi tahap empat,
  delapan regresi terkait, dan satu tes UI lama yang diperbarui mengikuti tab/
  grafik tahap empat. Pengulangan tidak dihitung sebagai kasus unik tambahan.
- Laporan awal tidak dihapus: `initial` memuat kesalahan fixture yang mencoba
  memasukkan NULL ke kolom nominal NOT NULL; `db` memuat satu masalah serialisasi
  widget AppTest setelah skrip tes mengganti pilihan sektor menjadi key nominal.
  Fixture disesuaikan dengan skema nyata (tanpa melonggarkan skema) dan tes callback
  memakai state valid. Empat kasus database di `db` tetap berlaku; kasus UI yang
  semula error lulus di `ui`, lalu dua kasus terdampak fallback label di `unknown`.
- `picker-before` dan `picker-after` adalah satu kasus yang sama, bukan bukti
  bahwa AppTest menangkap bug browser. `regression` berisi delapan kasus berbeda;
  `guard-final` memeriksa ulang kasus guard yang sama dengan pembaca baru.
  `existing-ui` adalah satu tes filter/reset/guard/galat koneksi yang sebelumnya
  masih mengharapkan kontrol treemap yang sudah diganti.
- Pada sesi penutup, browser menjalankan kasus sektor tanpa nama, retensi pilihan
  valid, penggantian dimensi, hasil kosong, reset, pilihan terbaru lalu aksi,
  kombinasi filter, pagination, penolakan publikasi lama, tautan Ringkasan,
  keyboard/sidebar serta logout executive → admin → executive. Kandidat grup
  kosong dibuat hanya dalam database sintetis; tidak ada perubahan sumber.
- Screenshot final: sembilan kombinasi tab/viewport pada 1366×768, 1440×900 dan
  982×776 DPR 1,25. Font Inter lokal, proporsi grafik dan total cocok; tanpa
  overflow horizontal halaman. Fokus teal 2 px dan minimum kontras sampel teks
  grafik/tab 5,33:1. Indikator tab menggunakan selector native versi terpasang,
  bukan class CSS ber-hash. Hash berkas implementasi tersimpan di `browser.json`.
- `failure-state.json` dan `failure.png` disimpan sebagai bukti **sebelum**
  perbaikan; hasil penutup adalah `browser.json`, bukan berkas kegagalan lama.
  Animasi tahap ini tetap ditunda; reduced-motion tidak menghalangi kontrol.

Kompilasi berkas Python terkait dicatat di `compile.json`. Bukti integritas dan
cleanup akhir dicatat di `integrity-after.json`; hasil tersebut dibandingkan
dengan baseline awal yang sudah ada. Database/bukti tes dipertahankan.

Hasil penutup 16 November 2026: fingerprint bi_bmt dan 22 berkas terlindungi
cocok baseline awal, termasuk raw/model/ZIP, konfigurasi pengguna, dependensi,
dev.cmd, launcher, layanan agregasi lama dan kode Marketing yang dilindungi.
Staging Git tidak berubah. Tiga akun browser sintetis dinonaktifkan, hash
password dibersihkan, file kredensial sementara dihapus. Akun unit pada
sembilan database pengujian nonaktif; database dan bukti tetap disimpan.
Server tugas port 37079 ditutup setelah pemeriksaan kepemilikan PID/command,
dan port sudah dipastikan tertutup. Tidak menghentikan server pengguna atau
mengubah akun demo. Kompilasi akhir mencakup 14 berkas Python terkait.

## Meninjau

Dari root proyek:

```powershell
.\dev
```

Masuk sebagai pimpinan, pilih Konsentrasi Portofolio. Periksa setiap tab,
filter, tooltip, pilihan kelompok dan Lihat pembiayaan. Runtime yang sudah
berjalan tanpa source watcher perlu dimuat ulang oleh pengguna sendiri jika
belum memuat kode terbaru; proses pengguna tidak dihentikan tugas ini.

Keterbatasan: pemetaan satuan tenor tetap belum tersedia; tidak ada klaim UAT
BMT atau rekomendasi sebab-akibat. Browser sintetis bukan bukti performa sesi
produksi pengguna. Tidak ada migrasi/backfill angsuran atau perubahan publikasi.
