# Pemulihan animasi dan waktu tampil

- [x] Reproduksi melalui launcher dev asli, DB sintetis, ukur render/watcher.
- [x] Perbaiki lifecycle controller hanya berdasarkan kegagalan yang terbukti.
- [x] Counter ringkasan/porsi treemap, tanpa mengubah rumus/luas bidang.
- [x] Tes terarah, interaksi/rekaman tiga viewport, reduced-motion, nilai final.
- [x] Ukur setelah perubahan, dokumentasi, integritas produksi/raw dan cleanup.

Desain, autentikasi, URL, snapshot, dan layanan data dipertahankan. Tidak ada
penundaan buatan, controller ganda, atau animasi baris tabel.

Final 2 November: 22 tes terarah lulus. Browser final/lifecycle lulus pada kode
terbaru setelah development mengantre rerun. GIF tersampel dapat dibuka; bukan
video 60 fps. Fingerprint produksi dan berkas terlindungi cocok, kredensial
fixture dihapus, akun tes dinonaktifkan, server 8550 milik tugas ditutup.
Lihat docs/MOTION_RECOVERY.md untuk angka, bukti, dan batasan startup/hot reload.
