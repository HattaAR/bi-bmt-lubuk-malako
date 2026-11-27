# Kualitas Portofolio — redesign 29 Oktober 2026

**Keputusan terbaru, 13 November 2026:** isinya digabung ke
[Ringkasan Portofolio](PORTFOLIO_SUMMARY.md). Menu terpisah dihapus dan URL
`/kualitas-portofolio` menjadi alias ber-guard ke halaman `/pimpinan`.
Donut/tabel di uraian berikut adalah riwayat desain, bukan komponen aktif.

Lingkup: `/kualitas-portofolio` saja. Referensi desain UI utama mengikuti
Beranda terbaru (`references/pimpinan/beranda_redesign_20261029/screen.png`):
Inter lokal, sidebar abu-abu 224 px, putih–teal, kontrol ringkas dan border tipis.
Pasangan gambar/HTML Kualitas lama di
`references/pimpinan/kualitas_portofolio_bi_bmt_lubuk_malako_refined_interactive/`
tetap menjadi konteks; instruksi donut dan batang tunggakan terbaru menggantikan
dua batang komposisi lama. Tidak menambahkan tren, gauge atau label sehat/aman.

## Informasi dan sumber

| Kebutuhan keputusan | Informasi | Penyajian/tindakan |
|---|---|---|
| Memahami porsi KL/D/M | NPF, outstanding KL+D+M dan total outstanding | Angka fokus serta pembilang/penyebut |
| Membandingkan komposisi jumlah dengan nominal | Porsi kontrak/outstanding per kolektibilitas | Donut, total metrik, legenda nilai tepat dan persentase |
| Melihat pokok tertunggak | Agregat tunggakan tiap kolektibilitas | Batang horizontal dari nol; label dan tooltip nominal |
| Membaca nilai lengkap dan melanjutkan pemeriksaan | Jumlah, kedua porsi, outstanding, tunggakan | Tabel; tautan native ke Pemantauan |

Pemetaan kebutuhan keputusan mengikuti `HOME_REDESIGN.md`; sumber DOCX telah
dikonfirmasi pengguna sebagai pengiriman ulang dari `Tabel Keputusan.docx`.
Tidak mengubah definisi bisnis atau memindahkan fungsi halaman lain.

Halaman melakukan guard executive dan satu `read_executive_kpis(include_context=True)`
per pemuatan. Pointer `current_publications`, kamus, filter marketing AND sektor,
agregat dan konteks berasal dari satu transaksi READ ONLY / REPEATABLE READ.
Agregat tunggakan per kategori **sudah tersedia**, tidak ada query layanan baru.
Rumus dan presisi Decimal mengikuti [kpi_definitions.md](kpi_definitions.md).
Kontrak menunggak dan kontrak KL/D/M ditampilkan sebagai ukuran terpisah.

Nol tidak mendapat irisan buatan; kategori nol tetap terbaca di legenda/tabel.
Total outstanding nol dan filter kosong memiliki alasan, bukan NPF 0% palsu.
UNKNOWN mendapat kategori abu-abu dan membuat NPF belum lengkap. Persentase
memakai hasil layanan; pembulatan tampilan bisa menyebabkan jumlah tampilan
sedikit berbeda dari 100%. Tunggakan tidak ditambahkan kembali ke outstanding.
Tanggal posisi unknown tetap dinyatakan di header.

## Presentasi dan gerak

`portfolio_quality.py` menyusun presentasi dari snapshot, bukan SQL/rumus NPF.
Tabel menampilkan rupiah lengkap; header/label grafik menyingkat nominal dan
tooltip menyimpan nilai tepat. Sorotan klik/fokus hanya atribut DOM lokal:
tidak mengubah cakupan filter, penyebut, query, maupun jumlah KPI.

Sanitizer HTML Streamlit 1.66.1 menghapus SVG inline. Skrip lokal membentuk
elemen SVG yang tetap dari metadata yang di-escape, dengan whitelist atribut
dan warna; tanpa innerHTML, konten executable dari sumber, atau library baru.
Irisan kecil dapat dipilih melalui tombol legenda; SVG juga mendukung keyboard.

Controller CCv2 tunggal `assets/js/motion.js` diperluas melalui opt-in `quality`:
NPF menghitung, donut memakai reveal sudut pada proporsi akhir, batang tumbuh
dari nol. Data sekitar 760 ms; panel 300 ms; stagger ringan dibatasi.
Scope donut memuat metrik; scope NPF/tunggakan tidak. Pergantian metrik hanya
memulai donut/counter total baru, tanpa interpolasi kontrak menjadi rupiah.
Memilih metrik yang sudah aktif mempertahankan pilihan dan tidak mengulang
animasi. Hover, sorotan, dan rerun pencarian menu tidak memulai animasi data.
Klik cepat membatalkan pekerjaan lama; reduced-motion langsung memakai final.
Pembaca layar memperoleh nilai final. Kontrol tidak menunggu animasi.

