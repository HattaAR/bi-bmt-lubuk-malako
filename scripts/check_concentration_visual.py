"""Actual app.py browser checks and matched reference comparison, test DB only."""
import asyncio
import base64
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
  async def photo(name):
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
  async def wait(expression):
   for _ in range(200):
    if await c.evaluate(expression):return
    await asyncio.sleep(.1)
   await photo('failed-state');raise AssertionError('Expected browser state: '+expression)
  async def click(expression):
   await c.evaluate(expression+'.click()');await asyncio.sleep(.4)
  async def size(w,h,dpr=1):
   await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.6)
  async def choose(label,value):
   selector='[role=combobox][aria-label='+json.dumps(label)+']'
   await click('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
   await wait("!!document.querySelector('[role=option]')")
   await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(value)+'))')
  async def open_sidebar(value):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==value:await click('document.querySelector('+json.dumps('button[aria-label="'+('Expand sidebar' if value else 'Collapse sidebar')+'"]')+')')
  async def reset():
   await click('[...document.querySelectorAll(".st-key-concentration_filters button")].find(e=>e.textContent.includes("Reset filter"))')
   await wait("document.querySelector('.cn-hero').textContent.includes('20 kontrak dalam cakupan data') && document.querySelectorAll('.cn-details tbody tr').length===4 && document.querySelector('.cn-root').dataset.metric==='outstanding'")
  async def geometry():
   result=await c.evaluate("""(()=>{let root=document.querySelector('.cn-treemap').getBoundingClientRect(),items=[...document.querySelectorAll('.cn-tile')].map(e=>{let r=e.getBoundingClientRect();return {id:e.dataset.pick,weight:Number(e.dataset.weight),x:r.x,y:r.y,width:r.width,height:r.height}});return {root:{x:root.x,y:root.y,width:root.width,height:root.height},items}})()""")
   area=sum(r['width']*r['height'] for r in result['items']);weight=sum(r['weight'] for r in result['items'])
   for r in result['items']:assert abs(r['width']*r['height']/area-r['weight']/weight)<.003, 'Treemap area not proportional'
   return result
  async def measure(stage,opened):
   m=await c.evaluate("""(()=>{let side=document.querySelector('[data-testid=stSidebar]').getBoundingClientRect(),main=document.querySelector('[data-testid=stMain]').getBoundingClientRect(),table=document.querySelector('.cn-table-scroll').getBoundingClientRect(),h=document.querySelector('h1'),input=document.querySelector('[role=combobox][aria-label=Marketing]');let visible=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&!!hit&&(e.contains(hit)||hit.contains(e))};return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth,sidebar:{x:side.x,width:side.width},main_x:main.x,logo_visible:visible(document.querySelector('.bmt-brand img')),menu_visible:visible(document.querySelector('.st-key-executive_concentration_link a')),title_size:getComputedStyle(h).fontSize,marketing:input.value||input.placeholder,treemap_height:document.querySelector('.cn-treemap').getBoundingClientRect().height,padding:getComputedStyle(document.querySelector('.cn-distribution')).padding,radius:getComputedStyle(document.querySelector('.cn-distribution')).borderRadius,table_right:table.right}})()""")
   doc=await c.call('DOM.getDocument');n=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1');m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=n['nodeId']))['fonts'];m['stage']=stage
   assert not m['overflow'] and m['table_right']<=m['viewport']['width']+1
   assert m['title_size']=='26px' and m['treemap_height']==320 and m['padding']=='24px'
   assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
   if opened:assert m['sidebar']['x']==0 and m['logo_visible'] and m['menu_visible']
   else:assert m['main_x']==0 and m['sidebar']['width']==0
   m['treemap_geometry']=await geometry();report.append(m);await photo(stage);print(stage+': passed',flush=True)
  await size(1440,1700)
  await c.call('Page.navigate',url='http://127.0.0.1:8523/concentration');await wait("!!document.querySelector('#treemap-container')");await c.evaluate('document.fonts.ready');await asyncio.sleep(.5)
  reference=await c.evaluate("({viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},title:getComputedStyle(document.querySelector('h1')).fontSize,treemap_height:document.querySelector('#treemap-container').getBoundingClientRect().height,padding:getComputedStyle(document.querySelector('#treemap-container').parentElement).padding})")
  assert reference['title']=='26px' and reference['treemap_height']==320;await photo('target-html-1440')
  await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
  for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
   await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
  await click('document.querySelector("[data-testid=stFormSubmitButton] button")');await wait("!!document.querySelector('.st-key-executive_concentration_link a')")
  await click('document.querySelector(".st-key-executive_concentration_link a")');await wait("document.querySelectorAll('.cn-tile').length===4")
  await c.evaluate('document.fonts.ready');await measure('concentration-comparison-1440',True)
  before=await c.evaluate("document.querySelector('.cn-details tfoot').textContent")
  await click('document.querySelector(".cn-tile")');assert await c.evaluate("document.querySelectorAll('.cn-details tr[data-selected=true]').length===1")
  assert await c.evaluate("document.querySelector('.cn-details tfoot').textContent")==before
  await click('document.querySelector(".cn-clear")');assert await c.evaluate("document.querySelector('.cn-clear').hidden")
  await click('document.querySelector("[data-metric=contracts]")');await wait("document.querySelector('.cn-root').dataset.metric==='contracts'")
  assert await c.evaluate("document.querySelector('.cn-hero').textContent.includes('jumlah kontrak terbesar')")
  await geometry()
  await choose('Kelompokkan berdasarkan','Marketing');await wait("document.querySelectorAll('.cn-details tbody tr').length===2")
  await choose('Marketing','Marketing sintetis A');await wait("document.querySelector('.cn-hero').textContent.includes('10 kontrak dalam cakupan data')")
  await choose('Sektor','Pertanian/Perkebunan');await wait("document.querySelector('.cn-hero').textContent.includes('6 kontrak dalam cakupan data')")
  # Scope navigation uses the actual CCv2 trigger; monitor must show every contract.
  await click('document.querySelector(".cn-details [data-open]")');await wait("!!document.querySelector('.pm-table')")
  assert await c.evaluate("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('6 kontrak')")
  await click('document.querySelector(".st-key-executive_concentration_link a")');await wait("!!document.querySelector('.cn-root')");await reset()
  for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
   await size(w,h,dpr)
   for opened in (True,False):
    await open_sidebar(opened);await measure(f'concentration-{w}-'+('open' if opened else 'closed'),opened)
    if opened:
     full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
     await size(w,max(h,full),dpr);await photo(f'concentration-full-{w}');await size(w,h,dpr)
  await size(1440,900);await open_sidebar(True)
  for selector,target,name in (('.st-key-executive_home_link a','.bmt-kpi','home-regression'),('.st-key-executive_quality_link a','.qp-root','quality-regression'),('.st-key-executive_monitoring_link a','.pm-table','monitoring-regression')):
   await click('document.querySelector('+json.dumps(selector)+')');await wait('!!document.querySelector('+json.dumps(target)+')');await photo(name)
  await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))');await wait("!!document.querySelector('input[type=password]')")
  assert not await c.evaluate("!!document.querySelector('.cn-root')");await photo('login-regression')
  (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'checks':{'metric_toggle':True,'highlight_preserves_totals':True,'filters_reset':True,'proportional_area':True,'group_drilldown':True,'previous_page_navigation':True,'logout':True}},indent=2));print('Concentration browser checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
