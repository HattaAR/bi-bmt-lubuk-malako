# Simulasi Jadwal Pokok

**Keputusan 15 November 2026:** akses skenario berada pada
Pemantauan Pembiayaan → Detail → **Simulasi pokok**. Menu mandiri dihapus;
`/simulasi-jadwal` menjadi alias ber-guard ke Pemantauan untuk memilih kontrak.
Mesin bulanan, kalender, Decimal dan pembulatan di dokumen ini tetap berlaku.
Pengguna memilih bulanan sebagai asumsi skenario secara eksplisit, terpisah dari
kode periode sumber B/M yang belum dipetakan. Tidak ada tanggal default hari ini.
Signature mencakup record/publikasi/input; hasil lama dibatalkan saat berubah.
Tidak ada penilaian kemampuan bayar. Lihat [MONITORING.md](MONITORING.md).
Uraian tata letak/slider/tautan antarhalaman di bawah adalah riwayat versi lama.

Redesign 30 Oktober 2026: [SIMULATION_REDESIGN.md](SIMULATION_REDESIGN.md).
Menambahkan grafik bertangga sisa pokok dari jadwal layanan, shell modern dan
retensi konteks kembali ke Pemantauan; aturan perhitungan di bawah tetap berlaku.
Bagian verifikasi 25 Oktober merupakan catatan implementasi sebelumnya.

Halaman `/simulasi-jadwal` mengikuti pasangan referensi desain UI
`references/pimpinan/simulasi_jadwal_bi_bmt_lubuk_malako/{screen.png,code.html}`:
pilihan/ringkasan kontrak, asumsi kiri, hasil kanan, perbandingan alternatif,
rincian jadwal dan dasar perhitungan. Inter lokal, sidebar 256 px dan formatter
Indonesia dipakai bersama halaman pimpinan. HTML memakai Plus Jakarta Sans dan
sidebar 240 px; native selectbox/number/date/slider/expander berbeda detailnya.
Tanggal pembayaran dan kolom tanggal jadwal ditambahkan sesuai kebutuhan pengguna.

## Data dan batas fungsi

- Sumber pokok hanya outstanding dari publikasi aktif current_publications.
  Pembaca `get_simulation_context` memakai ulang transaksi READ ONLY / REPEATABLE
  READ Pemantauan, satu pointer per pemuatan. Tidak membaca rekening asli/Excel
  atau menggunakan historis sebagai pengganti kontrak aktif.
- Cari kode anonim lalu pilih kontrak. Maksimal 25 pilihan ditampilkan per hasil
  pencarian; cari kode untuk mempersempitnya. Detail Pemantauan menyediakan tombol
  Simulasikan Pokok yang mengikat kode dan ID publikasi yang sedang dilihat.
- Kode memasukkan versi dataset. Publikasi berganti menghasilkan stale_scope atau
  stale_version, bukan pemilihan kontrak versi lain diam-diam. Pengguna memilih
  ulang. Status dan role executive dicek ulang pada halaman/tindakan; admin saja
  tidak berhak. Tidak ada bypass login atau cache global identitas/hasil.
- Hasil hanya di sesi pengguna. Signature memuat publikasi, kode, outstanding,
  jumlah bulan dan tanggal pertama. Perubahan kontrak/pencarian/input/publikasi
  membatalkan hasil; slider dan input angka disinkronkan. Tidak menganggap hasil
  lama masih berlaku. Hitung memeriksa ulang akses dan memakai sumber yang baru
  dibaca pada rerun yang sama.
- Reset mengosongkan hasil/tanggal dan mengembalikan jumlah bulan menjadi 12,
  sambil mempertahankan kontrak yang dipilih. Hasil baru perlu Hitung lagi;
  tidak otomatis mengisi tanggal komputer atau tanggal posisi.
- Tidak menulis kontrak, jadwal, NPF, kolektibilitas, prioritas atau skor ke DB.
  Tidak ada migrasi skema untuk simulasi. Gangguan database, belum ada publikasi,
  pencarian kosong dan kontrak versi lama memiliki pesan aman.

