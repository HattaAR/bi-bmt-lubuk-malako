"""Documented BI definitions and K-Means segmentation guide."""
from src.services.segmentation import METHOD_INFO

# Textual definitions of implemented services; no second implementation of KPI math.
DEFINITIONS = (
    ('Kontrak aktif', 'Jumlah kontrak pembiayaan dalam satu publikasi dan filter terpilih.', 'Satu rekening per versi aktif; bukan jumlah transaksi atau nasabah unik.'),
    ('Sisa pokok', 'Total sisa pokok pembiayaan dalam laporan dan filter terpilih.', 'Saldo pokok dalam cakupan yang sama; tidak dijumlahkan lintas posisi.'),
    ('Tunggakan pokok', 'Total tunggakan_pokok; jumlah kontrak menunggak menghitung nilai > 0.', 'Bagian dari sisa pokok, tidak ditambahkan lagi. Kontrak menunggak berbeda dari kontrak KL/D/M.'),
    ('Kolektibilitas', 'Kategori sumber L, KL, D, M; nilai lain masuk Tidak dikenali.', 'Tidak dihitung ulang dari hari terhadap tanggal komputer dan tidak diubah oleh pengelompokan segmen.'),
    ('NPF', 'Sisa pokok KL+D+M ÷ total sisa pokok cakupan × 100%.', 'Versi/filter sama. Penyebut marketing adalah sisa pokok marketing itu; gabungan dari total nominal. Penyebut nol/kategori tak dikenal → tidak tersedia.'),
    ('Kontrak menunggak', 'Jumlah kontrak dengan tunggakan pokok > 0 dalam publikasi dan filter yang sama.', 'Dapat beririsan dengan KL/D/M; kedua jumlah tidak dijumlahkan sebagai kontrak unik.'),
    ('Kontrak KL/D/M', 'Jumlah kontrak berkategori sumber KL, D, atau M dalam cakupan filter.', 'Berbeda dari kontrak menunggak. Sisa pokok kelompok ini, bukan tunggakan, menjadi pembilang NPF.'),
    ('Profil tunggakan (K-Means)', 'Pengelompokan kontrak Perlu Ditinjau dengan K-Means (k=3, MinMaxScaler) memakai sisa pokok, tunggakan pokok, dan porsi tunggakan menjadi Tunggakan besar, Tunggakan kecil–menengah, dan Tunggakan sebagian.', 'Hanya mencakup kontrak Perlu Ditinjau dengan saldo valid pada tanggal laporan. Alat bantu prioritas peninjauan, bukan keputusan otomatis atau penetapan kolektibilitas.'),
    ('Tingkat keterlambatan historis', 'Record selesai setelah jatuh tempo tercatat ÷ record selesai bertanggal valid dalam cakupan × 100%.', 'Selesai = tgl_akhir_trans pada SQLRESULT. Hitungan record, bukan jumlah kontrak unik; baris identik tidak dibuang otomatis. Tanggal kosong/anomali dikecualikan dan dilaporkan, bukan dianggap tepat waktu.'),
    ('Porsi sisa pokok', 'Sisa pokok kelompok ÷ total sisa pokok dalam cakupan × 100%.', 'Ukuran konsentrasi nominal, bukan penilaian risiko atau kinerja marketing. Penyebut nol → tidak tersedia.'),
    ('Simulasi pokok', 'Sisa pokok ÷ jumlah bulan pilihan; reguler dibulatkan turun ke Rp0,01 dan sisa pada pembayaran terakhir.', 'Tanggal input adalah pembayaran pertama. Total pokok tepat; tidak mencakup margin, biaya, atau perubahan akad.'),
)

ANALYSES = (
    ('Kondisi aktif', 'KPI, kolektibilitas, NPF, jatuh tempo, konsentrasi, dan portofolio marketing pada publikasi/filter yang sama.', 'Bukan prediksi atau penetapan kesehatan seluruh lembaga.'),
    ('Pemantauan & profil tunggakan', 'Perlu Ditinjau = tunggakan pokok > 0 ATAU kategori KL/D/M; satu kontrak tampil sekali. Kontrak layak dalam daftar pantau dikelompokkan K-Means ke 3 profil tunggakan.', 'Pembiayaan Lancar dapat muncul jika memiliki tunggakan pokok. Hitungan menunggak dan KL/D/M dapat beririsan, sehingga tidak dijumlahkan. Profil tunggakan membantu prioritas peninjauan, bukan keputusan otomatis.'),
    ('Evaluasi pembiayaan selesai', 'Analisis deskriptif historis penyelesaian kontrak selesai dibandingkan jatuh tempo tercatat pada tanggal valid.', 'Murni deskriptif historis; tidak memprediksi atau memberi skor kontrak aktif, dan bukan tren sisa pokok atau NPF portofolio aktif.'),
    ('Simulasi jadwal', 'Pembagian sisa pokok bulanan; jadwal merupakan skenario pengguna pada detail pembiayaan.', 'Bukan pembayaran aktual, angsuran total, atau perubahan akad.'),
    ('Tren antarposisi', 'Memerlukan minimal dua tanggal posisi berbeda terkonfirmasi serta cakupan/definisi sebanding.', 'Unggah, publikasi ulang, dan koreksi tidak otomatis membentuk periode baru.'),
)


