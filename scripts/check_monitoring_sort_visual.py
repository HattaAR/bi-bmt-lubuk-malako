"""Targeted resume checks: date directions/pagination/detail and final PC screenshots."""
import asyncio
import base64
import json
import os
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
  async def wait(expression):
   for _ in range(200):
    if await c.evaluate(expression):return
    await asyncio.sleep(.1)
   await photo('failed-state');raise AssertionError('Browser state did not settle: '+expression)
  async def photo(name):
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
  async def click(expression):
   await c.evaluate(expression+'.click()');await asyncio.sleep(.3)
  async def size(w,h,dpr=1):
   await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.5)
  async def choose(label,value):
   selector='[role=combobox][aria-label='+json.dumps(label)+']'
   await click('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
   await wait("!!document.querySelector('[role=option]')")
   await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(value)+'))')
  async def dates():
   return await c.evaluate("[...document.querySelectorAll('.pm-table tbody tr td:nth-child(6)')].map(e=>e.textContent.trim()==='—'?null:e.textContent.trim().split('-').reverse().join('-'))")
  async def summary():return await c.evaluate("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent")
  async def detail(expected):
   code=await c.evaluate("document.querySelector('.pm-table button[data-detail]').dataset.detail")
   await click('document.querySelector(".pm-table button[data-detail]")');await wait("!!document.querySelector('.pm-detail-summary')")
   assert await c.evaluate('document.querySelector(".pm-detail-heading").textContent.includes('+json.dumps(code)+')')
   shown=await c.evaluate("[...document.querySelectorAll('.pm-detail-panel dl div')].find(e=>e.querySelector('dt').textContent==='Jatuh tempo kontrak').querySelector('dd').textContent")
   assert shown==('—' if expected is None else '-'.join(reversed(expected.split('-'))))
   assert await c.evaluate("(()=>{let e=[...document.querySelectorAll('[role=dialog] [data-testid=stExpander] span')].find(e=>e.textContent.trim()==='arrow_right');return !e||getComputedStyle(e).fontFamily.includes('Material')})()"), 'Detail icon font overridden'
   await size(1440,1400);await photo('detail-date-'+('unknown' if expected is None else 'valid'))
   await click('[...document.querySelectorAll("[role=dialog] button")].find(e=>e.textContent==="Kembali ke daftar")');await wait("!document.querySelector('.pm-detail-summary')");await size(1440,900)
  await size(1440,900)
  await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
  for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
   await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
  await click('document.querySelector("[data-testid=stFormSubmitButton] button")');await wait("!!document.querySelector('.st-key-executive_monitoring_link a')")
  await click('document.querySelector(".st-key-executive_monitoring_link a")');await wait("document.querySelectorAll('.pm-table button[data-detail]').length===10")
  await click('[...document.querySelectorAll(".st-key-monitor_tabs button")].find(e=>e.textContent==="Semua Pembiayaan")')
  await wait("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('23 kontrak')")
  total=await summary()
  for label,reverse in (() if os.getenv('BI_BMT_VISUAL_ONLY')=='1' else (('Tanggal jatuh tempo paling awal',False),('Tanggal jatuh tempo paling akhir',True))):
   await choose('Urutkan',label)
   first_date='2027-01-01' if reverse else '2025-01-01'
   await wait("document.querySelector('.pm-table tbody td:nth-child(6)').textContent==='"+'-'.join(reversed(first_date.split('-')))+"'")
   values=await dates();valid=[d for d in values if d is not None];assert valid==sorted(valid,reverse=reverse)
   assert await summary()==total
   await detail(first_date)
   await click('[...document.querySelectorAll(".st-key-monitor_list button")].find(e=>e.textContent==="Berikutnya")')
   await wait("[...document.querySelectorAll('.st-key-monitor_list [data-testid=stCaptionContainer]')].some(e=>e.textContent.includes('Halaman 2 / 3'))")
   values=await dates();valid=[d for d in values if d is not None];assert valid==sorted(valid,reverse=reverse)
   assert all(v is None for v in values[len(valid):]) and await summary()==total
   await click('[...document.querySelectorAll(".st-key-monitor_list button")].find(e=>e.textContent==="Berikutnya")')
   await wait("document.querySelectorAll('.pm-table button[data-detail]').length===3")
   assert all(d is None for d in await dates()) and await summary()==total
   await detail(None)
   assert await c.evaluate("[...document.querySelectorAll('.st-key-monitor_list [data-testid=stCaptionContainer]')].some(e=>e.textContent.includes('Halaman 3 / 3'))")
  if os.getenv('BI_BMT_VISUAL_ONLY')=='1':
   await choose('Urutkan','Tanggal jatuh tempo paling akhir')
   await wait("document.querySelector('.pm-table tbody td:nth-child(6)').textContent==='01-01-2027'")
   await detail('2027-01-01')
  await click('[...document.querySelectorAll(".st-key-monitor_filters button")].find(e=>e.textContent.includes("Reset filter"))')
  await wait("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('21 kontrak')")
  for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
   await size(w,h,dpr)
   if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
    await click('document.querySelector("button[aria-label=\\"Expand sidebar\\"]")')
   await c.evaluate('document.fonts.ready')
   m=await c.evaluate("""(()=>{let side=document.querySelector('[data-testid=stSidebar]').getBoundingClientRect(),el=document.querySelector('.pm-table-scroll').getBoundingClientRect(),h=document.querySelector('h1'),input=document.querySelector('[role=combobox][aria-label=Kolektibilitas]');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth,sidebar:{x:side.x,width:side.width},table_right:el.right,category:input.value||input.placeholder,font:getComputedStyle(h).fontFamily,title_size:getComputedStyle(h).fontSize}})()""")
   assert not m['overflow'] and m['sidebar']['x']==0 and m['table_right']<=w+1 and m['category']=='Semua Kolektibilitas'
   assert await c.evaluate("[...document.querySelectorAll('.st-key-monitor_list [data-testid=stButton] button p')].every(e=>e.scrollWidth<=e.clientWidth+1)"), 'Pagination text clipped'
   assert await c.evaluate("[...document.querySelectorAll('.st-key-monitor_list [data-testid=stButton] button')].every(b=>{let p=b.querySelector('p');if(!p)return true;let c=document.createElement('canvas').getContext('2d');c.font=getComputedStyle(p).font;let s=getComputedStyle(b);return c.measureText(p.textContent).width+parseFloat(s.paddingLeft)+parseFloat(s.paddingRight)<=b.clientWidth+1})"), 'Pagination button too narrow for label'
   doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1');m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts'];assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
   await photo(f'monitor-{w}x{h}')
   full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
   await size(w,max(h,full),dpr);await photo(f'monitor-full-{w}');report.append(m)
  report_name='final-visual-measurements.json' if os.getenv('BI_BMT_VISUAL_ONLY')=='1' else 'targeted-measurements.json'
  (output/report_name).write_text(json.dumps({'mode':'visual_only' if os.getenv('BI_BMT_VISUAL_ONLY')=='1' else 'targeted_function_and_visual','app':report,'reference':'Reused verified HTML comparison in ../monitoring/measurements.json'},indent=2))
  print('Final PC visual checks passed; functional date checks reused' if os.getenv('BI_BMT_VISUAL_ONLY')=='1' else 'Targeted date ordering, pagination, detail and PC visual checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
