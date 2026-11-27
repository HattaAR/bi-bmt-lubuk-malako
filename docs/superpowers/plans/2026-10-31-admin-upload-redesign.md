# Admin Unggah & Validasi — redesign putih–teal

Lingkup: presentasi tiga tahap pada app.py asli. Referensi desain UI admin
menetapkan isi/alur; gaya mengikuti workspace pimpinan terbaru. History tidak
dimigrasikan. Semua key, guard, layanan, URL, idempotensi dan transaksi tetap.

- [x] Periksa UI, referensi gambar/HTML, metadata dan layanan existing.
- [x] Catat baseline integritas dan siapkan fixture terisolasi.
- [x] Terapkan CSS opt-in, tahap ringkas, hasil pemeriksaan dan konfirmasi jelas.
- [x] Tes terarah batas unggah, integrasi, CLI/regresi yang terdampak.
- [x] Browser asli: tiga tahap, warning/blocking, input berubah, publikasi sintetis.
- [x] Tiga viewport, fokus/kontras/sidebar/overflow, logout dan isolasi role/CSS.
- [x] Bukti visual/rekaman, integritas, cleanup dan dokumentasi final.

Tidak mengubah parser, rumus, schema, ETL/publikasi, login atau dev.cmd.
Seluruh penulisan hanya database sintetis; publikasi produksi di luar tugas.

## Hasil akhir

- 18 tes terarah, nol gagal/error/skipped; tidak diulang karena perubahan terakhir
  hanya CSS metadata. Kompilasi UI dan seluruh utilitas tugas lulus.
- `final/browser.json`: sepuluh pemeriksaan alur/isolasi, sembilan kombinasi
  tahap/viewport, Inter lokal aktual, fokus teal 2 px. Kontras 546 sampel teks
  aktif: minimum 4,7588:1; kontrol disabled dikecualikan.
- CSS terakhir 17:34:42; screenshot sembilan kombinasi 17:34:59–17:35:09,
  browser.json 17:35:27 (waktu host yang tercatat pada file; bukan tanggal data).
  Bukti tersebut sesudah perubahan empat kolom. Pemeriksaan tambahan
  `final/finish.json` mengukur 4/4/2 kolom, tanpa overflow, dan memastikan
  expander lazy, isolasi Riwayat serta logout. Hash sumber dicatat untuk
  mengikat pemeriksaan ini ke kode final.
- GIF 19 frame/~3,92 detik tersampel, mengikuti waktu capture. File final dibuka
  dan perubahan frame diperiksa di Chrome: `final/gif-check/gif-browser.json`.
- Sinkronisasi skrip diperbaiki untuk DOM native yang belum selesai dirender,
  input checkbox tersembunyi dan tombol collapse yang muncul saat pointer hover.
  Tidak mengubah aplikasi untuk menyamarkan kegagalan harness tersebut.
- `integrity-after.json` dan `final-contracts.json`: digest produksi/protected
  identik; seluruh sumber aplikasi lain dan key lama tetap. Kode utilitas tidak
  diabaikan Git, secret/config bukti diabaikan. Tidak ada commit/push.
- Server tugas port 8547 diverifikasi command/PID terlebih dahulu dan berhenti
  melalui marker miliknya. Akun fixture nonaktif, secret sementara dihapus;
  database/riwayat sintetis dipertahankan. Tidak menghentikan server pengguna.

Keterbatasan: pengujian Chrome headless sintetis, bukan UAT BMT; rekaman bukan
video 60 fps. Unggah historis/transaksi/kamus tidak diaktifkan. Riwayat Unggahan
tidak didesain ulang. Berhenti pada Unggah & Validasi untuk tinjauan pengguna.
