# Pemantauan Pembiayaan — tahap kedua

Instruksi pengguna 15 November menjadi spesifikasi yang diotorisasi. Pertanyaan:
“Pembiayaan mana yang perlu ditindaklanjuti, dan apa alasannya?”

- [x] Audit baca-saja angsuran/periodisasi sumber dan skema; catat baseline.
- [x] Tes dahulu: angsuran nullable, sumber asli, migrasi/ETL opsional, idempotensi.
- [x] Pembaca DB resmi kompatibel tanpa migrasi; tidak ada backfill produksi.
- [x] Detail terjaga, tooltip, tanpa inferensi; simulasi dari mesin existing.
- [x] Skenario eksplisit bulanan, state terikat record/publikasi/sesi, invalidasi.
- [x] Rename menu/judul; alias Simulasi ber-guard, tanpa menu terpisah.
- [x] Tes terarah dan browser launcher resmi pada tiga viewport sintetis.
- [x] Dokumentasi, integritas, cleanup; berhenti tahap kedua.

Rancangan terbatas: list dan aturan OR tidak berubah. Tambahan angsuran berupa
atribut opsional fakta, bukan jadwal pembayaran atau indikator umur tunggakan.
Skema opsional diperiksa oleh pembaca; database lama tetap dapat dibaca.
Simulasi dalam expander detail memakai pembagian pokok bulanan existing,
bukan menerjemahkan kode periode akad. Tidak ada perubahan dependensi,
launcher, dev.cmd, staging, model, raw, atau penulisan produksi.

Hasil aktual dan batas bukti: [MONITORING_STAGE2.md](../../MONITORING_STAGE2.md).
Tidak ada migrasi/backfill produksi; angsuran versi lama tetap `—`.
Kode B/M tidak dipetakan berdasarkan dugaan. Seluruh hasil browser final,
kegagalan skrip yang diselesaikan, log tes pengganti, integritas baseline awal
dan cleanup dicatat dalam laporan tersebut; pengulangan tidak dihitung sebagai
kasus unik tambahan. Tidak dilanjutkan ke tahap sidebar berikutnya.
