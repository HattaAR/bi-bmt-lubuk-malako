"""Real app.py/Argon2id browser checks with synthetic test database only."""
import asyncio
import base64
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=a['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
  async def wait(expression):
   for _ in range(160):
    if await c.evaluate(expression):return
    await asyncio.sleep(.1)
   await photo('failed-state');raise AssertionError('Browser state did not settle: '+expression)
  async def photo(name):
   r=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(r['data']))
  async def size(w,h,dpr=1):
   await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.6)
  async def click(expression):
   await c.evaluate(expression+'.click()');await asyncio.sleep(.4)
  async def text(selector,value):
   await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.focus();e.select()})()');await c.call('Input.insertText',text=value)
   await c.call('Input.dispatchKeyEvent',type='keyDown',key='Tab',windowsVirtualKeyCode=9);await c.call('Input.dispatchKeyEvent',type='keyUp',key='Tab',windowsVirtualKeyCode=9)
  async def choose(label,contains):
   selector='[role=combobox][aria-label='+json.dumps(label)+']'
   await click('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
   await wait("!!document.querySelector('[role=option]')")
   await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(contains)+'))')
  async def opened(value):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==value:
    await click('document.querySelector('+json.dumps('button[aria-label="'+('Expand sidebar' if value else 'Collapse sidebar')+'"]')+')')
  async def reset():
   await click('[...document.querySelectorAll(".st-key-monitor_filters button")].find(e=>e.textContent.includes("Reset filter"))')
   await wait("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('21 kontrak')")
  async def measure(stage,is_open):
   m=await c.evaluate("""(()=>{const r=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height,right:b.right}};const visible=e=>{let b=e.getBoundingClientRect(),hit=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return b.x>=0&&!!hit&&(e.contains(hit)||hit.contains(e))};let menu=document.querySelector('.st-key-executive_monitoring_link a');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},sidebar:r(document.querySelector('[data-testid=stSidebar]')),main:r(document.querySelector('[data-testid=stMain]')),logo_visible:visible(document.querySelector('.bmt-brand img')),menu_visible:visible(menu),active_color:getComputedStyle(menu).backgroundColor,overflow:document.documentElement.scrollWidth>innerWidth,table:{...r(document.querySelector('.pm-table-scroll')),scroll:document.querySelector('.pm-table-scroll').scrollWidth},title:{font:getComputedStyle(document.querySelector('h1')).fontFamily,size:getComputedStyle(document.querySelector('h1')).fontSize},panel:{padding:getComputedStyle(document.querySelector('.st-key-monitor_list')).padding,radius:getComputedStyle(document.querySelector('.st-key-monitor_list')).borderRadius},controls:[...document.querySelectorAll('.st-key-monitor_filters [role=combobox],.st-key-monitor_filters input:not([role])')].map(r)}})()""")
   doc=await c.call('DOM.getDocument');n=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1');m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=n['nodeId']))['fonts'];m['stage']=stage
   assert not m['overflow'] and m['table']['right']<=m['viewport']['width']+1
   assert m['title']['size']=='26px' and any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
   assert await c.evaluate("(()=>{let e=document.querySelector('[role=combobox][aria-label=Kolektibilitas]');return (e.value||e.placeholder)==='Semua Kolektibilitas'})()"), 'Indonesian category default missing'
   assert await c.evaluate('document.querySelector('+json.dumps('[role="combobox"][aria-label="Baris per halaman"]')+').clientWidth>=40'), 'Pagination control clipped'
   assert m['active_color']=='rgb(24, 32, 26)'
   if is_open:assert m['logo_visible'] and m['menu_visible'] and m['sidebar']['x']==0
   else:assert m['main']['x']==0 and m['sidebar']['width']==0
   for r in m['controls']:assert r['x']>=0 and r['right']<=m['viewport']['width']+1
   report.append(m);await photo(stage);print(stage+': passed',flush=True)
  await size(1440,1200)
  await c.call('Page.navigate',url='http://127.0.0.1:8523/monitoring');await wait("!!document.querySelector('table')");await c.evaluate('document.fonts.ready');await asyncio.sleep(.5)
  reference=await c.evaluate("({viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},font:getComputedStyle(document.querySelector('h1')).fontFamily,title:getComputedStyle(document.querySelector('h1')).fontSize,panel:getComputedStyle(document.querySelector('main>section')).padding})")
  assert reference['title']=='26px' and reference['panel']=='24px';await photo('target-html-1440')
  await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
  await text('input[aria-label=Username]',secret['username']);await text('input[type=password]',secret['password']);await click('document.querySelector("[data-testid=stFormSubmitButton] button")')
  await wait("!!document.querySelector('.bmt-kpi')");await wait("!!document.querySelector('.st-key-executive_monitoring_link a')")
  await click('document.querySelector(".st-key-executive_monitoring_link a")');await wait("document.querySelectorAll('.pm-table button[data-detail]').length===10")
  await wait("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('21 kontrak')")
  await c.evaluate('document.fonts.ready');await opened(True);await measure('monitor-full-1440',True)
  summary=await c.evaluate("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent")
  first=await c.evaluate("document.querySelector('.pm-table button').dataset.detail")
  await click('[...document.querySelectorAll(".st-key-monitor_list button")].find(e=>e.textContent==="Berikutnya")')
  await wait("document.querySelector('.pm-table button').dataset.detail!=="+json.dumps(first))
  assert await c.evaluate("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent")==summary
  await click('[...document.querySelectorAll(".st-key-monitor_list button")].find(e=>e.textContent==="Sebelumnya")');await wait("document.querySelector('.pm-table button').dataset.detail==="+json.dumps(first))
  await text('input[aria-label="Cari kode pembiayaan"]',first);await wait("document.querySelectorAll('.pm-table button[data-detail]').length===1")
  await click('document.querySelector(".pm-table button[data-detail]")');await wait("!!document.querySelector('.pm-detail-summary')")
  assert await c.evaluate('document.querySelector(".pm-detail-heading").textContent.includes('+json.dumps(first)+')')
  doc=await c.call('DOM.getDocument');n=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='.pm-detail-summary strong');detail_fonts=(await c.call('CSS.getPlatformFontsForNode',nodeId=n['nodeId']))['fonts']
  assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in detail_fonts)
  await size(1440,1400);await photo('detail-full-1440')
  await click('[...document.querySelectorAll("[role=dialog] button")].find(e=>e.textContent==="Kembali ke daftar")');await wait("!document.querySelector('.pm-detail-summary')")
  assert await c.evaluate('document.querySelector("input[aria-label=\\"Cari kode pembiayaan\\"]").value')==first
  await reset()
  await choose('Kolektibilitas','Kolektibilitas KL/D/M');await wait("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('17 kontrak')")
  await choose('Tunggakan Pokok','Memiliki tunggakan pokok');await wait("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('14 kontrak')")
  await reset();await choose('Urutkan','Outstanding terbesar');await asyncio.sleep(.7)
  await text('input[aria-label="Cari kode pembiayaan"]','NOTFOUND');await wait("document.querySelector('.pm-table').textContent.includes('Tidak ada pembiayaan')");await reset()
  for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
   await size(w,h,dpr)
   for show in (True,False):
    await opened(show);await measure(f'monitor-{w}-'+('open' if show else 'closed'),show)
    if show:
     full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
     await size(w,max(h,full),dpr);await photo(f'monitor-full-{w}-open');await size(w,h,dpr)
   full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
   await size(w,max(h,full),dpr);await photo(f'monitor-full-{w}-responsive')
  await size(1440,900);await opened(True)
  await click('document.querySelector(".st-key-executive_home_link a")');await wait("!!document.querySelector('.bmt-kpi')");await photo('home-regression-1440')
  await click('[...document.querySelectorAll("[data-testid=stPageLink] a")].find(e=>e.textContent.includes("Semua pemantauan"))');await wait("!!document.querySelector('.pm-table')")
  await click('document.querySelector(".st-key-executive_quality_link a")');await wait("!!document.querySelector('.qp-root')");await photo('quality-regression-1440')
  await click('[...document.querySelectorAll("[data-testid=stPageLink] a")].find(e=>e.textContent.includes("Buka Pemantauan"))');await wait("!!document.querySelector('.pm-table')")
  await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))');await wait("!!document.querySelector('input[type=password]')")
  assert not await c.evaluate("!!document.querySelector('.pm-table')")
  await photo('login-regression-1440')
  (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'checks':'passed'},indent=2));print('Monitoring browser checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
