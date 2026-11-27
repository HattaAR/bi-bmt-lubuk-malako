# Admin Riwayat Unggahan — putih–teal

Lingkup terbatas pada presentasi riwayat existing. Referensi desain UI:
references/admin/riwayat_unggahan_admin/{screen.png,code.html}; gaya mengikuti
Unggah & Validasi terbaru. Pertahankan key, URL, guard, snapshot, read-only,
grain satu versi dan lazy detail. Tidak menambah operasi/fitur bisnis.

- [x] Baca kode, layanan, referensi dan pengujian terkait.
- [x] Baseline integritas, fixture/database/port terpisah.
- [x] Ekstrak shell Admin bersama tanpa mengubah tampilan Upload; rapikan
  toolbar, sumber dashboard, ringkasan, tabel/pagination dan modal.
- [x] Tes repository/guard dan UI terarah, regresi Upload yang terdampak.
- [x] Browser app.py asli pada 1366×768,1440×900,982×776 DPR1,25: fungsi,
  detail/state, keyboard/kontras, sidebar/overflow, isolasi dan logout.
- [x] Screenshot daftar/detail/kosong, dokumentasi, integritas dan cleanup.

Dataset/akun sintetis saja; tidak membaca ulang Excel saat interaksi.
Berhenti untuk tinjauan pengguna; tidak melanjutkan model/historis/tren.

## Bukti akhir

- `docs/screenshots/admin-history-redesign/tests.json`: 15/15 tes awal; satu
  tes nominal tersimpan ditambahkan (16 unik). `tests-final-ui.json`: 3/3
  pemeriksaan terdampak perubahan detail (termasuk dua AppTest yang diulang).
- `final/browser.json`: filter/kombinasi/reset, sort/pagination, ringkasan,
  detail lazy/unknown, state tutup, sidebar, guard/navigasi dan isolasi.
- `final/visual-final.json`: screenshot daftar dari kode header terbaru pada
  tiga viewport, tanpa overflow; font Inter aktual dikonfirmasi.
- `final/detail-final.json`: modal native medium 750 px, sumber dan nominal
  rekonsiliasi tersimpan cocok, tidak membuka Excel, tutup/state dan
  reduced-motion pada tiga viewport. Screenshot bagian atas/bawah modal final
  memakai suffix `-final`; screenshot sebelum perapian bukan bukti final.
- `final/edges-final.json`: double-click menghasilkan satu modal, Escape
  mempertahankan urutan/page; Upload/sidebar ketiga viewport dan isolasi
  logout/login executive lulus setelah koreksi header.
- Kontras: 151 sampel daftar minimum 4,9798:1 dan 31 modal minimum 5,9941:1;
  fokus teal 2 px dan scroll tabel menggunakan keyboard diperiksa.
- Inspeksi visual menemukan dua lapisan saat max-width hanya diterapkan ke
  SECTION dialog. Diganti API `st.dialog(width='medium')`; styling ditempatkan
  pada satu permukaan native. Header transparan terbukti menutup tombol kanan
  melalui hit-test; pointer kosong dilewatkan, tombol sidebar tetap aktif.
- `integrity-after.json`: produksi/raw/protected lain sama; hanya empat file
  presentasi existing berubah dan satu shell CSS ditambahkan. `.gitignore`
  tetap; utilitas/tes sumber dipelihara di scripts/tests dan tidak diabaikan.
- Pemilik port 8548 diverifikasi melalui command/PID; hanya fixture tugas
  dihentikan melalui marker. Akun nonaktif, secret dihapus, riwayat DB tes
  dipertahankan. Tidak menghentikan server pengguna atau commit/push.

Keterbatasan: pengujian headless sintetis, bukan UAT BMT. Modal panjang memakai
scroll native, tabel lebar memakai scroll internal. Tidak menambah operasi
hapus/rollback/unduh/publikasi ulang atau riwayat gagal yang tidak tersimpan.