Shell CSS Beranda diekstrak ke `executive_modern_shell.css`, diaktifkan hanya
oleh marker Beranda/Kualitas. Geometri Beranda 1440 sebelum/sesudah identik;
regresi grid 1366/1440/982 juga lulus. Login, admin dan halaman lain tidak
mengaktifkan shell baru. Pada ruang konten <=900 px panel utama disusun ke
bawah; tabel dapat bergulir di wadahnya tanpa overflow halaman.

## Verifikasi dan bukti

Bukti berada di `docs/screenshots/quality-redesign/` (data sintetis):

- `browser-final.json`: alur app.py asli, login nyata sintetis, tiga viewport,
  kesamaan layanan–grafik–tabel, filter/kombinasi/reset, tooltip, sorotan,
  klik metrik cepat, kosong/nol, reduced-motion, logout dan regresi controller.
- `visual-final.json`: Inter aktual dari Chrome platform-fonts, 66 sampel
  kontras (minimum 5,40:1), rerun tanpa animasi ulang, publikasi UNKNOWN baru,
  geometri Beranda pada tiga viewport.
- `post-final.json`: callback pilihan wajib, keyboard SVG, filter cepat.
- `tests.log`: 38 tes integrasi/regresi terarah lulus pada database khusus.
  Setelah perubahan rendering: `tests-final.log`, 11 tes lulus. Satu tes
  tambahan callback metrik dan tiga tes presentasi juga lulus (4 tes terakhir).
  Peringatan default/session-state direproduksi lalu diperbaiki; satu tes native
  AppTest tambahan (`metric-state-final.log`) memeriksa pilihan/clear kedua
  metrik, konsistensi KPI dan tidak adanya peringatan tersebut.
  Sebagian tes adalah pemeriksaan ulang terdampak, bukan jumlah tes unik.
- `quality-1366/1440/982-top.png`, `*-table.png`, `*-full.png`: screenshot.
  Full-page mempertahankan lebar/DPR, memperpanjang tinggi viewport sesudah
  pemeriksaan ukuran asli; bukan screenshot viewport 768/900/776 px itu sendiri.
- `quality-motion.gif`: rekaman **tersampel**, 1440×900, bukan video real-time
  atau 60 fps. Interval capture dipertahankan, termasuk jeda antartindakan.
  `recording.json` dan `gif-browser.json` mencatat encode/pemutaran di Chrome.

Review browser terakhir memakai fixture **baru** port 8539, tanpa mengaktifkan
kembali akun fixture lama: `quality-review/post-final.json` membuktikan state
widget, keyboard SVG, hasil filter cepat dan kontras label saat sorotan.
Hanya bentuk grafik yang diredupkan; teks legenda/batang mempertahankan
opacity 1. `quality-review/highlight-final.png` menyimpan keadaan tersebut.
GIF kembali berhasil dibuka/diputar di Chrome. Kedua fixture telah dibersihkan:
akun sesi browser nonaktif, rahasia sementara dihapus dan port uji tertutup.
`integrity-after.json`/`completion.json` pada kedua folder bernilai true;
fingerprint bi_bmt, Excel raw, dev.cmd serta sumber terlindungi identik baseline.
Kontrak source-before memastikan hanya empat berkas halaman/presentasi yang
berubah: quality.py, portfolio_quality.py, layout.py dan loader CSS home.py.

Pengukuran alur rekaman dipisahkan dari animasi di `recording-flow.json`.
Ini satu run sintetis dengan overhead capture, **bukan** benchmark peningkatan
kecepatan atau representasi sesi pengguna. Tabel di bawah diisi dari run itu:

| Tindakan | Scope baru + proses selesai, sampel | Seluruh animasi selesai, sampel sejak klik |
|---|---:|---:|
| Masuk Kualitas | 430 ms | 1.292 ms |
| Ganti metrik | 323 ms | 1.221 ms |
| Filter marketing | 445 ms | 1.229 ms |
| Reset | 341 ms | 1.267 ms |

Sampel siap mensyaratkan scope DOM baru, tanpa stale, dan proses notRunning;
bukan pengukuran paint seluruh tabel di bawah viewport. Klik metrik/filter
ketika animasi masih aktif diuji terpisah dan hasil terakhir sesuai layanan.
Rekaman final memiliki 34 frame selama 10,868 detik; jeda antar-capture membuat
GIF kurang mulus daripada animasi browser sebenarnya. Ini bukan video 60 fps.

Jalankan `.\dev` dari root proyek di PowerShell, lalu
login executive dan buka Kualitas Portofolio. Dalam mode runtime, restart
server milik pengguna diperlukan agar perubahan Python/controller dimuat;
implementasi tidak menghentikan server pengguna atau mengubah `dev.cmd`.

Harness dipelihara di `scripts/quality_redesign_fixture.py` dan
`scripts/check_quality_redesign.py`; fixture menolak overwrite dan hanya
menulis database `bi_bmt_test_*`. Tidak membaca Excel saat interaksi UI.
Fingerprint produksi/raw/berkas terlindungi dan cleanup dicatat pada
`integrity-after.json`. Tidak ada publikasi produksi, training atau commit.
