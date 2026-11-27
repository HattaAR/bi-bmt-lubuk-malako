# Paket demo Admin lokal

Lanjutan skrip demo_admin.py yang sudah dibuat; tidak mengganti parser/layanan.
Data fiktif posisi 31 Juli/31 Agustus 2026, cakupan sama. File gagal memuat nominal
negatif dan rekening berulang. Reset membuat database baru, tidak menghapus lama.

- [x] Periksa kondisi aktual dan perbaiki adapter koneksi/konfigurasi demo.
- [x] Buat berkas Excel/kamus tanpa menimpa yang ada; validator asli dan nilai
  harapan independen. Siapkan DB/user MySQL terbatas serta akun aplikasi melalui
  bootstrap/admin resmi. Simpan konfigurasi/kredensial privat di data/demo/admin.
- [x] Launcher app.py/middleware resmi, port kosong, penanda Data Demo.
- [x] Browser nyata: dua validasi/load/preview/publikasi, dashboard kedua versi,
  riwayat dan invalid yang tidak mengubah pointer. Semua penulisan DB demo.
- [x] Uji reset ke database kosong baru, database lama tetap; panduan/operator,
  fingerprint produksi/berkas terlindungi dan hentikan proses tes milik tugas.

Hasil akhir 9 November 2026:
- 5 tes terarah lulus; kompilasi lulus. Dua validasi parser (8/10 baris) dan file
  gagal (ACCOUNT_DUPLICATE, CORE_MONEY_INVALID) memakai parser tanpa perubahan.
- Seluruh tiga file diuji lewat form/login/admin asli pada desktop 1440×900.
  Dua publikasi, dashboard 63/81 juta, NPF 23,81/7,41%, riwayat serta penolakan
  file gagal/pointer tidak berubah lulus. Screenshot menunggu angka visual final.
- Reset menghasilkan generasi baru tanpa menghapus lama; dua generasi teruji
  tetap menyimpan masing-masing 18 fakta dua snapshot dan dua publikasi.
  Generasi yang diserahkan kosong, akun admin/pimpinan diuji login/logout melalui
  launcher CMD yang sama dengan operator. Akun demo dipertahankan untuk presentasi.
- Audit fingerprint produksi dan hash berkas terlindungi lulus; hash Excel cocok
  dengan salinan immutable unggahan yang diuji. Login MySQL demo ditolak membaca
  fakta produksi. Konfigurasi privat diabaikan Git. Server pengujian dihentikan.

Panduan: docs/ADMIN_DEMO.md dan data/demo/admin/PANDUAN.md.
Bukti: data/demo/admin/bukti/browser.json, smoke.json, integrity-after.json,
demo-generations.json, screenshot alur/riwayat/penolakan/dashboard.
