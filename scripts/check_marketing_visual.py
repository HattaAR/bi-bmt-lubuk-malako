"""Actual app.py login and marketing checks; synthetic DB, PC viewports only."""
import asyncio
import base64
import json
import os
from decimal import Decimal
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
 async with connect(ws_url,max_size=10000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank');a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  secret=json.loads(Path('tests/.login-browser-secret.json').read_text());report=[]
  expected=json.loads(Path('tests/marketing-browser-expected.log').read_text())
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
   await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+')')
  async def open_sidebar(value):
   collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
   if collapsed==value:await click('document.querySelector('+json.dumps('button[aria-label="'+('Expand sidebar' if value else 'Collapse sidebar')+'"]')+')')
  async def reset():
   await click('[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset filter"))')
   await wait("document.querySelectorAll('.mk-details tbody tr').length===4 && document.querySelector('.mk-root').dataset.metric==='npf'")
  async def finish_auth():
   await c.call('Page.reload');await wait("!!document.querySelector('input[type=password]')")
   assert not await c.evaluate("!!document.querySelector('.mk-root')")
   await asyncio.sleep(.7)
   # Protected pages are unregistered while anonymous; Streamlit may show its own modal.
   dialog=await c.evaluate("!!document.querySelector('[role=dialog]')")
   if dialog:
    await c.call('Input.dispatchKeyEvent',type='keyDown',key='Escape',windowsVirtualKeyCode=27)
    await c.call('Input.dispatchKeyEvent',type='keyUp',key='Escape',windowsVirtualKeyCode=27)
    await asyncio.sleep(.3)
    assert not await c.evaluate("!!document.querySelector('[role=dialog]')")
   for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
    await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
    assert await c.evaluate('document.activeElement===document.querySelector('+json.dumps(selector)+')')
    await c.call('Input.insertText',text=value)
   await click('document.querySelector("[data-testid=stFormSubmitButton] button")');await wait("!!document.querySelector('.st-key-executive_marketing_link a')")
   await click('document.querySelector(".st-key-executive_marketing_link a")');await wait("!!document.querySelector('.mk-root')")
   await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))');await wait("!!document.querySelector('input[type=password]')")
   assert not await c.evaluate("!!document.querySelector('.mk-root')")
   await photo('login-regression')
   return {'anonymous_refresh_blocks_marketing':True,'streamlit_dialog_dismissed':dialog,'relogin':True,'logout':True}
  async def measure(stage,opened):
   m=await c.evaluate("""(()=>{let side=document.querySelector('[data-testid=stSidebar]').getBoundingClientRect(),main=document.querySelector('[data-testid=stMain]').getBoundingClientRect(),table=document.querySelector('.mk-table-scroll').getBoundingClientRect(),h=document.querySelector('h1');let visible=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&!!hit&&(e.contains(hit)||hit.contains(e))};return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth,sidebar:{x:side.x,width:side.width},main_x:main.x,logo_visible:visible(document.querySelector('.bmt-brand img')),menu_visible:visible(document.querySelector('.st-key-executive_marketing_link a')),title_size:getComputedStyle(h).fontSize,plot_height:document.querySelector('.mk-plot').getBoundingClientRect().height,padding:getComputedStyle(document.querySelector('.mk-distribution')).padding,radius:getComputedStyle(document.querySelector('.mk-distribution')).borderRadius,table_right:table.right,graph_right:document.querySelector('.mk-plot').getBoundingClientRect().right}})()""")
   doc=await c.call('DOM.getDocument');n=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1');m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=n['nodeId']))['fonts'];m['stage']=stage
   assert not m['overflow'] and m['table_right']<=m['viewport']['width']+1
   assert m['title_size']=='26px' and m['plot_height']==260 and m['padding']=='24px' and m['radius']=='12px'
   assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
   if opened:assert m['sidebar']['x']==0 and m['logo_visible'] and m['menu_visible']
   else:assert m['main_x']==0 and m['sidebar']['width']==0
   assert await c.evaluate("[...document.querySelectorAll('.mk-chart-row')].every(e=>{let a=e.querySelector('.mk-row-name').getBoundingClientRect(),b=e.querySelector('.mk-track').getBoundingClientRect();return a.right<=b.left+1})")
   report.append(m);await photo(stage);print(stage+': passed',flush=True)
  await size(1440,1600)
  await c.call('Page.navigate',url='http://127.0.0.1:8523/marketing');await wait("!!document.querySelector('#dotplot-chart-area')");await c.evaluate('document.fonts.ready');await asyncio.sleep(.5)
  reference=await c.evaluate("({viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},title:getComputedStyle(document.querySelector('h1')).fontSize,plot_height:document.querySelector('#dotplot-chart-area>div').getBoundingClientRect().height,padding:getComputedStyle(document.querySelector('#dotplot-chart-area').parentElement).padding,radius:getComputedStyle(document.querySelector('#dotplot-chart-area').parentElement).borderRadius})")
  assert reference['title']=='26px' and reference['plot_height']==260;await photo('target-html-1440')
  await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
  for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
   await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
  await click('document.querySelector("[data-testid=stFormSubmitButton] button")');await wait("!!document.querySelector('.st-key-executive_marketing_link a')")
  await click('document.querySelector(".st-key-executive_marketing_link a")');await wait("document.querySelectorAll('.mk-chart-row').length===4")
  if os.getenv('BI_BMT_MARKETING_AUTH_ONLY')=='1':
   await size(1440,900)
   (output/'auth-checks.json').write_text(json.dumps(await finish_auth(),indent=2))
   print('Targeted refresh, relogin and logout checks passed',flush=True);return
  await c.evaluate('document.fonts.ready');await measure('marketing-comparison-1440',True)
  # Compare real rendered counts/values with service snapshot, no screenshot example values.
  rendered=await c.evaluate("[...document.querySelectorAll('.mk-chart-row')].map(e=>({id:e.dataset.pick,value:e.dataset.value}))")
  byid={str(g['id']):g for g in expected['groups']}
  assert all(Decimal(e['value'])==Decimal(byid[e['id']]['kpis']['npf_percent']) for e in rendered)
  before=await c.evaluate("document.querySelector('.mk-details tfoot').textContent")
  await click('document.querySelector(".mk-chart-row")');assert await c.evaluate("document.querySelectorAll('.mk-details tr[data-selected=true]').length===1")
  assert await c.evaluate("document.querySelector('.mk-details tfoot').textContent")==before
  await click('document.querySelector(".mk-clear")');assert await c.evaluate("document.querySelector('.mk-clear').hidden")
  await c.evaluate("""(()=>{window.__mkKeys=[];let b=document.querySelector('button[data-metric=arrears]');for(let type of ['keydown','keyup','click'])b.addEventListener(type,e=>window.__mkKeys.push({type:e.type,key:e.key,keyCode:e.keyCode,trusted:e.isTrusted}));b.focus()})()""")
  await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter');await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter')
  await asyncio.sleep(.5)
  keyboard_diagnosis=await c.evaluate('({events:window.__mkKeys,metric:document.querySelector(".mk-root").dataset.metric})')
  print('Initial keyboard diagnostic: '+json.dumps(keyboard_diagnosis),flush=True)
  # Chrome native button activation needs the virtual key, as in the existing Tab checks.
  await c.evaluate('document.querySelector("button[data-metric=arrears]").focus()')
  await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r',unmodifiedText='\r')
  await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13)
  await asyncio.sleep(1)
  print('Native activation diagnostic: '+json.dumps(await c.evaluate('({events:window.__mkKeys,metric:document.querySelector(".mk-root").dataset.metric,handler:String(document.querySelector("button[data-metric=arrears]").onclick)})')),flush=True)
  await wait("document.querySelectorAll('.mk-bar').length===4 && document.querySelector('.mk-root').dataset.metric==='arrears'")
  keyboard_result=await c.evaluate('({events:window.__mkKeys,metric:document.querySelector(".mk-root").dataset.metric})')
  assert any(e['type']=='click' and e['trusted'] for e in keyboard_result['events'])
  print('Keyboard activation passed: '+json.dumps(keyboard_result),flush=True)
  rendered=await c.evaluate("[...document.querySelectorAll('.mk-chart-row')].map(e=>({id:e.dataset.pick,value:e.dataset.value}))")
  assert all(Decimal(e['value'])==Decimal(byid[e['id']]['kpis']['overdue_principal']) for e in rendered)
  await photo('marketing-arrears')
  if os.getenv('BI_BMT_MARKETING_AXIS_ONLY')=='1':
   axes=[]
   for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
    await size(w,h,dpr);await open_sidebar(True)
    labels=await c.evaluate("[...document.querySelectorAll('.mk-axis>span')].map(e=>{let r=document.createRange();r.selectNodeContents(e);let b=r.getBoundingClientRect();return {text:e.textContent,left:b.left,right:b.right}})")
    axes.append({'width':w,'labels':labels});await photo(f'marketing-arrears-{w}')
    print('Bar axis labels: '+json.dumps(axes[-1]),flush=True)
    assert all(a['right']+4<=b['left'] for a,b in zip(labels,labels[1:])), 'Bar axis labels overlap'
    full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
    await size(w,max(h,full),dpr);await photo(f'marketing-arrears-full-{w}')
   (output/'axis-checks.json').write_text(json.dumps(axes,indent=2));print('Bar axis checks passed',flush=True);return
  await choose('Marketing','Marketing Uji A');await wait("document.querySelectorAll('.mk-details tbody tr').length===1")
  await choose('Sektor','Sektor Uji I');await wait("document.querySelector('.mk-details tbody tr').children[1].textContent==='3'")
  await click('document.querySelector(".mk-details [data-open]")');await wait("!!document.querySelector('.pm-table')")
  assert await c.evaluate("document.querySelector('.st-key-monitor_list [data-testid=stCaptionContainer]').textContent.startsWith('3 kontrak')")
  assert await c.evaluate("document.querySelector('[role=combobox][aria-label=Marketing]').value==='Marketing Uji A' && document.querySelector('[role=combobox][aria-label=Sektor]').value==='Sektor Uji I'")
  assert await c.evaluate("[...document.querySelectorAll('.pm-table tbody tr')].every(e=>e.children[1].textContent==='Marketing Uji A')")
  await click('document.querySelector(".st-key-executive_marketing_link a")');await wait("!!document.querySelector('.mk-root')");await reset()
  if os.getenv('BI_BMT_MARKETING_INTERACTIONS_ONLY')=='1':
   (output/'interaction-checks.json').write_text(json.dumps({'initial_keyboard_diagnosis':keyboard_diagnosis,'keyboard_result':keyboard_result,'filters_reset':True,'marketing_sector_drilldown':True,'service_consistency':True,'highlight_preserves_totals':True},indent=2))
   print('Targeted marketing interaction checks passed',flush=True);return
  for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
   await size(w,h,dpr)
   for opened in (True,False):
    await open_sidebar(opened);await measure(f'marketing-{w}-'+('open' if opened else 'closed'),opened)
    if opened:
     full=await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
     await size(w,max(h,full),dpr);await photo(f'marketing-full-{w}');await size(w,h,dpr)
  await size(1440,900);await open_sidebar(True)
  for selector,target,name in (('.st-key-executive_home_link a','.bmt-kpi','home-regression'),('.st-key-executive_quality_link a','.qp-root','quality-regression'),('.st-key-executive_concentration_link a','.cn-root','concentration-regression')):
   await click('document.querySelector('+json.dumps(selector)+')');await wait('!!document.querySelector('+json.dumps(target)+')');await photo(name)
  # Shared drilldown helper also exercised from Concentration.
  await click('document.querySelector(".cn-details [data-open]")');await wait("!!document.querySelector('.pm-table')");await photo('monitoring-regression')
  await click('document.querySelector(".st-key-executive_marketing_link a")');await wait("!!document.querySelector('.mk-root')")
  (output/'visual-checks.json').write_text(json.dumps({'reference':reference,'app':report},indent=2))
  auth_checks=await finish_auth()
  (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'auth':auth_checks,'initial_keyboard_diagnosis':keyboard_diagnosis,'keyboard_result':keyboard_result,'checks':{'service_consistency':True,'metric_keyboard_toggle':True,'highlight_preserves_totals':True,'filters_reset':True,'marketing_sector_drilldown':True,'concentration_drilldown_regression':True,'previous_page_navigation':True,'refresh_login':True,'logout':True}},indent=2));print('Marketing browser checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
