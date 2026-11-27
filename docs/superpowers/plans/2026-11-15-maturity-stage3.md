# Jatuh Tempo Pembiayaan — tahap ketiga

Instruksi pengguna menjadi spesifikasi implementasi yang diotorisasi.
Pertanyaan: pembiayaan mana yang segera/sudah melewati jatuh tempo kontrak
tercatat dan masih memiliki sisa pokok, pada tanggal posisi laporan?

Arsitektur: aturan rentang kalender murni dipakai agregator baca-saja dan
pembangun predicate SQL Pemantauan. Satu pointer/snapshot, tanpa skema baru.
UI putih–teal existing, tiga KPI ringkas, dua grafik batang, aksi kelompok
ber-guard. Unknown posisi tidak menghasilkan angka waktu nol.

- [x] Baca implementasi, aturan tanggal, guard/filter; baseline awal tersimpan.
- [x] Tes batas tanggal, validitas, rekonsiliasi dan predicate sebelum implementasi.
- [x] Pembaca/layanan snapshot dan filter Pemantauan sebelum pagination.
- [x] Halaman, menu, konteks/filter, grafik dan drilldown terikat publikasi.
- [x] Tes terarah, fixture bertanggal pasti dan browser launcher resmi desktop.
- [x] Dokumentasi, integritas awal–akhir, cleanup akun/proses tes milik tugas.

Tidak mengubah tanggal posisi/metadata produksi, ETL/publikasi, angsuran,
raw/model/dependensi/launcher, atau halaman lain di luar tautan terkait.
Tidak ada commit, staging, atau penulisan produksi.

Ditutup 16 November 2026 berdasarkan hasil tes/browser 15 November yang masih
berlaku dan pemeriksaan penutupan baru. Tidak mengulang suite/browser penuh.
Callback pilihan kelompok lulus `selection-green` dan browser `visual-final`.
Fingerprint produksi, 19 berkas terlindungi dan staging cocok baseline awal;
akun sementara nonaktif, rahasia dihapus, port 50077 tutup. Tidak ada database
atau bukti tes dihapus. Rincian: [MATURITY.md](../../MATURITY.md).
