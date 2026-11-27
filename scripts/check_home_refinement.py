"""Matched-viewport target comparison with actual platform-font verification."""
import asyncio,base64,json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver
async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId'];await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
  async def wait(selector):
   for _ in range(250):
    if await c.evaluate('!!document.querySelector('+json.dumps(selector)+')'):return
    await asyncio.sleep(.1)
   raise RuntimeError('View not rendered')
  async def font(selector):
   doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector=selector)
   return (await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
  async def photo(name):
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
  await c.call('Emulation.setDeviceMetricsOverride',width=1508,height=1600,deviceScaleFactor=1,mobile=False)
  await c.call('Page.navigate',url='http://127.0.0.1:8523/reference');await wait('[data-purpose=top-kpi-summary]');await c.evaluate('document.fonts.ready');await asyncio.sleep(1)
  reference=await c.evaluate("(()=>{let h=document.querySelector('h1'),v=document.querySelector('[data-purpose=top-kpi-summary] h2');return {h1:{font:getComputedStyle(h).fontFamily,size:getComputedStyle(h).fontSize,weight:getComputedStyle(h).fontWeight},kpi:{size:getComputedStyle(v).fontSize,weight:getComputedStyle(v).fontWeight},viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale}}})()")
  reference['platform_fonts']=await font('h1')
  reference['cards']=await c.evaluate("[...document.querySelectorAll('[data-purpose=top-kpi-summary] article')].map(e=>({height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width,padding:getComputedStyle(e).padding,shadow:getComputedStyle(e).boxShadow}))")
  await photo('target-html-1508')
  assert reference['h1']['size']=='24px' and reference['kpi']['size']=='30px', 'Reference renderer failed'
  await c.call('Page.navigate',url=url);await wait('input[type=password]');await asyncio.sleep(1)
  for sel,val in (('input[aria-label="Username"]',secret['username']),('input[type=password]',secret['password'])):
   await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=val)
  await c.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()");await wait('.bmt-kpi');await c.evaluate('document.fonts.ready');await asyncio.sleep(1)
  (output/'filter-dom.txt').write_text(await c.evaluate("document.querySelector('.st-key-executive_filters [role=combobox]').parentElement.parentElement.outerHTML"),encoding='utf-8')
  async def measure(name):
   m=await c.evaluate("""(()=>{const rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};const h=document.querySelector('h1'),v=document.querySelector('.bmt-kpi-value'),root=document.querySelector('.st-key-executive_home');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},h1:{font:getComputedStyle(h).fontFamily,size:getComputedStyle(h).fontSize,weight:getComputedStyle(h).fontWeight},kpi:{font:getComputedStyle(v).fontFamily,size:getComputedStyle(v).fontSize,weight:getComputedStyle(v).fontWeight},cards:[...document.querySelectorAll('.bmt-kpi')].map(rect),filters:[...document.querySelectorAll('.st-key-executive_filters [role=combobox]')].map(rect),last_is_table:!!root.lastElementChild.querySelector('.bmt-table-footer'),expanders:root.querySelectorAll('[data-testid=stExpander]').length,policy:!!document.querySelector('.bmt-policy'),overflow:document.documentElement.scrollWidth>innerWidth,sidebar:rect(document.querySelector('[data-testid=stSidebar]'))}})()""")
   m['stage']=name;m['platform_fonts']=await font('h1');m['kpi_fonts']=await font('.bmt-kpi-value');report.append(m)
   m['sidebar_fonts']=await font('.bmt-brand strong')
   m['table_fonts']=await font('.bmt-review-table td:nth-child(4)')
   (output/'visual-measurements.json').write_text(json.dumps({'reference':reference,'app':report},indent=2))
   assert not m['overflow'] and m['last_is_table'] and not m['expanders'] and not m['policy']
   assert m['h1']['size']==reference['h1']['size'] and m['kpi']['size']==reference['kpi']['size']
   assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['platform_fonts']), 'Font fallback'
   for key in ('kpi_fonts','sidebar_fonts','table_fonts'):
    assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m[key]), 'Font fallback in '+key
   for r in m['cards']+m['filters']:assert r['x']>=0 and r['right']<=m['viewport']['width']+1
   await photo(name)
  await measure('app-full-1508')
  await c.call('Emulation.setDeviceMetricsOverride',width=982,height=776,deviceScaleFactor=1.25,mobile=False);await asyncio.sleep(.8)
  # Preserve native sidebar behavior; measure both available-content widths.
  for opened in (False,True):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==opened:
    label='Expand sidebar' if opened else 'Collapse sidebar';await c.evaluate('document.querySelector('+json.dumps('button[aria-label="'+label+'"]')+').click()');await asyncio.sleep(.6)
   await measure('app-982-'+('open' if opened else 'closed'))
  await c.call('Emulation.setDeviceMetricsOverride',width=982,height=2000,deviceScaleFactor=1.25,mobile=False);await asyncio.sleep(.7);await photo('app-full-982')
  print(json.dumps({'reference':reference,'app':[{k:m[k] for k in ('stage','viewport','h1','kpi','platform_fonts','last_is_table')} for m in report]},indent=2))
if __name__=='__main__':driver.check=check;driver.main()
