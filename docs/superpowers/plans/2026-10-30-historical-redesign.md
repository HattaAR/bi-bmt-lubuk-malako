# Redesign Analisis Historis

Lingkup: visual Historis saja; klasifikasi, batas kelompok, layanan dan sumber tetap.
Marketing sudah selesai, port tesnya ditutup. Produksi diperiksa baca-saja:
belum ada publikasi/tabel historis. Tidak menjalankan migrasi/ETL/publikasi produksi.

- [x] Baca implementasi, aturan, referensi gambar/HTML, KPI dan pemetaan keputusan.
- [x] Baseline integritas; fixture SQL sintetis terpisah, app.py asli/port sendiri.
- [x] Tes terlebih dahulu: proporsi/penyebut, kosong/nol, batas/pengecualian/snapshot.
- [x] Shell modern opt-in, ringkasan ringkas, stacked 100%, tabel/laporan kualitas.
- [x] Controller tunggal: count/reveal, filter/reset, ordinary rerun, cancellation/reduced-motion.
- [x] Tiga viewport, fungsi/aksesibilitas/guard, regresi terdampak, screenshot/GIF.
- [x] Dokumentasi, integritas akhir dan cleanup fixture/proses milik tugas.

Kasus reset sudah direproduksi dan diperbaiki: 3 kelompok kembali dari nol
beranimasi; kelompok yang tetap tidak replay. Hasil: `reset-motion.json`.
Rincian dan batas bukti: `docs/HISTORICAL_REDESIGN.md`.
