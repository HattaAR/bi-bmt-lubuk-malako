"""Build a local visual evidence index; never reads secrets or the database."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/'docs/screenshots/page-motion'


def main():
    report=json.loads((ROOT/'interactions-final/browser-checks.json').read_text())
    series={}
    for name,frames in report['frames'].items():
        first=frames[0]['at']
        series[name]=[{'url':f'interactions-final/{name}-{i:02d}.png',
                       'ms':round(frame['at']-first,1),
                       'counts':frame.get('counts',[])} for i,frame in enumerate(frames)
                      if (ROOT/f'interactions-final/{name}-{i:02d}.png').exists()]
    gallery=''.join(f'<a href="paint-final-synced/{page}-{width}.png">{page} · {width} CSS px</a>'
                    for width in (1366,1440,982) for page in ('home','quality','concentration'))
    html='''<!doctype html><html lang="id"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bukti animasi BI BMT — data sintetis</title>
<style>body{font:16px/1.5 system-ui;margin:24px;color:#18201a;background:#f4f7f4}
main{max-width:1450px;margin:auto}h1{font-size:24px}nav{display:flex;gap:12px;flex-wrap:wrap}
a{color:#134e2a}button,select,input{font:inherit;margin:8px;padding:6px}img{max-width:100%;height:auto;border:1px solid #dce5dc}
label{display:inline-block}output{display:block;font-variant-numeric:tabular-nums}p{max-width:1000px}</style>
<main><h1>Bukti visual animasi dan waktu tampil</h1>
<p>Semua gambar memakai akun dan database sintetis melalui app.py asli. Angka bukan portofolio aktual BMT.
Screenshot final diperiksa pada piksel logo, teks merek, menu dan dua heading sidebar.</p>
<nav>GALLERY</nav>
<p><a href="paint-final-synced/logout-final.png">Logout final</a> ·
<a href="paint-final-synced/paint-checks.json">Hasil raster/DOM final</a> ·
<a href="final/timings.json">Waktu sesudah</a> · <a href="before/timings.json">Baseline</a> ·
<a href="interactions-final/browser-checks.json">Hasil interaksi</a></p>
<h2>Rangkaian frame yang direkam</h2>
<p>Frame memakai interval aktual, bukan video FPS tetap. Sebagian capture lama memiliki artefak sidebar;
gunakan screenshot final di atas untuk memeriksa sidebar. Tidak ada retouch pada gambar.</p>
<label>Urutan <select id="series"></select></label><button id="play">Putar sekali</button>
<label>Frame <input type="range" id="frame" min="0" value="0"></label>
<output id="time"></output><img id="image" alt="Frame aplikasi sintetis">
<p>Konten dapat digunakan sebelum animasi selesai. Reset belum lebih cepat. Jeda singkat pada komponen async/cold-start masih mungkin terlihat.</p>
</main><script>
const series=DATA;
const select=document.getElementById('series'),slider=document.getElementById('frame'),photo=document.getElementById('image'),stamp=document.getElementById('time'),play=document.getElementById('play');
let timer=null;
for(const name of Object.keys(series)){const option=document.createElement('option');option.value=name;option.textContent=name;select.append(option);}
function stop(){clearTimeout(timer);timer=null;}
function show(){let frame=series[select.value][Number(slider.value)];photo.src=frame.url;stamp.textContent=`Frame ${Number(slider.value)+1} — ${frame.ms} ms sejak frame pertama. `+frame.counts.map(c=>`${c.visual} → ${c.final}`).join('; ');}
select.onchange=()=>{stop();slider.max=series[select.value].length-1;slider.value=0;show();};
slider.oninput=()=>{stop();show();};
play.onclick=()=>{stop();slider.value=0;show();const name=select.value;function next(){let i=Number(slider.value),frames=series[name];if(i>=frames.length-1)return;timer=setTimeout(()=>{if(select.value!==name)return;slider.value=i+1;show();next();},Math.max(0,frames[i+1].ms-frames[i].ms));}next();};
select.onchange();window.addEventListener('pagehide',stop);
</script></html>'''.replace('GALLERY',gallery).replace('DATA',json.dumps(series,ensure_ascii=False))
    (ROOT/'review.html').write_text(html,encoding='utf-8')
    print(f'Visual index generated: {len(series)} frame sequences, 9 final screenshots.')


if __name__=='__main__':main()
