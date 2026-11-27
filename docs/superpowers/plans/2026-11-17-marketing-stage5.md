# Tahap kelima — Portofolio Marketing

Instruksi pengguna 17 November 2026 adalah spesifikasi yang sudah disetujui.
Kerjakan langsung pada implementasi yang ada; tidak commit/staging/worktree,
tidak menimpa perubahan lokal atau mengerjakan tahap berikutnya.

**Tujuan:** “Portofolio marketing mana yang membutuhkan dukungan pemantauan
lebih besar?” Dua grafik (gabungan unik Perlu Ditinjau dan rasio tunggakan /
outstanding), ringkasan marketing terpilih, dua tautan versi-terikat.

**Arsitektur:** pertahankan `get_concentration` legacy; pembaca read-only khusus
Marketing mengunci satu publikasi serta kamus/filter, menggunakan validasi
nominal/agregat yang sudah sah dari concentration_groups. Union dihitung per
ID fakta, bukan penjumlahan dua kelompok. UI marketing.py memakai kontrol
native dan penanda stage controller existing, tanpa controller/observer baru.
Guard sebelum/sesudah baca. Tidak ada perubahan query operasional Pemantauan.

- [x] Simpan baseline produksi/berkas/staging, fixture sintetis terpisah.
- [x] Tes RED/GREEN agregasi, nominal invalid/zero, identitas/union/unknown.
- [x] Pembaca read-only/guard: snapshot, filters, rekonsiliasi, pagination tujuan.
- [x] UI dua grafik + pemilih validasi state + dua aksi callback terbaru.
- [x] Tes database/akses, stale publication, regresi layanan Konsentrasi.
- [x] Browser launcher resmi: tiga viewport, filter/reset, nama sama/kosong,
  pilihan terbaru, dua drilldown, pagination/stale/isolasisesi, gerak/reduced.
- [x] Dokumentasi aktual, kompilasi, integritas baseline, cleanup milik tugas.

Indikator rasio tunggakan bukan NPF; nilai missing/invalid tidak menjadi nol,
penyebut nol “—”. Unknown kolektibilitas tetap konteks. Marketing ber-ID beda
tidak digabung karena nama sama; tanpa ID sah jangan mengirim cakupan Semua.
Tanggal unknown tetap statis jujur. Layout putih–teal existing, dua kolom bila
cukup ruang; tidak menambah tabel duplikatif/grafik/skor/target kinerja.

Berkas utama: src/services/marketing_groups.py, src/database/marketing_analysis.py,
guard tambahan src/auth/actions.py, pages/executive/marketing.py,
src/ui/executive/marketing.py, assets/css/marketing.css, tests/test_marketing_stage5.py,
scripts/marketing_stage5_fixture.py, scripts/check_marketing_stage5.py.
Empat halaman dan assets/js/motion.js tidak diubah. Gunakan hasil lama yang
masih relevan dan jalankan pemeriksaan yang terdampak saja.

Hasil: 11 tes tahap lima unik lulus (9 implementation, 1 callback-final,
1 invalid-final), regresi Marketing/Konsentrasi/presentasi/formatter yang
relevan lulus. Runner awal memuat pula kelas KPI/auth yang diimpor; tidak
menghitung pengulangan sebagai tes baru. AppTest switch_page ditangkap untuk
menguji payload/state callback; navigasi riil diperiksa browser resmi.
Browser.json meliputi tiga viewport, dua drilldown, sektor, pagination, nama
sama/kosong, empty/reset, pilihan invalid, stale publication, logout/account/
admin guard, gerak/reduced-motion. Perbaikan unavailable-scale terakhir tidak
mengubah nominal/aturan; zero-only.json melengkapi bukti browser sebelum perbaikan
tersebut dengan screenshot 1440/982. Native rerun sinkronisasi harness menunggu
siklus running → notRunning sebelum memeriksa nilai, tanpa delay di aplikasi.
Tidak ada audit model, migrasi atau perubahan animasi global.

Penutupan aktual: integrity-after.json menyatakan produksi, 82 berkas terlindungi
dan staging cocok dengan baseline awal; secret dihapus, tiga akun browser dan
akun tujuh DB unit retired. Server fixture port 18534 dihentikan hanya setelah
kepemilikannya diverifikasi; port tertutup. DB/bukti dan akun demo dipertahankan.
