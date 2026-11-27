# Bootstrap admin pertama

Spesifikasi: instruksi pengguna dan docs/PUBLICATION_ACTIVE.md.
Autentikasi belum tersedia. Gunakan Argon2id bersama untuk bootstrap dan
verifikasi password login berikutnya; tidak membuat UI atau mengubah skema.

- [x] Uji hashing/verifikasi, salt acak, input Unicode, dan password invalid.
- [x] Uji CLI interaktif/getpass/konfirmasi tanpa mencetak password.
- [x] Implementasikan layanan atomik insert akun aktif dan role admin saja.
  Periksa admin aktif dan duplikasi username di bawah lock; tanpa UPDATE/UPSERT.
- [x] Uji pada database khusus: sukses, rollback, username duplikat,
  admin sudah ada, admin nonaktif, dan dua bootstrap bersamaan.
- [x] Jalankan verifikasi serta bandingkan fingerprint bi_bmt sebelum/sesudah.
- [x] Dokumentasikan dependensi, perintah bootstrap, preview, dan publish manual.

56 tes lulus tanpa skip; kompilasi Python serta CLI --help lulus.
Suite: bi_bmt_test_bootstrap_suite_20261022_c1; setiap tes bootstrap
menggunakan database bi_bmt_test_bootstrap_* baru, tanpa penghapusan data.
Fingerprint isi seluruh tabel bi_bmt sebelum/sesudah identik. app_users,
app_user_roles, dataset_publications, dan current_publications tetap kosong;
427 fakta aktif tidak berubah.

Tidak menjalankan bootstrap interaktif atau publikasi nyata pada bi_bmt.
