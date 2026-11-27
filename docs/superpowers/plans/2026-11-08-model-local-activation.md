# Aktivasi Analisis Model lokal melalui .\dev

Otorisasi pengguna: inferensi baca-saja pada record produksi yang detailnya dibuka,
tanpa penyimpanan skor atau perubahan data. Tidak mengubah service/guard/policy.

- [x] Snapshot .env, pip freeze/list, Python, launcher/requirements, hash raw/model/ZIP,
  indeks Git dan fingerprint seluruh tabel produksi dalam backup privat ignored.
- [x] Dry-run delta sembilan paket dengan constraint integrasi; siapkan empat wheel
  versi lama untuk rollback offline, lalu instal hanya delta yang telah diperiksa.
- [x] Aktifkan dua flag privat pada DB_NAME=bi_bmt; launcher/dev.cmd tetap port 8501.
- [x] pip check dan tes terarah utama/DB sintetis; verifikasi satu record valid dan
  satu record ineligible produksi melalui reader/service, tanpa impersonasi login.
- [x] Integritas, cleanup akun tes, dokumentasi rollback/aktivasi dan instruksi
  menjalankan ulang .\dev. Jangan menghentikan server pengguna atau commit/push.

Hasil: 72 tes lulus (0 gagal/galat/skipped), pip check lulus. Bukti dua record
tersimpan sebagai status saja, tanpa nilai skor; tidak diulang saat finalisasi.
Finalisasi memverifikasi konfigurasi melalui create_app resmi tanpa bind port,
fingerprint produksi, hash terlindungi/index, versi/requirements, ignore Git dan
akun sintetis yang sudah dinonaktifkan/hash NULL. Port 8501 tidak aktif saat cek.
Kesalahan pembanding check-ignore Windows (CRLF stdin) diperbaiki dengan NUL
bytes; tidak mengubah aturan ignore. Tidak ada inspeksi browser login produksi.
Rollback penuh belum dijalankan; empat wheel/hash dan sintaks skrip terverifikasi.
Panduan aktual: docs/MODEL_LOCAL_ACTIVATION.md.
