"""Render the unmodified target markup using local copies of its network assets."""
import base64,re
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
ROOT=Path(__file__).resolve().parents[1]
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path in ('/methodology-usage','/methodology-evaluation','/methodology-data','/trends','/reference','/quality','/monitoring','/detail','/concentration','/marketing','/historical','/simulation'):
   folder = {'/methodology-usage':'model_metodologi_penggunaan','/methodology-evaluation':'model_metodologi_evaluasi','/methodology-data':'model_metodologi_data_definisi','/trends':'riwayat_tren_bi_bmt_lubuk_malako','/simulation':'simulasi_jadwal_bi_bmt_lubuk_malako','/historical':'analisis_historis_bi_bmt_lubuk_malako','/marketing':'portofolio_marketing_bi_bmt_lubuk_malako','/quality':'kualitas_portofolio_bi_bmt_lubuk_malako_refined_interactive','/monitoring':'pemantauan_prioritas_bi_bmt_lubuk_malako','/detail':'detail_pembiayaan_bi_bmt_lubuk_malako','/concentration':'konsentrasi_portofolio_treemap_sektor_bi_bmt_lubuk_malako'}.get(self.path,'beranda_pimpinan_bi_bmt_lubuk_malako_simplified')
   html=(ROOT/'references/pimpinan'/folder/'code.html').read_text(encoding='utf-8')
   html=re.sub(r'https://cdn.tailwindcss.com[^"\s]*','/tailwind.js?plugins=forms,container-queries',html)
   html=re.sub(r'https://lh3.googleusercontent.com/[^"\s]*','/logo.png',html)
   font=base64.b64encode((ROOT/'assets/fonts/Inter-latin.woff2').read_bytes()).decode()
   html=re.sub(r'<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>', '', html)
   jakarta=base64.b64encode((ROOT/'assets/fonts/PlusJakartaSans-latin.woff2').read_bytes()).decode()
   symbol_path=next((ROOT/'.venv/Lib/site-packages/streamlit/static/static/media').glob('MaterialSymbols-Rounded.*.woff2'))
   symbols=base64.b64encode(symbol_path.read_bytes()).decode()
   symbol_style='<style>@font-face{font-family:"Material Symbols Outlined";src:url(data:font/woff2;base64,'+symbols+') format("woff2");}.material-symbols-outlined{font-family:"Material Symbols Outlined";font-weight:normal;font-style:normal;line-height:1;letter-spacing:normal;text-transform:none;white-space:nowrap;word-wrap:normal;direction:ltr;font-feature-settings:"liga";}</style>'
   html=html.replace('</head>',symbol_style+'</head>')
   html=html.replace('</head>','<style>@font-face{font-family:Inter;src:url(data:font/woff2;base64,'+font+') format("woff2");font-weight:100 900;}@font-face{font-family:"Plus Jakarta Sans";src:url(data:font/woff2;base64,'+jakarta+') format("woff2");font-weight:100 900;}</style></head>')
   data=html.encode();mime='text/html'
  elif self.path.startswith('/tailwind.js'):data=(ROOT/'tests/.reference-tailwind.js').read_bytes();mime='application/javascript'
  elif self.path=='/logo.png':data=(ROOT/'assets/logo.png').read_bytes();mime='image/png'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.end_headers();self.wfile.write(data)
 def log_message(self,*args):pass
HTTPServer(('127.0.0.1',8523),Handler).serve_forever()