def segmentation_metadata():
    """Describe the active K-Means segmentation in Pemantauan Pembiayaan."""
    return {
        'title': 'Segmentasi Profil Tunggakan (K-Means)',
        'badge': 'BI tetap fokus utama',
        'summary': 'Pengelompokan otomatis kontrak pada daftar Perlu Ditinjau ke tiga profil tunggakan untuk membantu prioritas peninjauan.',
        'limit': 'Profil tunggakan menggambarkan kondisi saldo pada tanggal laporan. Pengelompokan ini tidak menentukan kolektibilitas, tidak mengubah alasan masuk Perlu Ditinjau, dan bukan keputusan penagihan atau restrukturisasi otomatis.',
        'details': (
            ('Metode', METHOD_INFO['algorithm']),
            ('Normalisasi', METHOD_INFO['scaler']),
            ('Fitur input', ', '.join(METHOD_INFO['features']) + '.'),
            ('Cakupan data', 'Hanya kontrak aktif dalam daftar Perlu Ditinjau dengan sisa pokok > 0 dan 0 ≤ tunggakan pokok ≤ sisa pokok. Kontrak di luar daftar pantau tidak diberi segmen.'),
            ('Tiga profil segmen', 'Tunggakan besar (porsi tinggi, nominal terbesar), Tunggakan kecil–menengah (porsi tinggi, nominal menengah–kecil), dan Tunggakan sebagian (porsi lebih rendah).'),
            ('Keterbatasan', 'Nomor rekening bukan fitur. Jika kontrak valid kurang dari 3 atau seluruh fitur seragam, segmentasi tidak ditampilkan sementara daftar pemantauan dan KPI utama tetap berjalan normal.'),
        ),
    }


def public_documentation():
    """Leader-facing download: no repository paths or internal implementation names."""
    meta = segmentation_metadata()
    lines = [
        '# Panduan BI BMT Lubuk Malako',
        '',
        'BI membantu pemeriksaan dan keputusan pimpinan; tidak menetapkan keputusan otomatis.',
        '',
        '## Membaca analisis',
    ]
    for name, meaning, limit in ANALYSES:
        lines.extend(['', f'### {name}', meaning, limit])
    lines.extend(['', '## Definisi indikator'])
    for name, formula, limit in DEFINITIONS:
        lines.extend(['', f'### {name}', formula, limit])
    lines.extend([
        '',
        '## Segmentasi profil tunggakan (K-Means)',
        meta['summary'],
        meta['limit'],
    ])
    for label, detail in meta['details']:
        lines.append(f'- {label}: {detail}')
    lines.extend([
        '',
        '## Data, tanggal, dan batasan',
        'Aktif: 1.XLS; historis selesai: SQLRESULT.XLS; kamus marketing/sektor: SQLRESULT1.XLS. Peran sumber terpisah.',
        'Dashboard membaca satu publikasi aktif. Validasi dan pemuatan kandidat tidak otomatis menerbitkan data.',
        'Tanggal posisi yang belum dikonfirmasi tidak diganti tanggal ekspor, unggah, publikasi, transaksi, atau hari ini.',
        'Anomali tanggal tetap dicatat; saldo valid tetap masuk KPI nominal, tetapi analisis tanggal terkait tetap dibatasi.',
        'Halaman Evaluasi Pembiayaan Selesai menyajikan analisis deskriptif historis murni dari data pembiayaan selesai dan tidak memberikan skor atau prediksi pada kontrak aktif.',
        'NPF tidak menyatakan kesehatan seluruh lembaga. Besarnya portofolio bukan penilaian kinerja pegawai.',
    ])
    return '\n'.join(lines) + '\n'


def filter_definitions(query=''):
    query = query.strip().casefold()
    return [row for row in DEFINITIONS if query in ' '.join(row).casefold()]
