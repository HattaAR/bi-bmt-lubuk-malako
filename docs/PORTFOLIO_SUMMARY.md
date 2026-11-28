# Ringkasan Portofolio — 13 November 2026

Navigasi terkini: Kondisi Portofolio dan Riwayat & Tren adalah dua tab di Ringkasan Portofolio. [Pemetaan keputusan](EXECUTIVE_DECISIONS.md)


Pertanyaan: **“Bagaimana kondisi pembiayaan BMT pada tanggal laporan, dan bagian
mana yang perlu perhatian?”** Membantu memilih cakupan pemeriksaan lanjutan,
bukan rekomendasi penagihan/penyaluran atau kesimpulan sebab-akibat.

## Keputusan dan pemetaan

Instruksi terbaru menggantikan pemisahan Beranda/Kualitas pada PRD, DESIGN dan
referensi desain UI sebelumnya. Gaya putih–teal/Inter/sidebar dipertahankan;
susunan halaman diperbarui agar informasi tidak berulang. Halaman lain tidak
didesain ulang.

| Kebutuhan keputusan | Informasi/visual | Tindakan tersedia |
|---|---|---|
| Mengetahui kondisi laporan | Nama laporan, tanggal posisi/status, empat KPI | Filter marketing AND sektor / reset |
| Membandingkan jumlah dan nominal kolektibilitas | Satu baris per kategori dengan kolom Jumlah kontrak dan Sisa pokok | Pita menunjukkan porsi terhadap total cakupan. Tooltip menampilkan nilai tepat dan penyebut. |
| Memilih kontrak untuk diperiksa | Menunggak, KL/D/M, union unik Perlu Ditinjau | Tiga tautan Pemantauan dengan predikat yang sesuai |
| Menelusuri sumber | Metadata versi/sumber/hash dan ringkasan temuan dalam expander lazy | Buka Detail sumber laporan |

`/pimpinan` tetap halaman utama; `/kualitas-portofolio` adalah alias terdaftar
pada `st.navigation`, menjalankan guard executive lalu `st.switch_page`.
Pengguna anonim memperoleh login resmi; admin saja ditolak, tanpa data KPI.
Tidak ada menu Kualitas terpisah. Tautan kondisi saat ini Riwayat menuju
Ringkasan. URL dan fungsi menu lain tetap.

## Data dan definisi

Satu tindakan `read_executive_kpis(include_context=True)` menentukan publikasi
sekali per render. Kamus, dimensi, sumber, KPI, komposisi dan union memakai
transaksi baca-saja/snapshot yang sama. Tidak membaca Excel.

- Kontrak aktif: jumlah fakta/rekening unik per versi aktif, bukan nasabah.
- Outstanding: sisa pokok belum dibayar. Nominal lengkap pada tooltip.
- Tunggakan pokok: bagian outstanding, bukan tambahan.
- NPF: outstanding KL+D+M / total outstanding cakupan × 100%. Pembilang dan
  penyebut nominal lengkap pada tooltip KPI. Bukan rata-rata rasio kelompok.
- Porsi jumlah: jumlah kategori / seluruh kontrak cakupan. Porsi nominal:
  outstanding kategori / seluruh outstanding cakupan. Batang memakai skala
  0–100%, tidak dinormalisasi terhadap kategori terbesar.
- Komposisi Gelombang B menyandingkan nominal dan porsi pada baris yang sama.
  Ringkasan gabungan KL/D/M memakai porsi kategori sebelum dibulatkan.
  Kolektibilitas yang tidak dikenali tampil pada baris terpisah jika ada.
- Perlu Ditinjau: `tunggakan_pokok > 0 OR kolektibilitas IN (KL,D,M)` dari
  layanan existing. Setiap identitas kontrak dihitung sekali meski beririsan.
- Tidak ada publikasi: nilai `—`; filter kosong: jumlah/nominal hasil agregat
  nol dengan keterangan kosong; outstanding nol: NPF `—` dengan alasan;
  UNKNOWN: tetap dalam total, NPF belum lengkap (`—`). Nilai None bukan nol.
