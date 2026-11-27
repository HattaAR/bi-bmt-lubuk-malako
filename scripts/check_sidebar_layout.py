"""Native sidebar regression on real app.py + dedicated test database."""
import asyncio,base64,json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver
from debug_executive_session import METRICS

async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId'];await c.call('Page.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
  async def wait(selector):
   for _ in range(250):
    if await c.evaluate('!!document.querySelector('+json.dumps(selector)+')'): return
    await asyncio.sleep(.1)
   raise RuntimeError('View did not render')
  async def login():
   await wait('input[type=password]');await asyncio.sleep(1)
   for sel,val in (('input[aria-label="Username"]',secret['username']),('input[type=password]',secret['password'])):
    await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=val)
   await c.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
   await wait('.bmt-kpi');await asyncio.sleep(1)
  async def size(w,h,dpr):
   await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.8)
  async def toggle(opened):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==opened:
    label='Expand sidebar' if opened else 'Collapse sidebar'
    await c.evaluate('document.querySelector('+json.dumps('button[aria-label="'+label+'"]')+').click()');await asyncio.sleep(.7)
  async def record(name,opened=None):
   m=await c.evaluate(METRICS)
   m.update(await c.evaluate('''(()=>{const main=document.querySelector('[data-testid=stMain]'),f=document.querySelector('.st-key-executive_filters'); const r=f.getBoundingClientRect(); const visible=e=>{if(!e)return false;const b=e.getBoundingClientRect();let hit=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return b.x>=0&&b.right<=innerWidth&&b.y>=0&&b.bottom<=innerHeight&&!!hit&&(e.contains(hit)||hit.contains(e))};return {main_x:main.getBoundingClientRect().x,filter_x:r.x,filter_width:r.width,overflow:document.documentElement.scrollWidth>innerWidth,collapsed:document.querySelector('[data-testid=stSidebar]').dataset.collapsed,logo_visible:visible(document.querySelector('.bmt-brand img')),menu_visible:visible(document.querySelector('.st-key-executive_home_link a')),expand_visible:visible(document.querySelector('button[aria-label="Expand sidebar"]'))}})()'''))
   m['stage']=name;report.append(m);(output/'sidebar-measurements.json').write_text(json.dumps(report,indent=2))
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
   if opened is True:assert m['logo_visible'] and m['menu_visible'] and m['logo_loaded'], 'Sidebar content invisible'
   if opened is False:assert abs(m['main_x'])<1 and m['filter_x']<=33 and m['expand_visible'], 'Collapsed sidebar reserves space or opener hidden'
   if opened is not None:
    assert not m['overflow'] and not m['login_css']
    assert await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters [role=combobox]')].every(e=>e.getBoundingClientRect().right<=e.closest('[data-testid=stColumn]').getBoundingClientRect().right+1)"), 'Filter exceeds its column'
    assert all(card['width']>=250 or m['viewport']['width']<500 for card in m['cards']), 'KPI cards squeezed'
    assert all(card['x']>=0 and card['x']+card['width']<=m['viewport']['width']+1 for card in m['cards']), 'KPI outside viewport'
   return m
  await size(982,776,1.25);await c.call('Page.navigate',url=url);await login();await toggle(False)
  # Reproduce the former width rule in this isolated browser only, then remove it.
  await c.evaluate('''(()=>{let s=document.createElement('style');s.id='old-sidebar-rule';s.textContent='body:has(.st-key-executive_home) [data-testid=stSidebar][data-collapsed=true]{width:300px!important;min-width:300px!important}';document.body.append(s)})()''');await asyncio.sleep(.6)
  before=await record('before-982-collapsed');assert before['filter_x']>300 and before['sidebar']['x']<0, 'Original defect not reproduced'
  await c.evaluate("document.getElementById('old-sidebar-rule').remove()");await asyncio.sleep(.6)
  await record('after-982-collapsed',False);await toggle(True);await record('after-982-open',True);await toggle(False)
  await c.call('Page.reload');await login();await toggle(False);await record('after-982-refresh',False)
  for w,h,dpr in ((1366,768,1),(1440,900,1),(390,844,1.25)):
   await size(w,h,dpr);await toggle(True);await record(f'after-{w}-open',True);await toggle(False);await record(f'after-{w}-closed',False)
  await size(1440,900,1);await toggle(True)
  await c.evaluate("[...document.querySelectorAll('.st-key-executive_sidebar button')].find(b=>b.textContent.includes('Keluar')).click()");await asyncio.sleep(2);await login();await record('after-logout-login',True)
  print(json.dumps([{k:m[k] for k in ('stage','viewport','sidebar','main_x','filter_x','logo_visible','menu_visible','expand_visible')} for m in report],indent=2))
if __name__=='__main__':driver.check=check;driver.main()
