# Ringkasan Portofolio — tahap 1

Pertanyaan: bagaimana kondisi pembiayaan pada tanggal laporan, dan bagian mana
perlu perhatian? Keputusan terbaru menggantikan pemisahan Beranda/Kualitas.

- [x] Periksa KPI, pointer, filter, perubahan lokal dan union OR existing.
- [x] Halaman tunggal: konteks, empat KPI, dua batang horizontal, fokus pemeriksaan.
- [x] Alias URL guarded, menu/tautan, drilldown menjaga filter dan snapshot.
- [x] Tes terarah rumus, cakupan, union, kosong/nol/unknown, akses/navigasi.
- [x] Browser launcher resmi, DB sintetis, screenshot, integritas dan cleanup.
- [x] Dokumentasi keputusan/panduan tinjauan; berhenti tahap 1.

Penutupan 15 November 2026 menggunakan bukti terakhir, bukan pengulangan suite:

- Bug alias membersihkan nilai widget direproduksi lalu diperbaiki dengan
  `persist_state='session'` pada filter Ringkasan saja. `alias-after.json`:
  satu tes lulus; `finish-regression.json`: lima kasus berbeda lulus, nol skip.
- Browser 14 November (`final/finish-browser.json`) sesudah kode terakhir:
  tiga viewport, filter/reset, drilldown, perubahan publikasi, logout lintas
  role, sidebar, keyboard dan reduced-motion lulus. Screenshot dibuka visual.
- Penutup: kompilasi 22 berkas; baseline produksi dan 16 berkas awal cocok;
  tiga akun browser dan akun unit pada lima DB tercatat tidak aktif/tanpa hash,
  file kredensial dihapus. Port tes sudah tidak aktif; tidak menghentikan proses.
- Tidak mengubah staging, commit/push, data produksi atau tahap sidebar lainnya.
- Batas bukti: UI sintetis; UAT browser produksi pengguna belum dilakukan.

Rincian cakupan/perubahan dan tautan bukti: `docs/PORTFOLIO_SUMMARY.md`.