## Rumus, tanggal dan pembulatan

Aturan PRD/AGENTS/DESIGN: pembagian outstanding pokok ke jumlah bulan positif.
Implementasi murni di `src/services/simulation.py`, tanpa SQL/Streamlit.

1. Pokok P adalah Decimal, finite, tidak negatif, maksimal dua desimal, sesuai
   rentang DECIMAL(18,2) data mart. Tunggakan adalah bagian outstanding dan tidak
   ditambahkan lagi. Float, nilai negatif/ambigu, dan jumlah bulan tidak valid
   ditolak, bukan diperbaiki secara diam-diam.
2. Jumlah periode n bilangan bulat 1–36. Batas ini fasilitas UI mengikuti referensi,
   bukan kebijakan tenor/persetujuan BMT. Periode selalu **bulan kalender**.
3. Pokok reguler = floor(P/n ke Rp0,01). Periode 1 sampai n−1 memakai nilai ini.
   Periode n = P − jumlah pembayaran sebelumnya. Karena itu total persis P dan
   sisa akhir nol, termasuk nominal kecil yang pembayaran awalnya nol.
4. Tanggal input adalah tanggal pembayaran pertama, bukan posisi laporan.
   Jika awal merupakan akhir bulan, seluruh tanggal berikutnya akhir bulan.
   Selain itu hari awal dipertahankan, dibatasi akhir bulan bila perlu, lalu
   kembali ke hari awal pada bulan berikutnya. Contoh 31 Jan 2024 → 29 Feb →
   31 Mar; 30 Jan 2023 → 28 Feb → 30 Mar. Jadwal melewati tahun 9999 ditolak.
   Rentang input UI mulai 1900; ini rentang teknis kalender, bukan aturan akad.
5. Alternatif 6/12/18 bulan dan n terpilih memakai P yang sama. Total setiap
   alternatif tetap P. Beban relatif = rata-rata pokok sebelum pembulatan pada
   alternatif / rata-rata terbesar di tabel × 100%. Ini bukan penghematan terhadap
   akad lama. Pada P=0, seluruh pembayaran nol dan rasio relatif None/—.

Yang belum didukung: margin, denda, biaya, angsuran total, penghematan pembayaran
lama, penilaian kemampuan bayar, restrukturisasi resmi dan perubahan skor.
Tidak disalin dari referensi: angka contoh dan badge Data ilustrasi sebagai
identitas portofolio. Label Simulasi ilustratif merujuk pada sifat skenarionya.
Hasil bukan persetujuan penjadwalan kembali atau bukti risiko menurun.

## Menjalankan dan verifikasi 25 Oktober 2026

```powershell
.venv/Scripts/python.exe -m streamlit run app.py
```

Login executive, pilih Simulasi Jadwal atau buka Detail Pemantauan lalu Simulasikan
Pokok. Tidak ada akun nyata yang dibuat saat pengembangan ini.

Sepuluh tes awal lulus (`tests/simulation-tests.log`): pembulatan/total/nominal
kecil/nol, EOM/kabisat, input invalid, alternatif, pilihan/pencarian, versi lama,
belum publikasi, snapshot tunggal, hitung/reset, slider dan guard/sidebar.
Lima pemeriksaan tambahan lulus (`tests/simulation-extra-tests.log`): batas nominal,
pembatalan hasil oleh tanggal/kontrak/publikasi, INSERT ditolak MySQL 1792 pada
transaksi baca-saja, regresi detail Pemantauan dan navigasi role. Ada satu tes
yang diulang setelah diperkuat: total **14 tes unik** relevan. Semua penulisan
fixture hanya pada database baru bi_bmt_test_* melalui helper yang menolak bi_bmt.

