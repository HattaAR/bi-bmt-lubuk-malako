"""Simulation through app.py/real Argon2id login, synthetic database only."""
import asyncio,base64,json,os
from decimal import Decimal
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
 cfg=json.loads(Path('tests/executive_visual_config.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
 secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  async def photo(name):
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False);(output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
  async def wait(expression):
   for _ in range(200):
    if await c.evaluate(expression):return
    await asyncio.sleep(.1)
   await photo('failed-state');raise AssertionError('Expected browser state: '+expression)
  async def click(expression):await c.evaluate(expression+'.click()');await asyncio.sleep(.4)
  async def mouse_click(selector):
   point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(selector)+').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
   await c.call('Input.dispatchMouseEvent',type='mousePressed',button='left',clickCount=1,**point)
   await c.call('Input.dispatchMouseEvent',type='mouseReleased',button='left',clickCount=1,**point)
  async def size(w,h,dpr=1):await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.6)
  async def fill(selector,value):
   await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.focus();e.select()})()')
   await c.call('Input.insertText',text=value)
   await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r',unmodifiedText='\r')
   await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13);await asyncio.sleep(.6)
  async def set_date():
   # Streamlit 1.66 uses editable day/month/year segments, not a text input.
   for part,value in (('day','31'),('month','01'),('year','2024')):
    selector='.st-key-sim_start [role=spinbutton][data-type='+part+']'
    await wait('!!document.querySelector('+json.dumps(selector)+')')
    await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
    for digit in value:
     await c.call('Input.dispatchKeyEvent',type='keyDown',key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),text=digit)
     await c.call('Input.dispatchKeyEvent',type='keyUp',key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit))
   await c.call('Input.dispatchKeyEvent',type='keyDown',key='Tab',windowsVirtualKeyCode=9)
   await c.call('Input.dispatchKeyEvent',type='keyUp',key='Tab',windowsVirtualKeyCode=9)
   await wait("document.querySelector('.st-key-sim_start input[type=date]')?.value==='2024-01-31'")
   # Commit the segmented field by leaving the whole date control, like a user.
   await mouse_click('.st-key-simulation_assumptions h2')
   await wait("document.querySelector('.st-key-sim_start [data-testid=stDateInputCalendarButton]')?.getAttribute('aria-expanded')==='false'")
   await asyncio.sleep(.8)
  async def choose(label,value):
   selector='[role=combobox][aria-label='+json.dumps(label)+']'
   await wait('!!document.querySelector('+json.dumps(selector)+')')
   await click('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
   await wait("!!document.querySelector('[role=option]')")
   await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+')')
  async def opened(value):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==value:await click('document.querySelector('+json.dumps('button[aria-label="'+('Expand sidebar' if value else 'Collapse sidebar')+'"]')+')')
  async def calculate(n=12):
   await fill('.st-key-sim_months input',str(n));await set_date()
   await click('[...document.querySelectorAll(".st-key-simulation_assumptions button")].find(e=>e.textContent.includes("Hitung Simulasi"))')
   await wait('document.querySelectorAll(".sm-schedule tbody tr").length==='+str(n))
   rows=await c.evaluate("[...document.querySelectorAll('.sm-schedule tbody tr')].map(e=>({date:e.children[1].textContent,principal:e.children[2].textContent,balance:e.children[3].textContent}))")
   money=lambda s:Decimal(s.replace('Rp','').replace('.','').replace(',','.'))
   total=sum(money(r['principal']) for r in rows)
   principal=await c.evaluate("document.querySelector('.st-key-simulation_assumptions input[aria-label=\"Pokok yang disimulasikan\"]').value")
   assert total==money(principal) and money(rows[-1]['balance'])==0
   if n==3:assert [r['date'] for r in rows]==['31-01-2024','29-02-2024','31-03-2024']
   return rows
  await size(1440,1900)
  await c.call('Page.navigate',url='http://127.0.0.1:8523/simulation');await wait("document.querySelector('h1')?.textContent.includes('Simulasi')");await c.evaluate('document.fonts.ready');await photo('target-html-1440')
  reference=await c.evaluate("({viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},title:getComputedStyle(document.querySelector('h1')).fontSize})")
  await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
  for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
   await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
  await click('document.querySelector("[data-testid=stFormSubmitButton] button")');await wait("!!document.querySelector('.st-key-executive_simulation_link a')")
  visual_only=os.getenv('BI_BMT_SIMULATION_VISUAL_ONLY')=='1'
  if visual_only:
   await click('document.querySelector(".st-key-executive_simulation_link a")');await wait("!!document.querySelector('.st-key-sim_code')")
   await choose('Kontrak pembiayaan',cfg['code']);await wait("!!document.querySelector('.st-key-sim_start input[type=date]')")
  else:
   # Actual monitoring detail, then its native simulation action.
   await click('document.querySelector(".st-key-executive_monitoring_link a")');await wait("!!document.querySelector('.pm-table')")
   await click('document.querySelector("button[data-detail='+cfg['code']+']")');await wait("!!document.querySelector('[role=dialog]')")
   await wait('[...document.querySelectorAll("[role=dialog] button")].some(e=>e.textContent.includes("Simulasikan Pokok"))')
   await click('[...document.querySelectorAll("[role=dialog] button")].find(e=>e.textContent.includes("Simulasikan Pokok"))')
   await wait("!!document.querySelector('.sm-contract')")
   assert await c.evaluate("document.querySelector('.sm-contract').textContent.includes("+json.dumps(cfg['code'])+")")
   assert not await c.evaluate("!!document.querySelector('.sm-schedule')")
   await wait("!!document.querySelector('.st-key-sim_start input[type=date]')")
   # Missing date is rejected, no sample or fabricated result.
   await click('[...document.querySelectorAll(".st-key-simulation_assumptions button")].find(e=>e.textContent.includes("Hitung Simulasi"))')
   await wait("!!document.querySelector('.st-key-simulation_assumptions [data-testid=stAlert]')")
   assert not await c.evaluate("!!document.querySelector('.sm-schedule')")
   rows=await calculate(3)
   assert await c.evaluate("document.querySelectorAll('.st-key-simulation_comparison tbody tr[data-selected=true]').length===1")
   await fill('.st-key-sim_months input','6');await wait("!document.querySelector('.sm-schedule')")
   await calculate(6)
   await choose('Kontrak pembiayaan',cfg['zero_code']);await wait("!document.querySelector('.sm-schedule')")
   await calculate(12)
   assert await c.evaluate("[...document.querySelectorAll('.sm-schedule tbody tr')].every(e=>e.children[2].textContent==='Rp0,00' && e.children[3].textContent==='Rp0,00')")
   await photo('simulation-zero')
   await choose('Kontrak pembiayaan',cfg['code']);await wait("!document.querySelector('.sm-schedule')")
   await calculate(12)
   await click('[...document.querySelectorAll(".st-key-simulation_assumptions button")].find(e=>e.textContent.includes("Reset"))')
   await wait("!document.querySelector('.sm-schedule') && document.querySelector('.st-key-sim_start input[type=date]')?.value===''")
  await calculate(12);await photo('simulation-comparison-1440')
  print('Simulation screenshot scenario prepared' if visual_only else 'Simulation detail, calendar, rounding, zero, invalidation and reset interactions: passed',flush=True)
  for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
   await size(w,h,dpr)
   for is_open in (True,False):
    await opened(is_open)
    m=await c.evaluate("""(()=>{let rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,right:r.right,bottom:r.bottom}},side=rect(document.querySelector('[data-testid=stSidebar]')),main=rect(document.querySelector('[data-testid=stMain]')),left=rect(document.querySelector('.st-key-simulation_assumptions')),right=rect(document.querySelector('.st-key-simulation_results'));let seen=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&!!hit&&(e.contains(hit)||hit.contains(e))};return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth,sidebar:side,main_x:main.x,left,right,logo:seen(document.querySelector('.bmt-brand img')),menu:seen(document.querySelector('.st-key-executive_simulation_link a')),title:getComputedStyle(document.querySelector('h1')).fontSize,padding:getComputedStyle(document.querySelector('.st-key-simulation_assumptions')).padding,radius:getComputedStyle(document.querySelector('.st-key-simulation_assumptions')).borderRadius}})()""")
    doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1');m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
    assert not m['overflow'] and m['title']=='28px' and m['padding']=='24px' and m['radius']=='12px'
    assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
    m['slider_thumb_color']=await c.evaluate("getComputedStyle(document.querySelector('[data-testid=stSliderThumbValue]').parentElement).backgroundColor")
    assert m['slider_thumb_color']=='rgb(15, 118, 110)'
    m['slider_track']=await c.evaluate("getComputedStyle(document.querySelector('.st-key-sim_month_slider [role=group] > div[data-orientation=horizontal] > div:first-child')).backgroundImage")
    assert 'rgb(15, 118, 110)' in m['slider_track'] and 'rgb(226, 232, 240)' in m['slider_track'] and '31.4286%' in m['slider_track']
    if is_open:assert m['sidebar']['x']==0 and m['logo'] and m['menu']
    else:assert m['main_x']==0 and m['sidebar']['width']==0
    if w==982 and is_open:
     print('Narrow layout: '+json.dumps(m),flush=True)
     await photo('simulation-982-diagnostic')
     assert abs(m['left']['x']-m['right']['x'])<=1 and m['right']['y']>=m['left']['bottom']
    report.append(m);await photo(f'simulation-{w}-'+('open' if is_open else 'closed'))
    if is_open:
     full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
     await size(w,max(h,full),dpr);await photo(f'simulation-full-{w}');await size(w,h,dpr)
    print(f'Simulation {w} '+('open' if is_open else 'closed')+': passed',flush=True)
  await size(1440,900);await opened(True)
  for selector,target,name in (('.st-key-executive_home_link a','.bmt-kpi','home-regression'),('.st-key-executive_marketing_link a','.mk-root','marketing-regression'),('.st-key-executive_monitoring_link a','.pm-table','monitoring-regression')):
   await click('document.querySelector('+json.dumps(selector)+')');await wait('!!document.querySelector('+json.dumps(target)+')');await photo(name)
  await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))');await wait("!!document.querySelector('input[type=password]')");await photo('login-regression')
  (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'mode':'visual_only' if visual_only else 'full','checks':{'monitoring_detail_navigation':None if visual_only else True,'invalid_input':None if visual_only else True,'calendar_and_total':True,'zero_outstanding':None if visual_only else True,'input_contract_invalidation':None if visual_only else True,'reset':None if visual_only else True,'alternatives':True,'regressions':True,'logout':True}},indent=2));print('Simulation browser checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
