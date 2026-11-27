# Analisis Historis — hasil pelaksanaan

Acuan: permintaan pengguna, AGENTS.md, PRD.md, DESIGN.md dan pasangan referensi
desain UI `references/pimpinan/analisis_historis_bi_bmt_lubuk_malako/`.

- [x] Periksa SQLRESULT/skema/pointer/ETL: historis belum tersedia pada produksi.
- [x] Buka gambar dan baca HTML referensi; pertahankan Inter/sidebar bersama.
- [x] Ekstraksi tanggal/nominal, lineage, hash, warning dan klasifikasi tervalidasi.
- [x] Migrasi minimal eksplisit satu fakta; load/publikasi atomik, idempotent.
- [x] Satu snapshot historical, agregasi/pengecualian/filter di layanan baca-saja.
- [x] Halaman/navigasi executive, grafik/tabel, definisi/kualitas dan kosong.
- [x] Tes terarah memakai database baru bi_bmt_test_*; rollback/immutability.
- [x] Browser app.py asli + Argon2id sintetis, tiga viewport PC, perbandingan HTML.
- [x] Regresi terdampak, kompilasi, fingerprint produksi dan dokumentasi.

Penerapan skema, load dan publikasi pada bi_bmt sengaja belum dilakukan sesuai
batasan pengguna. Perintah operator, hasil tes, screenshot dan batas fungsi
tercatat di `docs/HISTORICAL_ANALYSIS.md`. UAT bukan bagian yang sudah diklaim.
