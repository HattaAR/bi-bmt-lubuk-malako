"""Historical UI through actual app.py and Argon2id login; test DB only."""
import asyncio,base64,json,sys,os
from functools import partial
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


async def check(ws_url,url,output,check_feedback=False):
 cfg=json.loads((ROOT/'tests/executive_visual_config.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
 from tests.mysql_support import get_test_connection
 from src.database.historical import publish_historical
 from src.database.historical_analysis import get_historical_summary
 factory=partial(get_test_connection,database=cfg['database'])
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  secret=json.loads((ROOT/'tests/.login-browser-secret.json').read_text());report=[]
  async def photo(name):
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
  async def wait(expression):
   for _ in range(200):
    if await c.evaluate(expression):return
    await asyncio.sleep(.1)
   await photo('failed-state');raise AssertionError('Expected browser state: '+expression)
  async def click(expression):await c.evaluate(expression+'.click()');await asyncio.sleep(.4)
  async def size(w,h,dpr=1):await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.5)
  async def choose(label,value):
   selector='[role=combobox][aria-label='+json.dumps(label)+']'
   await click('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
   await wait("!!document.querySelector('[role=option]')")
   await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+')')
  async def open_sidebar(value):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==value:await click('document.querySelector('+json.dumps('button[aria-label="'+('Expand sidebar' if value else 'Collapse sidebar')+'"]')+')')
  async def historical():
   await click('document.querySelector(".st-key-executive_historical_link a")');await wait("document.querySelector('h1')?.textContent==='Analisis Historis'")
  await size(1440,1600)
  await c.call('Page.navigate',url='http://127.0.0.1:8523/historical');await wait("!!document.querySelector('h1')");await c.evaluate('document.fonts.ready')
  reference=await c.evaluate("({viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},title:getComputedStyle(document.querySelector('h1')).fontSize,padding:getComputedStyle(document.querySelector('main>section')).padding,radius:getComputedStyle(document.querySelector('main>section')).borderRadius})")
  await photo('target-html-1440')
  await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
  for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
   await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
  await click('document.querySelector("[data-testid=stFormSubmitButton] button")');await wait("!!document.querySelector('.st-key-executive_historical_link a')")
  visual_only=os.getenv('BI_BMT_HISTORICAL_VISUAL_ONLY')=='1'
  await historical()
  if not visual_only:
   await wait("!!document.querySelector('.st-key-executive_historical_page [data-testid=stAlert]')")
   assert not await c.evaluate("!!document.querySelector('.hi-kpis')");await photo('historical-no-publication')
   # This fixture publication uses only the explicitly validated test database.
   publish_historical(cfg['candidate_id'],cfg['admin_id'],publish=True,connection_factory=factory)
   await click('document.querySelector(".st-key-executive_home_link a")');await wait("!!document.querySelector('.bmt-kpi')")
  await historical();await wait("!!document.querySelector('.hi-kpis')")
  expected=get_historical_summary(connection_factory=factory)
  def has_counts(n,on,late):return "[...document.querySelectorAll('.hi-kpis strong')].map(e=>e.textContent).join(',')==="+json.dumps(f'{n},{on},{late}')
  assert await c.evaluate(has_counts(expected['contracts'],expected['on_time'],expected['late']))
  await photo('historical-comparison-1440')
  if not visual_only:
   await choose('Tahun realisasi','2020');await wait(has_counts(5,1,4))
   await choose('Durasi kontrak','≤ 90 hari');await wait(has_counts(2,1,1))
   await choose('Nominal pembiayaan','Rp10.000.000–Rp50.000.000');await wait(has_counts(1,0,1))
   await click('[...document.querySelectorAll(".st-key-historical_filters button")].find(e=>e.textContent.includes("Reset Filter"))');await wait(has_counts(6,2,4))
   await choose('Tahun realisasi','2021');await choose('Nominal pembiayaan','> Rp50.000.000');await wait(has_counts(0,0,0))
   assert await c.evaluate("document.querySelector('.hi-summary').textContent.includes('—')")
   await photo('historical-empty')
   await click('[...document.querySelectorAll(".st-key-historical_filters button")].find(e=>e.textContent.includes("Reset Filter"))');await wait(has_counts(6,2,4))
  for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
   await size(w,h,dpr)
   for opened in (True,False):
    await open_sidebar(opened)
    m=await c.evaluate("""(()=>{let side=document.querySelector('[data-testid=stSidebar]').getBoundingClientRect(),main=document.querySelector('[data-testid=stMain]').getBoundingClientRect();let seen=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&!!hit&&(e.contains(hit)||hit.contains(e))};return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},sidebar:{x:side.x,width:side.width},main_x:main.x,overflow:document.documentElement.scrollWidth>innerWidth,logo:seen(document.querySelector('.bmt-brand img')),menu:seen(document.querySelector('.st-key-executive_historical_link a')),title:getComputedStyle(document.querySelector('h1')).fontSize,plot_height:document.querySelector('.hi-columns').getBoundingClientRect().height,padding:getComputedStyle(document.querySelector('.hi-chart')).padding,radius:getComputedStyle(document.querySelector('.hi-chart')).borderRadius}})()""")
    doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1');m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
    assert not m['overflow'] and m['plot_height']==280 and m['title']=='28px' and m['padding']=='24px' and m['radius']=='12px'
    assert await c.evaluate("(()=>{let a=document.querySelector('.hi-y-title').getBoundingClientRect(),b=document.querySelector('.hi-grid>div:last-child span').getBoundingClientRect();return a.bottom+3<=b.top})()"), 'Y-axis title overlaps highest tick'
    assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
    if opened:assert m['sidebar']['x']==0 and m['logo'] and m['menu']
    else:assert m['main_x']==0 and m['sidebar']['width']==0
    report.append(m);await photo(f'historical-{w}-'+('open' if opened else 'closed'))
    if opened:
     full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
     await size(w,max(full,h),dpr);await photo(f'historical-full-{w}');await size(w,h,dpr)
    print(f'Historical {w} '+('open' if opened else 'closed')+': passed',flush=True)
  if visual_only:
   (output/'visual-final.json').write_text(json.dumps({'reference':reference,'app':report,'y_axis_title_clear':True},indent=2));print('Final historical visual checks passed',flush=True);return
  await size(1440,900);await open_sidebar(True)
  for selector,target,name in (('.st-key-executive_home_link a','.bmt-kpi','home-regression'),('.st-key-executive_marketing_link a','.mk-root','marketing-regression'),('.st-key-executive_concentration_link a','.cn-root','concentration-regression')):
   await click('document.querySelector('+json.dumps(selector)+')');await wait('!!document.querySelector('+json.dumps(target)+')');await photo(name)
  await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))');await wait("!!document.querySelector('input[type=password]')");await photo('login-regression')
  (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'checks':{'no_publication':True,'filter_combination_reset':True,'empty_selection':True,'service_consistency':True,'navigation_regression':True,'logout':True}},indent=2));print('Historical browser checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
