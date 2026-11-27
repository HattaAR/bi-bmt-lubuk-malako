"""Direct app.py diagnostic: real synthetic login, refresh, logout/login, measured DOM."""
import asyncio,json,base64
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver
METRICS=r'''(()=>{const r=e=>{if(!e)return null;let b=e.getBoundingClientRect(),s=getComputedStyle(e);return {x:b.x,y:b.y,width:b.width,height:b.height,display:s.display,visibility:s.visibility,opacity:s.opacity,contentVisibility:s.contentVisibility}};const one=s=>document.querySelector(s);const logo=one('.bmt-brand img'), menu=one('.st-key-executive_home_link a');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},sidebar:r(one('[data-testid=stSidebar]')),content:r(one('.st-key-executive_sidebar')),logo:r(logo),logo_loaded:logo?.complete&&logo?.naturalWidth>0,menu:r(menu),menu_text:menu?.innerText,login_css:document.body.matches(':has(.st-key-bmt_login)'),cards:[...document.querySelectorAll('.bmt-kpi')].map(r),ancestors:logo?[...(()=>{let a=[],e=logo;while(e){a.push(e);e=e.parentElement}return a})()].map(e=>({tag:e.tagName,testid:e.dataset.testid,...r(e)})):[]}})()'''
async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as websocket:
  c=driver.CDP(websocket); t=await c.call('Target.createTarget',url='about:blank'); a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId'];await c.call('Page.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text())
  async def wait(selector):
   for _ in range(250):
    if await c.evaluate('!!document.querySelector('+json.dumps(selector)+')'):return
    await asyncio.sleep(.1)
   raise RuntimeError('Expected view not rendered')
  async def login():
   await wait('.st-key-bmt_login input[type=password]')
   await asyncio.sleep(1)
   for selector,value in (('input[aria-label="Username"]',secret['username']),('input[type=password]',secret['password'])):
    await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
   await c.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
   await wait('.bmt-kpi');await asyncio.sleep(2)
  await c.call('Emulation.setDeviceMetricsOverride',width=1508,height=1600,deviceScaleFactor=1,mobile=False)
  await c.call('Page.navigate',url=url);await login()
  report=[]
  async def record(name):
   m=await c.evaluate(METRICS);m['stage']=name;report.append(m)
   (output/'direct-app-diagnostics.json').write_text(json.dumps(report,indent=2))
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
   assert m['logo_loaded'] and m['logo'] and m['menu'] and m['logo']['width']>0 and m['menu']['width']>0
   assert all(a['display']!='none' and a['visibility']!='hidden' and a['opacity']!='0' for a in m['ancestors'])
   return m
  await record('direct-after-login')
  await c.call('Page.reload');await wait('.st-key-bmt_login input');await login();await record('direct-after-refresh-login')
  await c.evaluate("[...document.querySelectorAll('.st-key-executive_sidebar button')].find(b=>b.textContent.includes('Keluar')).click()")
  await asyncio.sleep(2)
  await login();await record('direct-after-logout-login')
  await c.call('Emulation.setDeviceMetricsOverride',width=1536,height=780,deviceScaleFactor=1.25,mobile=False);await asyncio.sleep(1);await record('direct-125-percent')
  print(json.dumps([{k:v for k,v in m.items() if k!='ancestors'} for m in report],indent=2))
if __name__=='__main__':driver.check=check;driver.main()
