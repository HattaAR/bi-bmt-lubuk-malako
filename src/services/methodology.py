"""Documented BI definitions and evidence availability, never a model loader."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
ALGORITHMS=('Decision Tree','Random Forest','XGBoost','LightGBM','SVM')
METRICS=('accuracy','precision','recall','f1','roc_auc')
EVALUATIONS={
    'OOF Training':'OOF: setiap prediksi training dibuat oleh model yang dilatih tanpa bagian data tersebut. OOF yang berulang kali dipakai untuk seleksi bukan evaluasi independen.',
    'Data Uji':'Data uji dipisahkan dari pemilihan fitur, parameter dan threshold. Jika berulang kali diperiksa untuk keputusan pengembangan, hasilnya perlu dilaporkan sebagai eksploratif.',
    'Uji Temporal':'Uji temporal memisahkan data menurut urutan waktu. Hasilnya dilaporkan terpisah dari OOF dan data uji acak; prosedur aktual memerlukan bukti eksperimen.',
}
# Textual definitions of implemented services; no second implementation of KPI math.
DEFINITIONS=(
    ('Kontrak aktif','Jumlah kontrak pembiayaan dalam satu publikasi dan filter terpilih.','Satu rekening per versi aktif; bukan jumlah transaksi atau nasabah unik.'),
    ('Outstanding pokok','Total sisa pokok pembiayaan dalam laporan dan filter terpilih.','Saldo pokok dalam cakupan yang sama; tidak dijumlahkan lintas posisi.'),
    ('Tunggakan pokok','Total tunggakan_pokok; jumlah kontrak menunggak menghitung nilai > 0.','Bagian dari outstanding, tidak ditambahkan lagi. Kontrak menunggak berbeda dari kontrak KL/D/M.'),
    ('Kolektibilitas','Kategori sumber L, KL, D, M; nilai lain masuk Tidak dikenali.','Tidak dihitung ulang dari hari terhadap tanggal komputer. Skor model tidak mengubah kategori.'),
    ('NPF','Outstanding KL+D+M ÷ total outstanding cakupan × 100%.','Versi/filter sama. Penyebut marketing adalah outstanding marketing itu; gabungan dari total nominal. Penyebut nol/kategori tak dikenal → tidak tersedia.'),
    ('Tingkat keterlambatan historis','Record selesai setelah jatuh tempo awal ÷ record selesai bertanggal valid dalam cakupan × 100%.','Selesai = tgl_akhir_trans pada SQLRESULT. Hitungan record, bukan jumlah kontrak unik; baris identik tidak dibuang otomatis. Tanggal kosong/anomali dikecualikan dan dilaporkan, bukan dianggap tepat waktu.'),
    ('Porsi outstanding','Outstanding kelompok ÷ total outstanding dalam cakupan × 100%.','Ukuran konsentrasi nominal, bukan penilaian risiko atau kinerja marketing. Penyebut nol → tidak tersedia.'),
    ('Kontrak menunggak','Jumlah kontrak dengan tunggakan pokok > 0 dalam publikasi dan filter yang sama.','Dapat beririsan dengan KL/D/M; kedua jumlah tidak dijumlahkan sebagai kontrak unik.'),
    ('Kontrak KL/D/M','Jumlah kontrak berkategori sumber KL, D, atau M dalam cakupan filter.','Berbeda dari kontrak menunggak. Outstanding kelompok ini, bukan tunggakan, menjadi pembilang NPF.'),
    ('Simulasi pokok','Outstanding pokok ÷ jumlah bulan pilihan; reguler dibulatkan turun ke Rp0,01 dan sisa pada pembayaran terakhir.','Tanggal input adalah pembayaran pertama. Total pokok tepat; tidak mencakup margin, biaya, atau perubahan akad.'),
)

ANALYSES=(
    ('Kondisi aktif','KPI, kolektibilitas, NPF, konsentrasi dan marketing pada publikasi/filter yang sama.','Bukan prediksi atau penetapan kesehatan lembaga.'),
    ('Pemantauan','Perlu Ditinjau = tunggakan pokok > 0 ATAU kategori KL/D/M; satu kontrak tampil sekali.','Pembiayaan Lancar dapat muncul jika memiliki tunggakan pokok. Daftar tidak ditentukan oleh skor model; hitungan menunggak dan KL/D/M dapat beririsan, sehingga tidak dijumlahkan.'),
    ('Historis selesai','Penyelesaian kontrak dibandingkan dengan jatuh tempo awal; hanya tanggal valid.','Bukan tren outstanding atau NPF portofolio aktif.'),
    ('Simulasi jadwal','Pembagian outstanding pokok bulanan; jadwal merupakan skenario pengguna.','Bukan pembayaran aktual, angsuran total, atau perubahan akad.'),
    ('Tren antarposisi','Memerlukan tanggal posisi berbeda terkonfirmasi serta cakupan/definisi sebanding.','Unggah, publikasi ulang dan koreksi tidak otomatis membentuk periode baru.'),
)


def public_documentation():
    """Leader-facing download: no repository paths or unreviewed artifact names."""
    lines=['# Panduan BI BMT Lubuk Malako','',
        'BI membantu pemeriksaan dan keputusan pimpinan; tidak menetapkan keputusan otomatis.','',
        '## Membaca analisis']
    for name,meaning,limit in ANALYSES:lines.extend(['',f'### {name}',meaning,limit])
    lines.extend(['','## Definisi indikator'])
    for name,formula,limit in DEFINITIONS:lines.extend(['',f'### {name}',formula,limit])
    lines.extend(['','## Data dan tanggal',
        'Aktif: 1.XLS; historis selesai: SQLRESULT.XLS; kamus marketing/sektor: SQLRESULT1.XLS. Peran sumber terpisah.',
        'Dashboard membaca satu publikasi aktif. Validasi dan pemuatan kandidat tidak otomatis menerbitkan data.',
        'Tanggal posisi yang belum dikonfirmasi tidak diganti tanggal ekspor, unggah, publikasi, transaksi, atau hari ini.',
        'Anomali tanggal tetap dicatat; saldo valid tetap masuk KPI nominal, tetapi tanggal analitik/input model terkait dapat tidak layak.',
        '','## Model dan evaluasi',
        'Evaluasi historis LightGBM enam fitur telah diverifikasi. Integrasi skor hanya berjalan pada detail pembiayaan bila diaktifkan eksplisit dalam konfigurasi yang ditinjau.',
        'Algoritma penelitian yang direncanakan: '+', '.join(ALGORITHMS)+'. Daftar ini bukan bukti pelatihan atau pemilihan pemenang.',
        'Target proyek: kelas 1 = penyelesaian setelah jatuh tempo awal; kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal. Bukan kolektibilitas atau keterlambatan angsuran bulanan. Tanggal kosong/anomali tidak dianggap tepat waktu.',
        'Skor model untuk keterlambatan penyelesaian: angka desimal 0–1 yang belum dikalibrasi, bukan label kelas atau persentase peluang terlambat yang sudah tervalidasi. Skor tidak menentukan status Lancar/Macet maupun alasan masuk Perlu Ditinjau. Tidak ada training atau aktivasi skor dari halaman ini.',
        'NPF tidak menyatakan kesehatan seluruh lembaga. Besarnya portofolio bukan penilaian kinerja pegawai.'])
    return '\n'.join(lines)+'\n'


def inspect_evidence(root=ROOT):
    """Inventory names only, even for new/untrusted files. Never execute or load.

    A future verified experiment registry is a separate feature; discovering a
    filename is not verification and cannot enable metrics or scoring.
    """
    root=Path(root).resolve();files=[]
    for directory in ('notebooks','models'):
        folder=root/directory
        if not folder.is_dir() or folder.is_symlink():continue
        for path in sorted(folder.rglob('*')):
            if not path.is_file() or path.is_symlink() or path.name.lower() in {'readme.md','.gitkeep'}:continue
            if '__pycache__' in path.parts or any(p.startswith('.') for p in path.relative_to(folder).parts):continue
            if not path.resolve().is_relative_to(root):continue
            files.append(path.relative_to(root).as_posix())
    result=dict(status='unverified' if files else 'not_found',files=files,
                selected_model=None,model_version=None,trained_at=None,features=None,
                preprocessing=None,threshold=None,calibration_status='unverified',scoring_enabled=False)
    from src.services.model_evaluation import verified_evaluation
    from src.services.model_ui import enabled
    verified=verified_evaluation(root)
    if verified:
        result.update(status='verified',selected_model=verified['model'],model_version=verified['model_sha256'],
                      features=verified['features'],preprocessing=verified['preprocessing'],
                      evaluation=verified,scoring_enabled=enabled())
    return result


def evaluation_rows(evidence,mode):
    if mode not in EVALUATIONS:raise ValueError('Jenis evaluasi tidak dikenali.')
    rows=[dict(algorithm=name,**dict.fromkeys(METRICS)) for name in ALGORITHMS]
    if evidence.get('status')=='verified' and mode=='Data Uji':
        metrics=evidence['evaluation']['metrics']
        next(r for r in rows if r['algorithm']=='LightGBM').update(
            zip(METRICS,(metrics[n] for n in ('Accuracy','Precision','Recall','F1','ROC_AUC'))))
    return rows


def filter_definitions(query=''):
    query=query.strip().casefold()
    return [row for row in DEFINITIONS if query in ' '.join(row).casefold()]