- Tanggal posisi hanya ditampilkan jika confirmed. NULL/unknown tetap
  “Tanggal posisi belum dikonfirmasi”; waktu ekspor/publikasi bukan pengganti.
- Nama teknis/hash tidak dijadikan judul laporan. Jika nama manusia tidak
  tercatat, fallback “Pembiayaan aktif”; identitas teknis hanya detail sumber.

Drilldown menyimpan kedua ID dimensi dari hasil yang tampil, menghapus state
pencarian/pagination/detail lama, memasang predikat menunggak / KL/D/M / union,
dan ID publikasi. Pemantauan memeriksa versi; jika berganti, daftar ditahan
hingga cakupan dipilih ulang/reset. Semua halaman dan tindakan tetap guarded.
Tidak ada rekomendasi otomatis, ambang sehat/aman, tren atau skor model di sini.

## Modul

- `pages/executive/home.py`: orkestrasi halaman dan satu pembacaan layanan.
- `src/ui/executive/portfolio_summary.py`: presentasi, fokus dan drilldown.
- `assets/css/portfolio_summary.css` menata dua kolom metrik sejajar serta
  menyesuaikan jarak sel dan kartu KPI dengan lebar konten.
- `src/ui/shared/routes.py`, `app.py`, `src/auth/ui.py`: katalog + alias resmi.
- `pages/executive/quality.py`: alias guarded, tanpa implementasi ganda.

Animasi memakai controller existing, tanpa controller/observer baru. Label dan
tooltip memuat hasil final; reduced-motion langsung menampilkan hasil akhir.

## Verifikasi

[Bukti Gelombang B](screenshots/viz-final-wave-b/verifikasi-browser.json)
mencakup komposisi sejajar, fokus keyboard, reflow, dan ketiga tautan
Fokus pemeriksaan. Catatan di bawah mendokumentasikan tahap penggabungan.

Tes data menggunakan fixture terpisah; browser memakai `app.py` melalui
`scripts/run_dashboard.create_app` dengan middleware sesi resmi dan akun
sintetis. Tidak ada bypass pada aplikasi. Bukti disimpan pada
`docs/screenshots/portfolio-summary/`. Penyelesaian dokumentasi dan cleanup:
15 November 2026; hasil fungsi/browser terakhir berasal dari 14 November,
setelah perubahan kode aplikasi terakhir. Tidak mengulang suite yang masih
berlaku, dan pengulangan tes tidak dihitung sebagai tes unik tambahan.

Fixture independen: 6 kontrak, outstanding Rp390.000.000, tunggakan
Rp70.000.000, outstanding KL/D/M Rp220.000.000, NPF 56,410256…%; menunggak 4,
KL/D/M 4, union 5. Angka ini **sintetis**, bukan rekonsiliasi portofolio produksi.

### Bug filter dan bukti akhir

Tes alias terakhir sempat gagal: marketing/sektor kembali ke `None` saat
melewati halaman Kualitas yang kini hanya melakukan redirect. Widget tidak
dirender pada halaman alias sehingga lifecycle pembersihan widget Streamlit
menghapus nilainya. Perbaikan terbatas pada dua filter Ringkasan: API native
`persist_state='session'` dipakai melalui `dimension_filter`; pemanggil lain
tetap memakai default sebelumnya. Key tidak berubah. Validasi ID dimensi
terhadap kamus, reset eksplisit, guard dan pembersihan sesi logout dipertahankan.

| Bukti tersimpan | Hasil dan cakupan |
|---|---|
| `alias-before.json` → `alias-after.json` | Kasus yang sama gagal sebelum perbaikan dan lulus sesudahnya; satu tes, bukan dua tes unik |
| `finish-regression.json` | Lima tes lulus, nol gagal/error/skipped: kombinasi filter/reset; kosong/nol/UNKNOWN; pencarian menu/logout; pencabutan role; login ulang lintas role |
| `final/browser.json` dan log sebelumnya | Bukti awal yang masih berlaku: grafik/nilai/porsi, tiga drilldown, detail sumber lazy, kondisi belum ada publikasi dan akses alias |
| `final/finish-browser.json` | Aplikasi asli + middleware: kembali lewat tautan Metodologi menjaga dimensi, tiga drilldown tanpa filter tersembunyi, scope publikasi lama ditolak, refresh/alias/reduced-motion, logout executive → admin → executive terisolasi |
| `final-checks.json` | Kompilasi 22 berkas Python berhasil pada pemeriksaan penutup; akun tes tercatat telah dinonaktifkan dan kredensial sementara dihapus |

