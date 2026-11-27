"""Prespecified held-out ranking exploration; no inference, DB, raw Excel or UI."""
import argparse,hashlib,json,math,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
COVERAGES=(5,10,20)
# Bind to the ZIP already independently verified, not a new self-signed manifest.
VERIFIED_ZIP_SHA256='b9364ad7451b20ed6fc896f549a626aa89280a73fa5d2616a1aa8cdc87a71ac7'
OUT=ROOT/'docs/analysis/lightgbm-ranking-first'
PRIVATE=ROOT/'docs/screenshots/model-ranking-exploration'

def analyze(labels,scores):
    labels=list(labels);scores=list(scores);n=len(labels)
    if not n or len(scores)!=n:raise ValueError('Empty or misaligned ranking inputs')
    if any(type(v) is not int or v not in (0,1) for v in labels):raise ValueError('Binary integer labels required')
    if any(type(s) not in (float,int) or not math.isfinite(s) or not 0<=s<=1 for s in scores):raise ValueError('Invalid class-1 score')
    # Position, never session index or labels, is the sole tie-break.
    order=sorted(range(n),key=lambda i:(-scores[i],i))
    prefix=[0]
    for i in order:prefix.append(prefix[-1]+labels[i])
    positives=sum(labels);baseline=positives/n;results=[]
    for p in COVERAGES:
        k=(p*n+99)//100;late=prefix[k];cutoff=scores[order[k-1]]
        above=[i for i in order if scores[i]>cutoff]
        tied=[i for i in order if scores[i]==cutoff]
        slots=k-len(above);tie_late=sum(labels[i] for i in tied);fixed=sum(labels[i] for i in above)
        low=fixed+max(0,slots-(len(tied)-tie_late));high=fixed+min(slots,tie_late)
        crosses=len(above)<k<len(above)+len(tied)
        precision=late/k
        results.append(dict(coverage_percent=p,k=k,actual_coverage=k/n,late_selected=late,on_time_selected=k-late,
            precision=precision,recall=late/positives if positives else None,random_baseline=baseline,
            random_expected_late=k*baseline,lift=precision/baseline if positives else None,late_not_selected=positives-late,
            tie=dict(crosses_boundary=crosses,above_count=len(above),group_count=len(tied),slots=slots,
                group_late=tie_late,late_min=low,late_max=high,sensitive=low!=high,
                precision_min=low/k,precision_max=high/k,
                recall_min=low/positives if positives else None,recall_max=high/positives if positives else None,
                lift_min=(low/k)/baseline if positives else None,lift_max=(high/k)/baseline if positives else None)))
    # Export cumulative aggregates on a 1%-coverage grid, not one row per record.
    grid=sorted({0,n,*((p*n+99)//100 for p in range(1,101))})
    curve=[dict(inspected_fraction=k/n,gain_fraction=prefix[k]/positives) for k in grid] if positives else None
    return dict(test_records=n,late_total=positives,on_time_total=n-positives,baseline=baseline,results=results,curve=curve)

def verified_test():
    from scripts.verify_lightgbm_colab import _json,read_bundle,frame_from_payload,verify_original_hash
    folder=ROOT/'models/lightgbm_6fitur';metadata=_json((folder/'metadata_model.json').read_bytes())
    model_sha=hashlib.sha256((folder/'lightgbm_6fitur.joblib').read_bytes()).hexdigest()
    if model_sha!=metadata['model_sha256']:raise ValueError('Model hash changed')
    content=(folder/'evidence/evidence_additional.zip').read_bytes()
    if hashlib.sha256(content).hexdigest()!=VERIFIED_ZIP_SHA256:raise ValueError('ZIP differs from previously verified evidence')
    bundle=read_bundle(content,expected_model_sha=model_sha);manifest=bundle['manifest']
    if manifest['schema']!='bmt-model-evidence-v1':raise ValueError('Unexpected evidence schema')
    if metadata['positive_class']!=1 or metadata['classes_order']!=[0,1]:raise ValueError('Positive-class interpretation differs')
    if manifest['label_alignment']['test']!='index_checked':raise ValueError('Alignment evidence unavailable')
    payload=bundle['data']['test.json'];x,y=frame_from_payload(payload,metadata)
    if len(x)!=metadata['data']['test_records'] or len(x)!=manifest['test_records']:raise ValueError('Test count differs')
    hashes=verify_original_hash(x,y,metadata['data']['test_sha256'],manifest['original_split_hashes']['test'])
    scores=payload['positive_class_score']
    if len(scores)!=len(y):raise ValueError('Score alignment differs')
    # Dataset/member hashes bind score order to the prior full local–Colab check.
    identity=dict(model_version=metadata['artifact_version'],algorithm=metadata['algorithm'],model_sha256=model_sha,
        zip_sha256=bundle['zip_sha256'],test_member_sha256=bundle['member_hashes']['test.json'],
        original_test_csv_sha256=hashes['computed_hash'],positive_class=metadata['positive_class'],classes_order=metadata['classes_order'],
        features_order=metadata['features_order'],feature_dtypes=metadata['feature_dtypes'],
        alignment='Original test feature/label index and row order verified by CSV hash; score order bound by previously verified ZIP/member hash.',
        scores='positive_class_score from original evidence; no inference rerun',
        split_recovered_from_notebook=True,original_colab_session_claimed_alive=False)
    return y.tolist(),scores,identity

def crosscheck(labels,scores,result):
    """Independent NumPy stable ranking and exact rational arithmetic; no output IDs."""
    import numpy as np
    from fractions import Fraction
    y=np.asarray(labels,dtype='int64');s=np.asarray(scores,dtype='float64')
    order=np.argsort(-s,kind='stable');n=len(y);total=int(np.count_nonzero(y==1));checks=[]
    for r,p in zip(result['results'],COVERAGES):
        k=math.ceil(Fraction(p*n,100));late=int(np.count_nonzero(y[order[:k]]==1))
        expected=dict(precision=Fraction(late,k),recall=Fraction(late,total),random_baseline=Fraction(total,n),
            random_expected_late=Fraction(k*total,n),lift=Fraction(late*n,k*total))
        if (r['k'],r['late_selected'],r['on_time_selected'],r['late_not_selected'])!=(k,late,k-late,total-late):
            raise ValueError('Independent count cross-check failed')
        if not all(math.isclose(r[field],float(value),rel_tol=0,abs_tol=1e-12) for field,value in expected.items()):
            raise ValueError('Exact arithmetic cross-check failed')
        if not r['tie']['late_min']<=late<=r['tie']['late_max']:raise ValueError('Tie bounds do not contain selected result')
        checks.append(dict(coverage_percent=p,counts_match=True,exact_fraction_metrics_match=True))
    gains=[p['gain_fraction'] for p in result['curve']]
    if gains[0]!=0 or gains[-1]!=1 or gains!=sorted(gains):raise ValueError('Cumulative gains reconciliation failed')
    return dict(independent_method='NumPy stable argsort + Fraction arithmetic',tolerance=1e-12,
        cutoffs=checks,cumulative_gains_monotone_0_to_1=True)

def protected_state():
    paths=[ROOT/p for p in ('app.py','dev.cmd','scripts/run_dashboard.py','.env','requirements.txt','.gitignore','.venv/pyvenv.cfg')]
    for folder in ('models/lightgbm_6fitur','data/raw','requirements','src','pages','assets'):
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    return dict(files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        staged_diff_sha256=hashlib.sha256(subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT)).hexdigest())

def plot(result):
    import plotly.graph_objects as go
    curve=result['curve'];rows=result['results']
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=[p['inspected_fraction']*100 for p in curve],y=[p['gain_fraction']*100 for p in curve],
        mode='lines',name='Pemeringkatan model',line=dict(color='#14786d',width=3),
        hovertemplate='%{x:.2f}% record diperiksa<br>%{y:.2f}% kasus terlambat tercakup<extra></extra>'))
    fig.add_trace(go.Scatter(x=[0,100],y=[0,100],mode='lines',name='Ekspektasi pemilihan acak',
        line=dict(color='#64748b',width=2,dash='dash'),hovertemplate='%{x:.0f}% diperiksa → %{y:.0f}% tercakup<extra>Acak</extra>'))
    fig.add_trace(go.Scatter(x=[r['actual_coverage']*100 for r in rows],y=[r['recall']*100 for r in rows],mode='markers+text',
        text=[f"{r['coverage_percent']}%: {r['late_selected']}/{result['late_total']}" for r in rows],textposition=['top right','bottom right','top right'],
        marker=dict(color='#0f433d',size=10),name='Cakupan ditetapkan',
        hovertemplate='%{x:.2f}% record → %{y:.2f}% kasus terlambat<extra></extra>'))
    fig.update_layout(title=dict(text='Cumulative gains — test historis LightGBM enam fitur',x=.06),
        template='plotly_white',font=dict(family='Arial, sans-serif',size=14,color='#142d2c'),
        xaxis=dict(title='Record diperiksa (% dari seluruh test)',range=[0,100],dtick=10),
        yaxis=dict(title='Kasus terlambat tercakup (% dari seluruh kasus terlambat)',range=[0,103],dtick=10),
        margin=dict(l=85,r=40,t=90,b=115),legend=dict(orientation='h',x=0,y=-.18),height=700)
    fig.add_annotation(text=f"N={result['test_records']}; terlambat={result['late_total']} · Eksplorasi test yang sama, bukan validasi baru",xref='paper',yref='paper',x=0,y=1.06,showarrow=False,font=dict(size=12,color='#526762'))
    fig.write_html(OUT/'cumulative-gains.html',include_plotlyjs=True,full_html=True,config=dict(displayModeBar=False,responsive=True),div_id='gains-chart')

