# Model & Metodologi — lanjutan redesign, presentasi saja

- [x] Periksa diff/aturan/layanan/dokumen dan tiga pasangan referensi UI.
- [x] Inventaris nyata: models kosong; notebook/evaluasi belum ditemukan.
- [x] Pertahankan tiga tab/key, guard/URL serta scope halaman.
- [x] Panduan BI, definisi/penyebut, data/posisi/publikasi, status model jujur.
- [x] Detail lazy, unduhan panduan publik tanpa path internal/angka buatan.
- [x] Tes terarah: 14 kasus unik kumulatif; satu koreksi diuji ulang saja.
- [x] Browser app.py asli, tiga viewport, pencarian/tautan/download/keyboard.
- [x] Reduced-motion, no replay, regresi Beranda/Kualitas/Riwayat dan logout.
- [x] Screenshot final, kompilasi/kontrak kode dan integritas terhadap baseline.
- [x] Cleanup secret/akun/proses pengujian milik tugas ini; dokumentasi final.

Tidak training/tuning, tidak memuat artefak, tidak mengubah aturan data atau
integrasi. Konflik status lama DATA_ARCHITECTURE dicatat, bukan dijadikan
kondisi aktual UI. Bukti kumulatif: docs/screenshots/methodology-redesign/.
Berhenti setelah halaman siap ditinjau.

Selesai 31 Oktober: browser-progress mencatat ketiga viewport (bukan hanya dua),
`browser.json` menuntaskan pencarian/unduhan/tautan/reduced-motion/regresi/logout.
174 sampel kontras minimum 5,09:1; outline keyboard teal tanpa shadow merah,
overflow halaman nol dan label unduhan final utuh. 14 kasus tes unik lulus
secara kumulatif (satu koreksi diuji ulang terarah); sumber bukti tetap kosong,
metrik tidak diisi. Integritas baseline lulus; secret dihapus, akun sintetis
dinonaktifkan, port uji 8546 ditutup. Bukti di docs/screenshots/methodology-redesign/.