Browser Chrome headless memakai app.py asli, akun Argon2id sintetis dan DB uji.
Alur lengkap detail Pemantauan → Simulasi, tanggal kosong ditolak, pengisian hari/
bulan/tahun native, jadwal tiga bulan dengan 29 Feb, jumlah pokok/akhir nol,
alternatif, perubahan input/kontrak, outstanding nol dan Reset sudah lulus
sebelum pemeriksaan layout. Penjumlahan nominal tabel dilakukan terpisah dari
layanan Python. Tidak ada injeksi session state/bypass pada aplikasi utama.

Diagnosis harness: tanggal Streamlit 1.66 memiliki input date tersembunyi dan
segmen hari/bulan/tahun yang terlihat. Script semula memilih input tersembunyi;
script diperbaiki untuk keyboard pada segmen dan meninggalkan kontrol agar nilai
dikomit. Tombol berikon dipilih berdasarkan label, dan penantian memperhatikan
widget nyata, bukan skeleton. Ini perbaikan pengujian, bukan perubahan autentikasi.

Inspeksi layout 982 px menemukan selector melewatkan stLayoutWrapper, sehingga
dua panel masih sempit berdampingan. Selector dikonsolidasikan sesuai DOM, tanpa
zoom/scale. Pemeriksaan visual saja diulang setelah CSS berubah; kasus hitung/
reset/nol yang telah lulus tidak diulang. Sidebar buka/tutup, regresi Beranda,
Marketing/Pemantauan dan logout lulus pada putaran akhir. Tidak ada overflow
horizontal halaman; tabel memakai wadah scroll. Tidak ada pengujian ponsel.

Viewport: 1366×768, 1440×900, 982×776 DPR 1,25; font aktual Inter lokal, judul
28 px, padding panel 24 px, radius 12 px. Pada 982 sidebar terbuka, kedua panel
x=288/lebar=652; panel hasil berada setelah panel asumsi, bukan saling menimpa.
Sidebar tertutup: main x=0. Slider hijau/abu-abu terukur dengan proporsi 12 dari
rentang 1–36 (31,4286%), bukan seluruh track hijau. HTML/aplikasi dibandingkan
pada 1440×1900 CSS px, DPR 1, scale 1. Screenshot seluruh halaman mempertahankan
lebar/DPR dan menambah tinggi untuk merekam isi.

Artefak: `docs/screenshots/simulation/`, screenshot seluruh halaman tiga ukuran,
target HTML, nol dan regresi. `measurements.json` merekam mode visual_only;
nilai null berarti kasus fungsi tersebut tidak diulang pada putaran visual akhir,
bukan klaim bahwa ia baru diuji. Script `scripts/check_simulation_visual.py`
mendukung BI_BMT_SIMULATION_VISUAL_ONLY=1; mode default menjalankan alur lengkap.
Fixture `tests.prepare_simulation_browser` selalu membuat DB uji baru. Rahasia
sementara `tests/.login-browser-secret.json` diabaikan Git dan dihapus sesudah uji.
Screenshot berisi data sintetis, bukan portofolio aktual atau UAT pengguna.

Kompilasi Python terkait lulus. Rekonsiliasi baca-saja produksi tetap publikasi
1/dataset 34 (ID hasil baca, bukan konstanta), 427 kontrak, outstanding
Rp6.497.629.974,00 dan NPF 4,0028418060%. Fingerprint seluruh isi bi_bmt tetap:
`17451e2368b46fc8379bb2882362369463d0a070e585107aa3bab4aca31324fb`.
Excel, akun nyata, publikasi dan data produksi tidak diubah.

## Pekerjaan historis terpisah yang masih tertunda

Produksi masih no_publication untuk historical. Review/penerapan skema historis,
load SQLRESULT, preview dan publish historis pada bi_bmt belum dijalankan dan
bukan prasyarat simulasi pokok aktif. Ikuti `docs/HISTORICAL_ANALYSIS.md` ketika
pekerjaan produksi tersebut diotorisasi. UAT pengguna juga belum dilakukan.