def table(result):
    percent=lambda x:'—' if x is None else f'{x*100:.2f}%'.replace('.',',')
    dec=lambda x:f'{x:.2f}'.replace('.',',')
    header='| Cakupan | K | Aktual terlambat | Aktual tepat waktu | Precision@K | Recall@K | Baseline acak | Ekspektasi terlambat acak | Lift@K | Terlambat tidak terpilih |'
    lines=[header,'|'+'---|'*10]
    for r in result['results']:
        lines.append('| '+' | '.join((str(r['coverage_percent'])+'%',str(r['k']),str(r['late_selected']),str(r['on_time_selected']),
            percent(r['precision']),percent(r['recall']),percent(r['random_baseline']),dec(r['random_expected_late']),dec(r['lift'])+'×',str(r['late_not_selected'])))+' |')
    return '\n'.join(lines)

def report(result):
    lines=['# Eksplorasi pertama pemeringkatan — hasil agregat','',
        '17 November 2026. Pertanyaan: apakah skor memusatkan kasus penyelesaian terlambat pada cakupan pemeriksaan terbatas?',
        f"Test asli: **{result['test_records']} record**, **{result['late_total']} terlambat**, **{result['on_time_total']} tepat waktu**. Baseline acak {result['baseline']:.8%}.",
        '',table(result),'','## Aturan dan sensitivitas ties','',
        'K=ceil(p×N); skor menurun; ties persis dipecahkan menurut posisi urutan test asli. Label tidak dipakai mengurutkan. Ketiga cakupan ditetapkan sebelum hasil dilihat.',
        'Pemilihan acak tanpa pengembalian mempunyai ekspektasi K×prevalensi; ini nilai harapan, bukan jumlah kasus yang pasti didapat pada satu undian.','']
    for r in result['results']:
        t=r['tie']
        lines.append(f"- {r['coverage_percent']}% (cakupan aktual {r['actual_coverage']:.4%}): "+
            (f"ties melintasi K; {t['above_count']} record di atas, tie group {t['group_count']} record ({t['group_late']} terlambat), {t['slots']} slot. Rentang kasus terlambat terpilih {t['late_min']}–{t['late_max']}; precision {t['precision_min']:.4%}–{t['precision_max']:.4%}; recall {t['recall_min']:.4%}–{t['recall_max']:.4%}; lift {t['lift_min']:.4f}–{t['lift_max']:.4f}. Sensitif terhadap tie-break: {'ya' if t['sensitive'] else 'tidak'}." if t['crosses_boundary'] else 'tidak ada tie group yang melintasi batas K; hasil tidak sensitif pada permutasi ties di batas ini.'))
    lines+=['','## Grafik','',
        '[Buka cumulative gains interaktif/offline](cumulative-gains.html). Kurva agregat pada grid 1% dari 0–100%, dengan titik K yang ditetapkan dan garis acak y=x. Bukan grafik performa produksi.',
        '![Cumulative gains agregat test historis](cumulative-gains.png)',
        '','## Batas penelitian dan keputusan lanjutan','',
        '- Target 1 adalah penyelesaian setelah jatuh tempo awal kontrak; target 0 sebelum/tepat jatuh tempo. Ini bukan menunggak bulan depan atau terlambat angsuran bulanan.',
        '- Data adalah pembiayaan historis selesai; analisis tambahan pada test yang sudah diperiksa, bukan holdout independen baru. Tidak ada split ulang atau perubahan threshold.',
        '- Belum membuktikan performa pada pembiayaan aktif Lancar/tanpa tunggakan. Tidak dibentuk populasi preventif historis karena status dan fitur pada waktu prediksi belum dibuktikan.',
        '- Skor belum dikalibrasi; ties/min–max bukan interval ketidakpastian statistik. Data berulang/identitas entitas, drift, waktu tersedianya fitur dan revisi jatuh tempo masih perlu diperiksa.',
        '- Ini tidak menggantikan target metrik penelitian yang telah ditetapkan. Hasil evaluasi terverifikasi sebelumnya tetap berlaku; tidak mengklaim seluruh metrik ≥0,70.',
        f"- Pada cakupan {result['results'][-1]['coverage_percent']}%, hanya {result['results'][-1]['late_selected']} dari {result['late_total']} kasus terlambat tercakup ({result['results'][-1]['recall']:.2%}); {result['results'][-1]['late_not_selected']} kasus tetap tidak terpilih. Ini menunjukkan konsentrasi kasus pada skor teratas di test ini, sekaligus keterbatasan cakupan dan sensitivitas ties, bukan bukti efektivitas tindak lanjut.",
        '- Ada alasan melanjutkan **audit kelayakan data** untuk validasi temporal/populasi preventif. Lift >1 saja bukan bukti kelayakan produksi. Gerbang audit: waktu observasi, status Lancar/tanpa tunggakan saat itu, tanggal/fitur sebelum hasil, identitas yang sah, dan label follow-up yang sesuai. Audit tersebut belum dilakukan pada tugas ini.',
        '- Jika informasi tersebut tidak tersedia, jangan membuat cohort preventif atau uji temporal dengan mengganti tanggal/menebak tautan entitas. Tidak ada pengujian berikutnya dijalankan otomatis.',
        '', '## Reproduksi dan integritas','',
        'Jalankan dari root dengan environment integrasi existing: ` .\\venv\\lightgbm_6fitur_integration\\Scripts\\python.exe scripts/analyze_lightgbm_ranking.py `.',
        'Perhitungan unit: ` .\\venv\\lightgbm_6fitur_audit\\Scripts\\python.exe -m unittest tests.test_model_ranking_exploration -v `.',
        'Identitas/hashes, hasil agregat dan cross-check NumPy stable argsort + aritmetika Fraction tersimpan di results.json. Tidak mengekspor nama, rekening, indeks/session index, array fitur, label individu, skor individu atau daftar ranking.',
        'Model hanya di-hash, tidak dideserialisasi. Tidak melakukan inferensi baru, training, akses database, aktivasi UI, instalasi paket, atau perubahan staging. Model dan ZIP tetap privat/diabaikan Git.']
    (OUT/'report.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')

