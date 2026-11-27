# Pemuatan kandidat aktif

Spesifikasi: instruksi pengguna 22 Oktober 2026 dan docs/DATA_ARCHITECTURE.md.
Implementasi langsung pada workspace yang sudah ada; folder ini bukan checkout Git.

- [x] Uji transformasi dengan data sintetis: teks bernol awal, konflik kamus,
  rekening duplikat, nominal Decimal, unknown, tanggal terbalik, dan perubahan sumber.
- [x] Implementasikan persiapan kandidat tanpa koneksi database. Gunakan parser
  validator existing; simpan hash atas byte yang benar-benar dibaca.
- [x] Uji penyimpanan di MySQL existing dalam transaksi yang selalu dibatalkan:
  rollback kegagalan, rekonsiliasi, pengulangan, dan versi published immutable.
- [x] Implementasikan repository terparameterisasi, advisory lock per database,
  identitas deterministik per sumber/sheet/versi aturan, serta commit setelah
  rekonsiliasi SQL dengan Python. Jangan menulis tabel publikasi.
- [x] Tambahkan CLI dry-run/default tanpa database dan --load untuk kandidat.
- [x] Jalankan seluruh tes, dry-run berkas asli, muat kandidat, ulangi untuk
  membuktikan idempotensi, lalu verifikasi dari koneksi baru.
- [x] Dokumentasikan perintah, status kandidat, lineage, warning, dan batasan.

Pembagian kode: src/etl/active_candidate.py untuk transformasi;
src/database/active_candidates.py untuk penyimpanan dan rekonsiliasi;
src/etl/load_active.py untuk CLI; tests/test_active_candidate.py dan
tests/test_active_candidate_mysql.py untuk pemeriksaan.
