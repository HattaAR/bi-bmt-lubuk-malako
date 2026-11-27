"""Motion lifecycle and native interactions through app.py, synthetic DB only."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


async def check(ws_url,url,output,check_feedback=False):
 cfg=json.loads((ROOT/'tests/.interaction-browser-config.json').read_text())
 assert cfg['database'].startswith('bi_bmt_test_')
 secret=json.loads((ROOT/'tests/.interaction-browser-secret.json').read_text())
 resume=os.getenv('BI_BMT_MOTION_RESUME')=='1'
 resume_from=os.getenv('BI_BMT_MOTION_RESUME_FROM','')
 report=json.loads((output/'progress.json').read_text()) if resume else {'checks':{},'layouts':[]}
 def mark(name):
  report['checks'][name]=True
  (output/'progress.json').write_text(json.dumps(report,indent=2))
 async with connect(ws_url,max_size=16000000) as ws:
  c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
  attached=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=attached['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
  await c.call('Page.addScriptToEvaluateOnNewDocument',source="window.__motionErrors=[];window.__motionEvents=[];addEventListener('error',e=>window.__motionErrors.push(e.message));addEventListener('bmt:motion',e=>window.__motionEvents.push(e.detail));")
  async def wait(expr):
   for _ in range(450):
    if await c.evaluate(expr):return
    await asyncio.sleep(.025)
   await photo('failed-state')
   details=await c.evaluate("({url:location.pathname,motion:window.BMTMotion?.inspect(),counts:[...document.querySelectorAll('[data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,visual:e.querySelector('[aria-hidden=true]').textContent,page:e.closest('[data-bmt-page]')?.dataset.bmtPage})),errors:window.__motionErrors})")
   (output/'failed-details.json').write_text(json.dumps(details,indent=2));raise AssertionError(expr)
  async def photo(name):
   shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
   (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
  async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
  async def mouse(selector):
   point=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center",behavior:"instant"});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
   for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
  async def click(expr):await c.evaluate(expr+'.click()')
  async def login():
   await wait("!!document.querySelector('input[type=password]')");await idle()
   for selector,value in [('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])]:
    await mouse(selector);await c.evaluate('document.querySelector('+json.dumps(selector)+').select()');await c.call('Input.insertText',text=value)
   await click('document.querySelector("[data-testid=stFormSubmitButton] button")')
   await wait("!!document.querySelector('.bmt-kpi') && !!window.BMTMotion");await idle()
  async def nav(key,target):
   await click('document.querySelector(".st-key-executive_'+key+'_link a")')
   await wait('!!document.querySelector('+json.dumps(target)+')');await idle()
  async def settled():await wait("window.BMTMotion && window.BMTMotion.inspect().active===0")
  async def fill(selector,value):
   await mouse(selector);await c.evaluate('document.querySelector('+json.dumps(selector)+').select()');await c.call('Input.insertText',text=value)
   await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13)
   await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13)
  await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
  await c.call('Page.navigate',url=url);await login();await settled()
  if not resume:
   boundary=await c.evaluate('window.BMTMotion.domBoundary')
   assert boundary['sameDocument'] and boundary['rootType']==9 and boundary['mainReachable'] and not boundary['framed']
   report['dom_boundary']=boundary
   samples=await c.evaluate("""(()=>new Promise(resolve=>{
    const start=performance.now(),samples=[];
    document.querySelector('.st-key-executive_quality_link a').click();
    function tick(now){
     let n=document.querySelector('.qp-npf-value [data-bmt-count]'),bar=document.querySelector('.qp-stacked');
     if(n&&bar)samples.push({ms:now-start,visual:n.querySelector('[aria-hidden=true]').textContent,final:n.dataset.bmtFinal,cover:parseFloat(getComputedStyle(bar,'::after').width)||0,width:bar.getBoundingClientRect().width,segments:[...bar.querySelectorAll('button')].map(e=>e.getBoundingClientRect().width),motion:window.BMTMotion.inspect()});
     if(now-start<1800)requestAnimationFrame(tick);else resolve(samples);
    }requestAnimationFrame(tick);
   }))()""")
   report['quality_samples']=samples
   (output/'probe.json').write_text(json.dumps(report,indent=2))
   parse=lambda x:float(x.replace('%','').replace('.','').replace(',','.'))
   assert samples,'No real quality frames captured'
   final=parse(samples[-1]['final'])
   assert any(0<parse(s['visual'])<final for s in samples),'No intermediate counter values'
   assert samples[-1]['visual']==samples[-1]['final']
   assert any(s['cover']>0 for s in samples) and samples[-1]['cover']==0,'Composition reveal not observed'
   assert all(abs(s['width']-samples[-1]['width'])<1 for s in samples)
   for i in range(len(samples[-1]['segments'])):
    assert max(s['segments'][i] for s in samples)-min(s['segments'][i] for s in samples)<1,'Category proportions changed'
   mark('counter_intermediate_and_exact_final')
   mark('composition_reveal_preserves_proportions')
   assert samples[0]['visual']=='0,00%','Final value flashed before the zero frame'
  if os.getenv('BI_BMT_MOTION_PROBE')!='1':
   async def choose(label,text):
    selector='[role=combobox][aria-label='+json.dumps(label)+']'
    await mouse(selector)
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
    await wait("!!document.querySelector('[role=option]')")
    await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(text)+')')
   async def counters_final():
    await wait("window.BMTMotion && window.BMTMotion.inspect().active===0 && [...document.querySelectorAll('[data-bmt-count]')].every(e=>e.dataset.bmtFinal===e.querySelector('[aria-hidden=true]').textContent&&e.querySelector('.bmt-motion-sr').textContent===e.dataset.bmtFinal)")
   async def record(name,action,scroll=None):
    await click(action)
    series=[]
    ready_selector='.cn-tile' if name in ('concentration','treemap-contracts') else '.mk-chart-row' if name.startswith('marketing') else '.hi-bar' if name=='historical' else '.sm-result' if name=='simulation' else '.qp-npf-value' if name=='quality' else '.bmt-kpi'
    for i in range(40):
     if scroll:
      await c.evaluate('document.querySelector('+json.dumps(scroll)+')?.scrollIntoView({block:"center",behavior:"instant"})')
     await photo(name+f'-{i:02d}')
     series.append(await c.evaluate("({at:performance.now(),url:location.pathname,motion:window.BMTMotion?.inspect(),counts:[...document.querySelectorAll('[data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,visual:e.querySelector('[aria-hidden=true]').textContent})),bars:[...document.querySelectorAll('.hi-bar,.mk-bar,.sm-relative i>b,.bmt-track>div')].map(e=>({height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width,transform:getComputedStyle(e).transform})),dots:[...document.querySelectorAll('.mk-point>i')].map(e=>({opacity:getComputedStyle(e).opacity,x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y})),treemap:document.querySelector('.cn-treemap')?{opacity:getComputedStyle(document.querySelector('.cn-treemap')).opacity,tiles:[...document.querySelectorAll('.cn-tile')].map(e=>({x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y,width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height}))}:null})"))
     if i>=14 and await c.evaluate('!!document.querySelector('+json.dumps(ready_selector)+') && window.BMTMotion?.inspect().active===0'):break
     await asyncio.sleep(.02)
    report.setdefault('frames',{})[name]=series
    await wait('!!document.querySelector('+json.dumps(ready_selector)+')');await idle();await counters_final()
    (output/'progress.json').write_text(json.dumps(report,indent=2))

   if not resume:
    # Interactions stay active during animation; category selection is local only.
    await nav('home','.bmt-kpi');await settled()
    await click('document.querySelector(".st-key-executive_quality_link a")')
    await wait("window.BMTMotion.inspect().active>0 && !!document.querySelector('.qp-stacked button[data-pick=KL]')")
    before=await c.evaluate("({final:document.querySelector('.qp-npf-value [data-bmt-count]').dataset.bmtFinal,motion:window.BMTMotion.inspect()})")
    await click('document.querySelector(".qp-stacked button[data-pick=KL]")')
    assert await c.evaluate("document.querySelector('.qp-stacked button[data-pick=KL]').getAttribute('aria-pressed')==='true'")
    assert await c.evaluate("document.querySelector('.qp-npf-value [data-bmt-count]').dataset.bmtFinal") == before['final']
    mark('highlight_works_while_animating')
    await counters_final()
    unchanged=await c.evaluate('window.BMTMotion.inspect()')
    await c.evaluate("document.querySelector('.qp-stacked button').dispatchEvent(new MouseEvent('mouseenter'))")
    await c.evaluate("document.querySelector('.qp-stacked button').dispatchEvent(new MouseEvent('mouseleave'))")
    assert (await c.evaluate('window.BMTMotion.inspect().started'))==unchanged['started']
    await fill('.st-key-executive_menu_search input','Ber')
    await wait("!document.querySelector('.bmt-page-loading') && document.querySelector('.st-key-executive_menu_search input').value==='Ber'");await idle();await counters_final()
    current=await c.evaluate('window.BMTMotion.inspect()')
    assert current['instance']==unchanged['instance'] and current['started']==unchanged['started'],'Unchanged rerun restarted animation'
    await fill('.st-key-executive_menu_search input','');await idle();await counters_final()
    mark('no_replay_on_hover_or_unchanged_rerun')

    # Rapid filter/reset must cancel the old animation and retain the last scope.
    await nav('home','.bmt-kpi');await settled()
    cancelled_before=await c.evaluate('window.BMTMotion.inspect().cancelled')
    await choose('Marketing','Marketing Uji A')
    await wait("document.querySelector('.bmt-kpi').textContent.includes('214 kontrak') && window.BMTMotion.inspect().active>0")
    await click('[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset filter"))')
    await wait("document.querySelector('.bmt-kpi').textContent.includes('427 kontrak')");await idle();await counters_final()
    assert (await c.evaluate('window.BMTMotion.inspect().cancelled'))>cancelled_before
    mark('rapid_filter_cancel_and_latest_scope')

    # Recorded navigation and type-specific reveals, separate from timing rounds.
    await record('quality','document.querySelector(".st-key-executive_quality_link a")')
    await record('home','document.querySelector(".st-key-executive_home_link a")')
   if resume_from not in ('historical','mutations'):
    await record('concentration','document.querySelector(".st-key-executive_concentration_link a")')
    await click('document.querySelector(".cn-tile")')
    assert await c.evaluate("document.querySelector('.cn-tile').getAttribute('aria-pressed')==='true'")
    await record('treemap-contracts','document.querySelector(".cn-switch button[data-metric=contracts]")')
    assert await c.evaluate("document.querySelector('.cn-root').dataset.metric==='contracts'")
    await record('marketing-dot','document.querySelector(".st-key-executive_marketing_link a")')
    await record('marketing-bar','document.querySelector(".mk-switch button[data-metric=arrears]")')
    assert await c.evaluate("document.querySelector('.mk-root').dataset.metric==='arrears'")
    await record('marketing-dot-again','document.querySelector(".mk-switch button[data-metric=npf]")')
    assert await c.evaluate("document.querySelector('.mk-root').dataset.metric==='npf'")
    mark('metric_switch_back_reanimates')
    chosen=await c.evaluate("document.querySelector('.mk-chart-row').dataset.pick")
    await click('document.querySelector(".mk-chart-row")')
    assert await c.evaluate("document.querySelector('.mk-chart-row').getAttribute('aria-pressed')==='true'")
    await click('document.querySelector('+json.dumps('.mk-details button[data-open="'+chosen+'"]')+')')
    await wait("!!document.querySelector('.pm-table')");await idle()
    assert await c.evaluate("document.querySelector('[role=combobox][aria-label=Marketing]').value.includes('Marketing Uji')")
    from src.database.monitoring import get_monitoring
    from tests.mysql_support import get_test_connection
    expected=get_monitoring(marketing_id=int(chosen),scope='all',connection_factory=lambda:get_test_connection(database=cfg['database']))
    shown=await c.evaluate("[...document.querySelectorAll('.pm-table tbody code')].map(e=>e.textContent)")
    assert shown==[r['financing_code'] for r in expected['rows']]
    mark('marketing_drilldown_exact_scope')
    await click('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Reset filter"))');await idle()
   if resume_from!='mutations':
    await record('historical','document.querySelector(".st-key-executive_historical_link a")','.hi-chart')

    # Every remaining executive page and native collapse/expand, all target sizes.
    extras=[('monitoring','.pm-table'),('simulation','.st-key-sim_code'),('history_trends','.st-key-trend_empty'),('methodology','[role=tab]')]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
     await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
     for key,target in extras:
      await nav(key,target);await settled();await photo(f'{key}-{w}')
      geometry=await c.evaluate("({width:innerWidth,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,logo:document.querySelector('.bmt-brand img').getBoundingClientRect().width,groups:[...document.querySelectorAll('.bmt-nav-group')].map(e=>e.textContent),counts:document.querySelectorAll('[data-bmt-count]').length})")
      assert not geometry['overflow'] and geometry['logo']==40 and len(geometry['groups'])==2
      report['layouts'].append(dict(page=key,**geometry))
     await click('document.querySelector('+json.dumps('button[aria-label="Collapse sidebar"]')+')')
     await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0 && document.querySelector('[data-testid=stMain]').getBoundingClientRect().width===innerWidth")
     await click('document.querySelector('+json.dumps('button[aria-label="Expand sidebar"]')+')')
     await wait("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0 && document.querySelector('.bmt-brand img').getBoundingClientRect().width===40")
    mark('remaining_pages_and_sidebar_three_viewports')

    await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
    await nav('simulation','.st-key-sim_code')
    await mouse('[role=combobox][aria-label="Kontrak pembiayaan"]')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
    await wait("[...document.querySelectorAll('[role=option]')].some(e=>e.textContent.trim().startsWith('PB-'))")
    await click('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim().startsWith("PB-"))')
    await wait("!!document.querySelector('.st-key-sim_start input[type=date]')");await idle()
    for part,value in [('day','31'),('month','01'),('year','2024')]:
     await mouse('.st-key-sim_start [role=spinbutton][data-type='+part+']')
     for digit in value:
      for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),**({'text':digit} if kind=='keyDown' else {}))
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',windowsVirtualKeyCode=9)
    await mouse('.st-key-simulation_assumptions h2')
    await wait("document.querySelector('.st-key-sim_start input[type=date]').value==='2024-01-31'");await idle()
    await record('simulation','[...document.querySelectorAll(".st-key-simulation_assumptions button")].find(e=>e.textContent.includes("Hitung Simulasi"))','.st-key-simulation_comparison')
    await wait("document.querySelectorAll('.sm-schedule tbody tr').length===12")
    dates=await c.evaluate("[...document.querySelectorAll('.sm-schedule tbody tr td:nth-child(2)')].slice(0,3).map(e=>e.textContent)")
    assert dates==['31-01-2024','29-02-2024','31-03-2024']
    mark('simulation_result_and_leap_dates')

    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await nav('home','.bmt-kpi');await nav('quality','.qp-root');await counters_final()
    assert await c.evaluate("window.BMTMotion.inspect().reduced && !window.BMTMotion.inspect().active")
    await photo('reduced-motion')
    mark('reduced_motion_final_without_animation')
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'no-preference'}])

   if resume_from=='mutations':
    # Continue just the last reset/drilldown path and missing Home bar frames.
    await nav('marketing','.mk-root');await counters_final()
    chosen=await c.evaluate("document.querySelector('.mk-details button[data-open]').dataset.open")
    await click('document.querySelector('+json.dumps('.mk-details button[data-open="'+chosen+'"]')+')')
    await wait("!!document.querySelector('.pm-table')");await idle()
    from src.database.monitoring import get_monitoring
    from tests.mysql_support import get_test_connection
    expected=get_monitoring(marketing_id=int(chosen),scope='all',connection_factory=lambda:get_test_connection(database=cfg['database']))
    assert await c.evaluate("[...document.querySelectorAll('.pm-table tbody code')].map(e=>e.textContent)")==[r['financing_code'] for r in expected['rows']]
    await click('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Reset filter"))');await idle()
    mark('marketing_drilldown_exact_scope')
    await nav('home','.bmt-kpi');await counters_final()
    await record('home-graph','[...document.querySelectorAll(".st-key-executive_composition button")].find(e=>e.textContent.trim()==="Jumlah Kontrak")','.st-key-executive_composition')
    ratios=await c.evaluate("[...document.querySelectorAll('.bmt-track>div')].map(e=>({actual:e.getBoundingClientRect().width/e.parentElement.getBoundingClientRect().width*100,expected:parseFloat(e.style.width)}))")
    assert all(abs(r['actual']-r['expected'])<.1 for r in ratios)
    mark('home_composition_final_proportions')
    # Validate actual captured paint properties, not just animation API counters.
    frames=report['frames']
    for name in ('home-graph','marketing-bar','historical','simulation'):
     assert any(b['transform']!='none' for f in frames[name] for b in f['bars']),name
    for name in ('marketing-dot','marketing-dot-again'):
     values=[float(d['opacity']) for f in frames[name] for d in f['dots']]
     assert min(values)<1 and max(values)==1,name
     dots=[f['dots'] for f in frames[name] if f['dots']]
     for i in range(len(dots[-1])):
      assert max(ds[i]['x'] for ds in dots)-min(ds[i]['x'] for ds in dots)<1
      assert max(ds[i]['y'] for ds in dots)-min(ds[i]['y'] for ds in dots)<1
    trees=[f['treemap'] for f in frames['concentration'] if f['treemap']]
    assert min(float(t['opacity']) for t in trees)<1 and float(trees[-1]['opacity'])==1
    for i in range(len(trees[-1]['tiles'])):
     for axis in ('x','y','width','height'):
      assert max(t['tiles'][i][axis] for t in trees)-min(t['tiles'][i][axis] for t in trees)<1
    mark('type_specific_painted_motion_and_stable_geometry')
    mark('metric_switch_back_reanimates')
   if os.getenv('BI_BMT_MOTION_MUTATION_CHECKS')=='1':
    from tests import test_active_kpis as fixtures
    fixture=fixtures.ActiveKPIMySQLTests();fixture.factory=lambda:get_test_connection(database=cfg['database'])
    with fixture.factory() as connection:
     with connection.cursor() as q:
      q.execute('SELECT published_by FROM dataset_publications WHERE publication_id=%s',(cfg['publication_id'],));fixture.actor=q.fetchone()['published_by']
    fixture.portfolio([('L','100','77','0',0,0)])
    await nav('home','.bmt-kpi');await wait("document.querySelector('.bmt-kpi').textContent.includes('1 kontrak aktif')");await counters_final()
    assert await c.evaluate("document.querySelector('.bmt-kpi-value').textContent.includes('77,00')")
    fixture.portfolio([('OTHER','100','25','0',0,0)])
    await nav('quality','.qp-root');await counters_final()
    assert await c.evaluate("!document.querySelector('.qp-npf-value [data-bmt-count]') && document.querySelector('.qp-npf-value').textContent==='—'")
    mark('publication_refresh_and_unknown_not_fake_zero')
    with fixture.factory() as connection:
     with connection.cursor() as q:q.execute('DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s',(cfg['user_id'],'executive'))
     connection.commit()
    try:
     await click('document.querySelector(".st-key-executive_home_link a")')
     await wait("!!document.querySelector('input[type=password]') && !window.BMTMotion")
     assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0 && document.querySelector('input[type=password]').value===''")
    finally:
     with fixture.factory() as connection:
      with connection.cursor() as q:q.execute('INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)',(cfg['user_id'],'executive'))
      connection.commit()
    await login();await settled()
    mark('role_revocation_cleans_runtime_and_login_again')
   await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))')
   await wait("!!document.querySelector('input[type=password]') && !window.BMTMotion")
   assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0 && document.querySelector('[data-testid=stMain]').getBoundingClientRect().width===innerWidth")
   await photo('logout-full-width');await login();await settled()
   mark('logout_cleanup_and_login_again')
  report['errors']=await c.evaluate('window.__motionErrors')
  assert not report['errors'],report['errors']
  await photo('quality-final')
  (output/'browser-checks.json').write_text(json.dumps(report,indent=2))
  print('CCv2 DOM boundary and actual quality counter/composition motion verified.',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