def main():
    if Path(sys.prefix).resolve() not in {(ROOT/'venv/lightgbm_6fitur_audit').resolve(),(ROOT/'venv/lightgbm_6fitur_integration').resolve()}:
        raise ValueError('Use the existing audit or integration environment')
    argparse.ArgumentParser(description=__doc__).parse_args()
    PRIVATE.mkdir(parents=True,exist_ok=True);before_path=PRIVATE/'integrity-before.json'
    before=protected_state()
    if before_path.exists():
        if before!=json.loads(before_path.read_text()):raise ValueError('Original protected-file baseline changed')
    else:before_path.write_text(json.dumps(before,indent=2))
    labels,scores,identity=verified_test();result=analyze(labels,scores)
    result['calculation_checks']=crosscheck(labels,scores,result)
    result['identity']=identity
    result['protocol']=dict(coverage_percent=list(COVERAGES),k='ceil(percent*N/100)',sort='score descending; original test position ascending on exact ties',labels_used_to_rank=False,
        cumulative_curve='1% coverage grid, plus all prespecified K, 0 and N',selection_population='entire original held-out test; no preventive cohort filter')
    result['environment']=dict(python=sys.version.split()[0],executable_environment=Path(sys.prefix).name)
    OUT.mkdir(parents=True,exist_ok=True);plot(result);report(result)
    after=protected_state()
    if after!=before:raise ValueError('Protected artifact/source or staging changed')
    integrity=dict(protected_files_unchanged=True,protected_files=len(before['files']),staging_unchanged=True,database_accessed=False,inference_executed=False,training_executed=False)
    result['integrity']=integrity
    (OUT/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    (PRIVATE/'integrity-after.json').write_text(json.dumps(integrity,indent=2))
    print(json.dumps(dict(test_records=result['test_records'],late_total=result['late_total'],on_time_total=result['on_time_total'],results=result['results'],integrity=integrity),indent=2))

if __name__=='__main__':main()
