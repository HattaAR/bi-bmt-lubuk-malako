# Konten cepat dan animasi pimpinan

Implementasi langsung sesuai otorisasi pengguna; gunakan alur executing-plans,
TDD terarah dan verification-before-completion. Tidak mengulang implementasi
sidebar/login; tidak mengubah sumber, rumus, TLS, publikasi atau akun produksi.

- [x] Ukur baseline app.py dengan login nyata/427 kontrak sintetis. Browser
  mencatat KPI/plot/tabel terender serta kesiapan kontrol, terpisah dari animasi.
- [x] Satu koneksi baca per render executive (ContextVar, pemilik thread, lease
  sequential, rollback pada setiap close, physical close akhir render). Seluruh
  query role sebelum/sesudah tetap dilakukan; tidak cache principal/koneksi.
- [x] Render kerangka statis sebelum sidebar dan query halaman; hapus saat
  snapshot siap/error. Tidak menampilkan nilai lama atau nol sebagai placeholder.
- [x] Pengendali JS/CSS bersama: counter persentase 500 ms, bar/reveal/fade,
  fingerprint publikasi/filter/visual, observer viewport, cancel saat ganti
  halaman/data, reduced-motion dan label aksesibel final. Tanpa query per frame.
- [x] Terapkan pada visual yang tersedia di Beranda, Kualitas, Konsentrasi,
  Marketing, Historis dan Simulasi; halaman tanpa data grafik tetap jujur kosong.
- [x] Tes request/lease/revokasi/snapshot dan HTML; browser nyata ketiga viewport,
  filter cepat, native/CCv2 highlights/drilldown, reduced-motion, logout/login.
  Ukur ulang kesiapan konten dan akhir animasi dengan kondisi yang sama.
- [x] Dokumentasi, bukti frame/video, kompilasi, fingerprint produksi/Excel dan
  pembersihan kredensial sintetis serta server pengujian.

Kelanjutan 27 Oktober: race penantian capture diperbaiki, 18 screenshot
raster/DOM pada tiga viewport lulus, logout final bersih, tiga tes verifier
capture lulus. Bukti sah `paint-final-synced`, bukan `paint-final`. Pengukuran
35 sampel dan tes animasi/akses sebelumnya tidak diulang. Reset belum lebih
cepat; jeda komponen async/cold-start tetap batas. Penyebab internal bercak
putih sidebar pada capture lama belum dapat dipastikan karena tidak
terulang konsisten; jangan menandainya sebagai bug Chrome yang terbukti.

Fingerprint akhir 27 Oktober cocok untuk 14 tabel `bi_bmt` dan tujuh Excel
raw. Scan artefak teks tidak menemukan kredensial sintetis; file kredensial
browser sementara dibersihkan dan server pengujian 8522 dihentikan.
Penampil bukti `docs/screenshots/page-motion/review.html` telah dibuat.

- [ ] Diagnosis internal bercak putih capture lama: belum dapat ditutup
  sebagai penyebab pasti; tidak terulang pada 18 capture final. Race
  sinkronisasi harness yang terbukti sudah diperbaiki dan diverifikasi.
