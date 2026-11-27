# Pemantauan Pembiayaan — hasil tahap kedua

Detail kini memuat Setoran pokok terakhir. Pembaca operasional menampilkan riwayat belum tersedia sampai bukti transaksi BMT dikonfirmasi. [Pemetaan keputusan](EXECUTIVE_DECISIONS.md)


15 November 2026. Keputusan pengguna menggantikan nama Pemantauan & Prioritas
dan akses Simulasi mandiri. Pertanyaan: **Pembiayaan mana yang perlu
ditindaklanjuti, dan apa alasannya?** Tidak ada tahap sidebar lain yang dikerjakan.

## Hasil implementasi

- Daftar tetap tabel operasional dengan cakupan Perlu Ditinjau/Semua,
  pencarian anonim, dimensi, sort, pagination, reset dan alasan per record.
  Kondisi tunggakan > 0 ATAU KL/D/M tetap union, bukan penjumlahan kelompok.
- Detail membedakan kontrak, saldo/status laporan, angsuran asli nullable,
  serta skenario pengguna. Tooltip menjaga arti nominal, tunggakan, margin
  dan tanggal. Tanggal posisi unknown tidak diganti tanggal lain.
- Simulasi pokok di detail memakai mesin bulanan existing. Asumsi periode dan
  tanggal pertama wajib dipilih. Input/record/publikasi berubah membatalkan
  hasil; menutup detail mempertahankan state daftar. Tidak ada penyimpanan jadwal.
- URL `/simulasi-jadwal` menjadi alias resmi ber-guard ke Pemantauan, tanpa menu
  sendiri. Ringkasan dan URL `/pimpinan` tetap dipertahankan.
- Detail operasional tidak menampilkan/memanggil model. Penelitian dan evaluasi
  dipertahankan; teks Metodologi/unduhan hanya dikoreksi agar tidak mengklaim
  skor masih tampil di detail. Tidak ada perubahan artefak/dependensi/flag privat.
- Controller motion yang sama dipakai. Satu kondisi nama halaman diperbarui
  agar modal baru tetap diterima; tidak ada controller/observer tambahan.

## Audit angsuran dan kesiapan produksi

Audit baca-saja sheet SQLRESULT pada 1.XLS menghasilkan 427 baris:
426 angsuran positif, 1 nol; jml_angsuran_per_bulan seluruhnya nol.
Kode periode B 385 dan M 42, tanpa pemetaan resmi bulan/minggu.
Database produksi belum memiliki kolom angsuran baru. **Nilai produksi tetap
`—`**, tidak dihitung dari nominal/tenor. Ekstensi nullable DECIMAL(20,2),
ETL opsional, lineage dan rekonsiliasi telah diuji pada database sintetis saja.
Tidak ada DDL otomatis di pembaca/UI.

Langkah penerapan kelak: backup dan izin penerapan → fungsi ekstensi skema
eksplisit → kandidat baru lewat ETL resmi → rekonsiliasi/preview → izin publikasi
terpisah. Jangan backfill/UPDATE fakta terpublikasi. Menambah kolom saja tidak
mengisi versi dashboard lama. Detail mekanisme dan kondisi reuse kandidat lama:
[MONITORING.md](MONITORING.md).

## Bukti verifikasi

Bukti lokal tersimpan di `docs/screenshots/monitoring-stage2/` serta laporan
runner existing di `docs/screenshots/portfolio-summary/monitoring-stage2-*.json`.
Pengulangan kasus di bawah **tidak dihitung sebagai tes unik tambahan**.

| Bagian | Hasil dan bukti |
|---|---|
| Parsing angsuran positif/nol/NULL/invalid; signature konteks; tanpa model; skema dan idempotensi | Lima kasus awal lulus di `monitoring-stage2-green.json`. Kasus skema diulang setelah warning baru, tetap lulus di `monitoring-stage2-last.json`. |
| Warning saat skema lama belum menyimpan angsuran | Red/green terarah; hasil lulus `monitoring-stage2-storage-green.json`. Nilai inti/summary tetap sama. |
| Daftar OR, filter, pagination, snapshot; detail/alias/guard; presentasi dan struktur role | 16 kasus pada `monitoring-stage2-regression.json` lulus. |
| Mesin simulasi, total/zero/rounding/kalender/invalid; snapshot/read-only; state detail | `monitoring-stage2-simulation.json` berisi hasil awal: dua tes UI masih mengikuti pola halaman lama. Keduanya disesuaikan dengan alur detail/alias, bukan melemahkan guard. Kasus invalidasi record/publikasi lulus pada `monitoring-stage2-simulation-corrected.json`; kasus hitung/reset/akses lulus pada `monitoring-stage2-final-unit.json`. Kasus mesin/service lain pada laporan awal sudah lulus dan tidak diulang tanpa perubahan. |
| Pembaca kolom baru positif/nol/NULL dan kode B/M/X; teks status penelitian | Lulus pada `monitoring-stage2-final-unit.json`, bersama dua regresi presentasi Metodologi. |
| Pencabutan role saat hitung; penolakan admin dan versi lama | Lulus `monitoring-stage2-access-final.json`. Pencabutan seluruh role memicu AuthenticationRequired dan membersihkan sesi; tidak mengembalikan hasil. Ini memperbaiki ekspektasi exception tes awal yang salah, tanpa mengubah guard aplikasi. |
| Helper animasi | Empat kasus pada `monitoring-stage2-last.json` lulus. Kegagalan guard-test pada laporan itu telah digantikan hasil `monitoring-stage2-access-final.json`. |
| Isolasi fixture skema lama/baru | Tiga kasus pada `monitoring-stage2-isolation-final.json` lulus. Tes reader ekstensi dan warning legacy memakai kelas/database berbeda agar DDL pada satu tes tidak memengaruhi skema tes lain. Tidak ada perubahan aplikasi tambahan. |
| Kompilasi | 20 berkas Python lulus; `compile.json`. `git diff --check` lulus (peringatan normalisasi LF/CRLF saja). |

