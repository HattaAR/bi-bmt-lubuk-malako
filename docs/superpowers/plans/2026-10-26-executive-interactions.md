# Sidebar, logout dan interaksi pimpinan

Goal: perbaiki gejala screenshot dan ukur waktu sebelum/sesudah pada app.py asli,
bukan fixture pengganti. Batas: tanpa perubahan data/akun/publikasi produksi,
Excel, rumus KPI, desain halaman atau dependensi baru.

- [x] Baca aturan, referensi/sidebar, kode auth/navigasi/CSS, dan skill debugging,
  Streamlit, UI/UX serta verifikasi.
- [x] Baseline browser n=5 tindakan pada DB baru 427 kontrak sintetis; profil
  koneksi/query/auth/render/aset dan rekam transisi. Kode aplikasi belum berubah.
- [x] Tes RED lalu optimasi kecil berdasarkan profil: aset publik ber-key versi,
  bootstrap CSS sebelum sidebar, logo intrinsik, heading kelompok milik komponen,
  state halaman aktif resmi, logout tanpa sidebar. Evaluasi biaya TLS PREFERRED
  tanpa mengubah mode/validasi atau menggunakan koneksi bersama.
- [x] Bandingkan kebijakan TLS dengan driver, auth/guard/revokasi, snapshot/filter,
  pemuatan aset berubah, dan publikasi berubah di DB pengujian saja.
- [x] Pengukuran AFTER dengan kondisi sama; tes seluruh navigasi/sisi layar,
  logout/login dan transisi berurutan pada 1366Ã—768,1440Ã—900,982Ã—776 DPR1,25.
- [x] Kompilasi, dokumentasi/tabel waktu, fingerprint DB/Excel akhir dan bersihkan
  rahasia/server uji. Laporkan hasil yang belum bisa dibuktikan.

Tidak melakukan cache autentikasi, role, password atau koneksi. Cache keuangan
tidak ditambahkan bila profil tidak membuktikan kebutuhan; pembaca versi tetap
fresh. Fragment hanya bila memberi manfaat tanpa mengurangi guard/snapshot.

Bukti akhir: docs/EXECUTIVE_INTERACTIONS.md; baseline before-valid dan hasil
after-final. 61 regresi + 3 tes terarah lulus; 27 layout browser, perubahan
publikasi tes, revokasi, refresh/login dan kompilasi terverifikasi.
Batas tersisa: isi utama masih kosong singkat selama navigasi native;
sidebar/logo dan geometri stabil. Tidak mengklaim transisi tanpa jeda.


Audit lanjutan (tanpa mengulang 61 tes/browser yang tidak berubah):
- [x] Evaluasi API fragment, spinner/skeleton dan urutan data sebelum header;
  jeda kosong masih ada, batas refactor didokumentasikan, UI tidak diubah lagi.
- [x] Koreksi versi driver aktual 1.2.3; batasi optimasi default pada versi ini.
  Tambahkan DB_SSL_CA untuk TLS wajib dengan validasi sertifikat/hostname.
  Lima tes handshake/factory/driver + dua kompatibilitas TLS lulus.
- [x] Import profiler tanpa efek instrumentasi, gate database penuh dan target
  aktual; dua tes isolasi lulus. Pisahkan nama file kredensial interaksi.
- [x] Dua koneksi DB tes baca-saja baru, kompilasi, fingerprint produksi dan
  tujuh Excel identik; tidak ada file password browser sementara.
- [ ] Aktivasi verifikasi identitas TLS MySQL lokal: operator menyediakan CA
  tepercaya dan sertifikat yang cocok dengan DB_HOST. Default lokal tetap
  PREFERRED; tidak mengklaim sertifikat produksi telah diverifikasi.

Bukti tambahan: docs/screenshots/interaction-performance/after-final/resume-verification.json.
