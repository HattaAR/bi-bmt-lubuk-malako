# Login dan pembatasan akses Streamlit

Spesifikasi: instruksi pengguna, AGENTS.md, PRD.md §5, DESIGN.md §24.
Gunakan Argon2id existing, akun/role database, dan halaman tujuan minimal.
Tidak mengubah ETL, publikasi, KPI, data Excel, akun bi_bmt, atau skema.

- [x] Baca dokumentasi Streamlit sesuai versi dan panduan security yang relevan.
- [x] Tulis tes layanan login generik, inactive/no role, throttle, sesi terisolasi,
  timeout/logout, role tunggal/ganda, dan pencabutan akses.
- [x] Implementasikan layanan autentikasi/role tanpa cache hasil global, limiter
  percobaan per proses, serta guard sesi yang selalu membaca status/role terbaru.
- [x] Buat CLI interaktif akun executive: autentikasi admin, role executive saja,
  penolakan duplikat, transaksi/rollback, password tersembunyi.
- [x] Implementasikan login form, navigasi role, tiga halaman minimal, dan guard
  di halaman serta tindakan validasi/riwayat/KPI baca-saja.
- [x] Uji seluruh alur memakai database bi_bmt_test_*; uji aplikasi lokal dengan
  Streamlit AppTest dan browser bila tersedia, tanpa kredensial nyata.
- [x] Dokumentasikan batas local throttle, sesi 15 menit/8 jam, login lifecycle,
  perintah menjalankan aplikasi/CLI, serta hasil verifikasi dan keterbatasan.
- [x] Bandingkan fingerprint bi_bmt sebelum/sesudah. Tidak membuat akun nyata.

## Hasil verifikasi 22 Oktober 2026

- `python -m unittest discover -s tests -v`: **100 tes lulus**, 49,921 detik,
  tanpa skip; termasuk ETL, publikasi, KPI, bootstrap, login, guard tindakan,
  CLI executive, dan delapan tes UI AppTest.
- Database dasar tes: `bi_bmt_test_auth_final_20261022_01`. Tes auth/UI,
  bootstrap, dan KPI juga menggunakan database anak baru `bi_bmt_test_*`.
  Schema/lookup sumber dibaca saja; seluruh fixture dan perubahan role hanya
  pada database pengujian. Tidak ada pembersihan riwayat produksi.
- Tes tindakan membuktikan role palsu di state tidak memberi izin; deaktivasi
  setelah halaman dibuka memblokir validasi sebelum sumber diproses. CLI
  pembuatan executive menolak kredensial admin salah dan pencabutan admin
  sebelum transaksi, serta rollback bila insert role gagal.
- `python -m compileall -q app.py src pages tests`: exit 0.
- `python -m pip check`: `No broken requirements found`.
- Startup Streamlit 1.66.1 pada `127.0.0.1:8517`: `/` HTTP 200,
  `/_stcore/health` HTTP 200 dengan isi `ok`. Server sementara dihentikan
  dan port diperiksa sudah tertutup.
- Fingerprint isi semua 14 tabel `bi_bmt` identik dengan sebelum perubahan
  dan sebelum suite regresi. Tetap satu akun aktif dengan role admin saja;
  publikasi aktif 1, dataset 34, kamus 33, 427 fakta. Fingerprint seluruh file
  sumber cocok dengan metadata database. Tidak membuat akun nyata/publikasi.
- Tidak tersedia alat otomasi browser lokal. AppTest menguji perilaku UI tanpa
  browser; HTTP startup tidak membuktikan tampilan browser. Piksel, fokus
  keyboard, dan perilaku password manager belum diuji secara visual.

Tidak ada pekerjaan kode/pengujian wajib tahap ini yang tertunda. Pembuatan
akun pimpinan nyata dijalankan pengguna; penyempurnaan visual dan deployment
jaringan merupakan tahap terpisah.

## Berkas implementasi tahap ini

- Entry/config: `app.py`, `.streamlit/config.toml`, `requirements.txt`.
- Autentikasi: `src/auth/service.py`, `src/auth/session.py`,
  `src/auth/throttle.py`, `src/auth/ui.py`, `src/auth/actions.py`,
  `src/auth/create_executive.py`.
- Transaksi akun: `src/database/executive_accounts.py`.
- Halaman minimal: `pages/admin/upload.py`, `pages/admin/history.py`,
  `pages/executive/home.py`.
- Tes: `tests/test_auth_session.py`, `tests/test_auth_mysql.py`,
  `tests/test_auth_actions.py`, `tests/test_auth_ui.py`,
  `tests/test_create_executive_cli.py`.
- Dokumentasi: `docs/AUTHENTICATION.md`, `docs/PUBLICATION_ACTIVE.md`,
  rencana ini.

Kelanjutan terakhir menambahkan bukti guard tindakan pada tes MySQL,
menjaga pesan kegagalan tes CLI tidak mencetak argumen password, menjalankan
seluruh regresi/kompilasi/startup, serta menyelesaikan dokumentasi. Implementasi
login dan halaman yang sudah ada diteruskan tanpa dibangun ulang.
