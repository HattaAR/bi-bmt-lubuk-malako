# Konsentrasi Portofolio — tahap keempat

Instruksi pengguna adalah spesifikasi yang diotorisasi. Pertanyaan keputusan:
“Pada kelompok mana dana BMT terkonsentrasi, dan di mana tunggakan terkumpul?”

Arsitektur: pembaca baru baca-saja satu pointer memakai fakta dan kamus aktif.
Aturan pengelompokan murni dipakai agregasi dan predicate Pemantauan.
Layanan sektor/marketing lama tidak diubah karena dipakai Marketing.
UI Konsentrasi mengganti treemap/tabel dengan tab sektor/tenor/nominal dan dua
batang horizontal. Nama dan URL tetap; tiga tahap sebelumnya dipertahankan.

Nominal: batas existing historis <10 juta, 10–50 juta inklusif, >50 juta;
nol valid, NULL/negatif/invalid masuk Tidak diketahui. Tenor: nilai tepat
per kode periode sumber, bukan rentang bulan/hari. Kode periode angsuran
belum terbukti satuan tenor; tidak dikonversi dan keterbatasan ditampilkan.

- [x] Baca kode/dokumen, petakan sumber dan dependensi; baseline awal disimpan.
- [x] Tes dahulu pengelompokan, rasio, nol/unknown dan scope SQL.
- [x] Implementasi pembaca/agregator serta drilldown sebelum pagination.
- [x] Tab, grafik, tooltip, reset, pilihan terbaru dan guard.
- [x] Tes terarah/regresi relevan; browser launcher resmi tiga viewport.
- [x] Dokumentasi, integritas baseline, cleanup, berhenti tahap keempat.

Tidak ada migrasi/backfill, perubahan produksi/raw/model/dependensi/launcher,
Marketing, Tren atau alur admin. Tidak ada commit/push/perubahan staging.

## Penutup berdasarkan bukti, 16 November 2026

Bug frontend sektor tanpa nama berhasil direproduksi pada browser asli:
ringkasan sudah 2 kontrak, tetapi dropdown masih kelompok Usaha Fiktif A.
Menghapus key saja tidak mengganti nilai widget frontend yang masih hidup.
Perbaikan mengisi key tidak valid dengan opsi sah secara eksplisit; key sah
dipertahankan. AppTest tidak mereproduksi bug, sehingga tidak dipakai sebagai
satu-satunya bukti penutup. Browser sesudah perbaikan memeriksa nilai dropdown
dan drilldown 2 kontrak/Rp1.700,00/Rp170,00 dengan filter ID sektor asal.

Sesi penutup memperluas bukti hanya pada bagian terdampak: pilihan sah yang
dipertahankan, penggantian dimensi, hasil kosong tanpa aksi lama, reset,
pilihan terbaru langsung diikuti aksi, pagination, penolakan publikasi lama,
navigasi kembali, serta logout executive/admin/executive. Sembilan screenshot
akhir diperbarui setelah indikator tab disamakan ke teal. Tidak menambah
animasi, controller, dependensi, atau fitur halaman lain.

21 kasus tes unik akhirnya lulus. Pengulangan/percobaan gagal tetap disimpan
dan tidak dihitung sebagai tes unik tambahan; rincian matriks di
docs/CONCENTRATION.md. Satu tes UI lama diselaraskan dengan penggantian treemap
menjadi tab dan dua grafik, dengan assertion filter/reset/guard tetap aktif.
Kompilasi 14 berkas Python lulus. Minimum kontras sampel grafik/tab 5,33:1;
fokus teal 2 px; font lokal Inter; tiga viewport tanpa overflow horizontal.

`docs/screenshots/concentration-stage4/browser/final/browser.json` memuat
hasil final dan hash implementasi yang sesuai kode. `failure-state.json`
adalah bukti lama sebelum perbaikan, bukan hasil penutup. Bukti tes terdahulu
yang tidak terdampak tetap digunakan; tidak menjalankan ulang seluruh suite.

Integritas akhir: fingerprint bi_bmt, 22 berkas terlindungi, dan staging Git
cocok dengan baseline awal. Tiga akun browser sintetis dinonaktifkan dan hash
password dibersihkan; kredensial sementara dihapus. Akun unit di sembilan
database tes tercatat nonaktif. Database/bukti tes dipertahankan. Server milik
tugas di port 37079 diverifikasi kepemilikannya, dihentikan, lalu dipastikan
tidak lagi mendengarkan. Tidak menghentikan server pengguna/akun demo.

Keterbatasan tetap: kode periode sumber belum membuktikan satuan tenor;
analisis per nilai/kode bersifat deskriptif. UAT BMT belum dilakukan dan
animasi tetap ditunda. Tidak lanjut ke tahap berikutnya.