Browser memakai **app.py asli + scripts/run_dashboard.create_app**, autentikasi
dan middleware cookie resmi, database/akun sintetis terpisah, port 57932.
Laporan final `browser/final/browser.json` menggabungkan bukti tiga viewport
dengan penyelesaian bagian navigasi yang tertunda; tidak mengklaim setiap fase
diulang. Ukuran CSS/DPR: 1366×768/1, 1440×900/1, 982×776/1,25.

- Angsuran Rp1.500,25, Rp0,00 dan `—` terbaca berbeda; dialog di dalam viewport,
  halaman tidak overflow horizontal. Tabel boleh scroll di wadahnya.
- Logo dan sidebar terlihat setelah dialog ditutup. `logoVisible=false` saat
  modal terbuka berarti overlay modal native menutupi hit-test; pemeriksaan
  `sidebarVisibleAfterClose=true` menguji logo yang benar-benar terlihat.
- Fokus keyboard terukur 2px teal `rgb(22,119,107)` pada tiga viewport.
- Simulasi Rp9.000.000/7 menghasilkan reguler Rp1.285.714,28, terakhir
  Rp1.285.714,32, total Rp9.000.000 dan saldo akhir nol. Tanggal kedua
  29 Februari 2024 dari pembayaran pertama 31 Januari. Perubahan 7→4 bulan
  membatalkan hasil; hitung ulang dan reset lulus. Pagination tetap halaman 2
  setelah detail dibuka/ditutup.
- Kedua filter Ringkasan dibawa ke daftar dan hasil kode dibandingkan pembaca
  resmi. Executive→admin→executive, penolakan URL Simulasi untuk admin, serta
  hasil/detail tidak terbawa setelah login ulang lulus. Tidak ada panggilan model.
- Animasi dialog benar-benar memicu event `detail/start`. Regresi Ringkasan
  mencakup render/filter/drilldown. Tidak ada klaim peningkatan performa.

Kegagalan sinkronisasi skrip ditemukan saat mengganti DOM pada rerun: skrip
kini menunggu hash cakupan hasil berubah, sidebar role setelah login, serta
komit field tanggal dengan meninggalkan seluruh kontrol. Tidak ditambahkan
sleep/retry aplikasi atau perubahan kebijakan autentikasi. Server fixture sempat
tidak aktif; hanya fixture tersebut dimulai kembali, bukan server pengguna.

## Integritas dan cleanup

`integrity-after.json` dibandingkan dengan **baseline awal**
`integrity-before.json`, bukan baseline baru: fingerprint skema/isi seluruh
tabel bi_bmt cocok; 18 berkas terlindungi cocok, termasuk raw, model/ZIP,
konfigurasi pengguna, requirements dan launcher/dev.cmd. Baseline fixture
tambahan juga cocok. Tidak ada migrasi/load/publikasi produksi.

Tiga akun browser sintetis dinonaktifkan dan hash password dibersihkan; file
rahasia sementara dihapus. Pemeriksaan baca-saja memastikan akun pada 18
database unit-test milik tugas sudah nonaktif/tanpa hash. Database/bukti tidak
dihapus; akun demo tidak disentuh. Server tugas di port 57932 dihentikan setelah
kepemilikan proses dipastikan. Tidak ada commit/push atau perubahan staging.

## Peninjauan dan batas bukti

Jalankan `./dev` dari root PowerShell (penulisan Windows: `.\dev`), login sebagai
pimpinan, pilih **Pemantauan Pembiayaan → Lihat Detail → Simulasi pokok**.
Jika aplikasi yang sudah berjalan belum membaca kode baru, pengguna sendiri
dapat Ctrl+C lalu `.\dev` kembali; tugas ini tidak menghentikan server pengguna.

Screenshot sintetis final:

- [Daftar desktop](screenshots/monitoring-stage2/browser/final/list-1366.png)
- [Detail desktop](screenshots/monitoring-stage2/browser/final/detail-1440.png)
- [Detail 982 CSS px](screenshots/monitoring-stage2/browser/final/detail-982.png)
- [Hasil skenario](screenshots/monitoring-stage2/browser/final/simulation-result.png)

Browser produksi tidak diinspeksi; uji UI menggunakan data sintetis. Perubahan
publikasi/pencabutan role saat hitung dibuktikan pada tes layanan/AppTest, bukan
dengan mengubah publikasi/akun produksi. Audit kontras numerik menyeluruh dan
rekaman video baru tidak dilakukan pada tahap ini. Tidak ada pemetaan B/M atau
penerapan angsuran produksi yang diklaim selesai. Tahap berikutnya tidak dikerjakan.