Enam tes pada dua laporan lanjutan adalah enam kasus berbeda. Hasil tes lama
yang tidak terdampak tetap dipakai; tidak dijumlah ulang menjadi klaim seluruh
suite proyek lulus. Tidak ada perubahan kode aplikasi setelah bukti browser
akhir. Pemeriksaan 15 November terbatas pada kecocokan bukti/kode, kompilasi,
integritas, credential scan dan cleanup.

Browser Chrome menggunakan 1366×768 DPR 1, 1440×900 DPR 1, dan 982×776 DPR 1,25.
Inter lokal termuat, logo/menu terlihat, fokus keyboard teal dan tidak ada
overflow halaman. Dua grafik berdampingan pada desktop; pada 982 px grafik
ditumpuk agar label tetap terbaca. Screenshot penuh mempertahankan lebar
1440 px tetapi memperpanjang tinggi capture; pengukuran viewport tetap
menggunakan tinggi 768/900/776 px yang tercatat pada laporan browser.

- [Ringkasan penuh, sintetis](screenshots/portfolio-summary/final/finish-summary-full-1440.png)
- [1366×768](screenshots/portfolio-summary/final/finish-summary-1366.png)
- [1440×900](screenshots/portfolio-summary/final/finish-summary-1440.png)
- [982×776, DPR 1,25](screenshots/portfolio-summary/final/finish-summary-982.png)
- [Login setelah logout](screenshots/portfolio-summary/final/finish-logout.png)

### Integritas, cleanup, dan batas bukti

`integrity-after.json` membandingkan database `bi_bmt` dan 16 berkas terlindungi
dengan **baseline awal 13 November** (`integrity-before.json`), bukan baseline
baru. Seluruhnya cocok setelah cleanup: skema/isi/pointer produksi, Excel raw,
artefak model/ZIP, `dev.cmd`, requirements, `.gitignore`, dan konfigurasi dasar
venv yang tercatat. Tidak melakukan instalasi dependensi atau perubahan launcher.

Tiga akun fixture browser dinonaktifkan dan hash password dikosongkan;
`tests/.portfolio-summary-secret.json` dihapus. Akun pada lima database unit
test yang tercatat runner juga diperiksa tidak aktif/tanpa hash. Database dan
bukti tidak dihapus. Database/akun uji lain yang kepemilikannya tidak tercatat
tidak disentuh; akun demo dan akun produksi tidak diubah. Port tes 53828 sudah
tidak aktif saat pemeriksaan penutup; tidak ada proses pengguna yang dihentikan.
Credential scan pada berkas laporan/perubahan yang diperiksa tidak menemukan
nilai kredensial fixture. Staging kosong dan tidak dimodifikasi.

Perubahan halaman lain hanya tautan/penamaan Ringkasan dan pesan scope kedaluwarsa
di Pemantauan. Tidak mengubah aturan admin, historis, simulasi, model, atau
publikasi. Perubahan dokumentasi historis yang telah ada sebelum tugas ini
tetap dipertahankan dan bukan hasil penggabungan halaman.

Verifikasi UI memakai data sintetis, bukan sesi browser produksi pengguna;
UAT pengguna masih diperlukan. Tidak mengklaim peningkatan performa atau
regresi penuh seluruh proyek. Tahap sidebar berikutnya belum dikerjakan.

## Meninjau

Dari root PowerShell jalankan `.\dev`, masuk sebagai executive, pilih
**Ringkasan Portofolio**. Jika proses runtime lama masih berjalan, perubahan
modul yang sudah diimpor mungkin memerlukan Anda menekan Ctrl+C lalu `.\dev`;
agent tidak menghentikan server pengguna. Bookmark Kualitas diarahkan ke
Ringkasan setelah pemeriksaan sesi/role.
