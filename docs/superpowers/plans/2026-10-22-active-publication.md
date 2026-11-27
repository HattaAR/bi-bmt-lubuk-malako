# Publikasi kandidat aktif

Spesifikasi: instruksi pengguna dan DATA_ARCHITECTURE.md / ETL_ACTIVE.md.
Skema existing digunakan tanpa perubahan pada bi_bmt.

- [x] Pisahkan seluruh tes MySQL ke database baru bi_bmt_test_*; tolak nama lain.
- [x] Tulis dan jalankan tes gagal untuk publikasi, pembaca pointer, otorisasi,
  rollback, idempotensi, publikasi bersamaan, dan perlindungan versi terbit.
- [x] Implementasikan preview dan validasi ulang sumber/hash/fakta/kamus/temuan.
- [x] Gunakan lock ETL yang sama serta row lock pada versi, admin, dan pointer.
  Simpan riwayat, status published, serta pointer dalam satu commit.
- [x] Tambahkan guard versi immutable dan pembaca dashboard berdasarkan pointer.
- [x] Tambahkan CLI preview default; --publish memerlukan ID kandidat dan admin.
- [x] Jalankan tes hanya pada database khusus; jalankan preview lokal tanpa publish.
- [x] Dokumentasikan perintah, penyiapan admin manual, dan batasan tanggal posisi.

Verifikasi akhir 22 Oktober 2026: 41 tes lulus pada database baru
`bi_bmt_test_publication_20261022_final_b1`, kompilasi Python lulus.
Preview bi_bmt berhasil; data_valid=true, can_publish=false karena belum ada
admin. Fingerprint seluruh isi bi_bmt sebelum/sesudah identik, publikasi tetap
kosong, kandidat 34 dan kamus 33 tetap ready. Tidak ada akun produksi dibuat.
