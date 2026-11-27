"""Actual-app home pilot: normal login, isolated fixture, visual/motion evidence."""
import asyncio
import base64
import json
import os
import sys
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
BASE=ROOT/'docs/screenshots/home-redesign'


async def check(ws_url,url,output,check_feedback=False):
    after=os.getenv('BI_BMT_HOME_PHASE')=='after'
    secret=json.loads((ROOT/'tests/.home-redesign-secret.json').read_text())
    report={'phase':'after' if after else 'before','views':[],'checks':{},'timings':[]}
    async with connect(ws_url,max_size=24000000) as ws:
        c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
        await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            await photo('failure');raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(s):
            await wait('!!document.querySelector('+json.dumps(s)+')')
            await c.evaluate('document.querySelector('+json.dumps(s)+').scrollIntoView({block:"center"})')
            await c.evaluate('document.querySelector('+json.dumps(s)+').click()')
        async def size(w,h,dpr):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def login(role='executive'):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for s,k in [('input[aria-label=Username]','executive_username' if role=='executive' else 'username'),('input[type=password]','executive_password' if role=='executive' else 'password')]:
                await c.evaluate('document.querySelector('+json.dumps(s)+').focus()');await c.call('Input.insertText',text=secret[k])
            await click('[data-testid=stFormSubmitButton] button')
            await wait("!!document.querySelector('.st-key-executive_sidebar')" if role=='executive' else "!!document.querySelector('.adm-header')")
            await idle();await c.evaluate('document.fonts.ready')
        async def nav(key):
            await click('.st-key-executive_'+key+'_link a');await idle()
        async def shell():
            return await c.evaluate("""(()=>{let main=document.querySelector('[data-testid=stMain]'),side=document.querySelector('[data-testid=stSidebar]'),h=document.querySelector('h1'),logo=document.querySelector('.bmt-brand img,.adm-brand img');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,url:location.pathname,overflow:main.scrollWidth>main.clientWidth+1,sidebarX:side.getBoundingClientRect().x,sidebarWidth:side.getBoundingClientRect().width,mainX:main.getBoundingClientRect().x,logoX:logo?.getBoundingClientRect().x,logoWidth:logo?.getBoundingClientRect().width,mainBackground:getComputedStyle(main).backgroundColor,sidebarBackground:getComputedStyle(side).backgroundColor,headingSize:getComputedStyle(h).fontSize,font:getComputedStyle(h).fontFamily,links:[...side.querySelectorAll('a[href]')].map(e=>new URL(e.href).pathname)}})()""")
        async def measure_home(label):
            await nav('quality');await wait("!!document.querySelector('.qp-npf-value')")
            await c.evaluate("""(()=>{window.__homeTiming={start:performance.now(),motion:[],samples:[]};let r=window.__homeTiming;const visible=s=>{let e=document.querySelector(s);if(!e||e.closest('[data-stale=true]'))return false;let b=e.getBoundingClientRect(),st=getComputedStyle(e);return b.width>0&&b.height>0&&b.top<innerHeight&&b.bottom>0&&st.visibility!=='hidden'&&Number(st.opacity)>0};r.listener=e=>{r.motion.push({...e.detail,relative:e.detail.at-r.start})};window.addEventListener('bmt:motion',r.listener);r.tick=()=>{let t=performance.now()-r.start;for(let [k,s] of [['header','h1'],['kpi','.bmt-kpi'],['graph','.bmt-composition'],['table','.bmt-review-table']]){if(k==='header'&&!document.querySelector('.bmt-kpi'))continue;if(!r[k]&&visible(s))r[k]=t}let counters=[...document.querySelectorAll('.st-key-home_redesign [data-bmt-count]')];if(counters.length&&r.samples.length<40)r.samples.push({t,values:counters.map(e=>e.querySelector('[aria-hidden=true]')?.textContent)});if(t<2800)r.raf=requestAnimationFrame(r.tick)};r.raf=requestAnimationFrame(r.tick)})()""")
            await click('.st-key-executive_home_link a')
            await wait("!!document.querySelector('.bmt-kpi') && !document.querySelector('.bmt-kpi').closest('[data-stale=true]')")
            await idle()
            await c.evaluate("window.__homeTiming.python_done=performance.now()-window.__homeTiming.start;window.__homeTiming.dom_ready=!!document.querySelector('.bmt-review-table')")
            await c.evaluate("document.querySelector('.bmt-kpi').scrollIntoView({block:'center'})")
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            # Controlled scroll brings the first review table into the viewport.
            await c.evaluate("document.querySelector('.bmt-review-table').scrollIntoView({block:'center'})")
            await asyncio.sleep(.62)
            timing=await c.evaluate("(()=>{let r=window.__homeTiming;cancelAnimationFrame(r.raf);window.removeEventListener('bmt:motion',r.listener);let {start,listener,tick,raf,...out}=r;return out})()")
            timing['label']=label;report['timings'].append(timing)
        await size(1440,900,1);await c.call('Page.navigate',url=url);await login()
        if os.getenv('BI_BMT_HOME_REGRESSION_ONLY')=='1':
            await finish_regression(c,wait,idle,click,nav,size,photo,report,output)
            await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
            assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0 && !document.body.matches(':has(.st-key-home_redesign)')")
            await photo('login-regression-final')
            (output/'regression-final.json').write_text(json.dumps(report,indent=2))
            print('Repeated three-viewport grid and legacy motion regression verified.')
            return
        if os.getenv('BI_BMT_HOME_ACTIONS_ONLY')=='1':
            await size(982,776,1.25)
            await exercise(c,wait,idle,click,nav,photo,report,output)
            await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
            assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0 && !document.body.matches(':has(.st-key-home_redesign)')")
            (output/'actions-final.json').write_text(json.dumps(report,indent=2))
            print('Additional ordinary-rerun, rapid-filter and live-motion controls verified.')
            return
        for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await size(w,h,dpr)
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0")
            await wait("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0")
            await idle();await c.evaluate('document.fonts.ready');await c.evaluate("Promise.all([...document.images].map(e=>e.decode().catch(()=>{})))")
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            view=await shell();(output/'last-geometry.json').write_text(json.dumps(view))
            assert not view['overflow'] and view['sidebarX']==0 and view['logoX']>=0,view
            if after:
                bounds=await c.evaluate("(()=>{let a=document.querySelector('.st-key-executive_composition').getBoundingClientRect(),b=document.querySelector('.home-category-panel').getBoundingClientRect();return {main:a.width,support:b.width,sameRow:Math.abs(a.top-b.top)<3}})()")
                assert bounds['support']>250 and bounds['main']>450,bounds
                view['panels']=bounds
            report['views'].append(view);await photo('home-'+str(w))
            await c.evaluate("document.querySelector('.bmt-review-table').scrollIntoView({block:'center'})")
            await photo('home-table-'+str(w))
            await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await size(1440,900,1);await nav('quality');await wait("!!document.querySelector('.qp-npf-value')")
        report['quality_shell']=await shell();await photo('quality-isolation')
        if after:
            before=json.loads((BASE/'before/browser.json').read_text())
            for key in ('mainBackground','sidebarBackground','sidebarWidth','headingSize'):
                assert report['quality_shell'][key]==before['quality_shell'][key],key
        await size(982,776,1.25)
        await measure_home('first-measured-return');await measure_home('repeat')
        if after:
            await exercise(c,wait,idle,click,nav,photo,report,output)
        await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
        report['login_main_x']=await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x")
        assert report['login_main_x']==0
        assert not await c.evaluate("document.body.matches(':has(.st-key-home_redesign)')")
        await photo('login-isolation');await login('admin')
        report['admin_shell']=await shell();await photo('admin-isolation')
        if after:
            before=json.loads((BASE/'before/browser.json').read_text())
            for key in ('mainBackground','sidebarBackground','sidebarWidth','headingSize'):
                assert report['admin_shell'][key]==before['admin_shell'][key],key
        report['checks'].update(normal_login_logout=True,sidebar_all_viewports=True,overflow=False)
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Actual-app home pilot '+report['phase']+' verified; evidence saved without credentials.')


async def finish_regression(c,wait,idle,click,nav,size,photo,report,output):
    """Only unfinished regression questions; retain the earlier home results."""
    report['repeated_grid']=[];report['legacy_motion']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr)
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
            await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0")
        for attempt in range(2):
            await nav('quality');await wait("!!document.querySelector('.qp-npf-value')")
            await nav('home');await wait("!!document.querySelector('.home-category-panel')");await idle()
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            await wait("window.BMTMotion.inspect().active===0")
            await c.evaluate('document.fonts.ready')
            await c.evaluate("Promise.all([...document.images].map(e=>e.decode().catch(()=>{})))")
            bounds=await c.evaluate("""(()=>{let a=document.querySelector('.st-key-executive_composition').getBoundingClientRect(),b=document.querySelector('.home-category-panel').getBoundingClientRect(),s=document.querySelector('[data-testid=stSidebar]').getBoundingClientRect(),m=document.querySelector('[data-testid=stMain]'),logo=document.querySelector('.bmt-brand img'),r=logo.getBoundingClientRect(),e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {main:a.width,support:b.width,sameRow:Math.abs(a.top-b.top)<3,sidebarX:s.x,logoVisible:e===logo||logo.contains(e),overflow:m.scrollWidth>m.clientWidth+1,finals:[...document.querySelectorAll('.home-kpis [data-bmt-count]')].every(e=>e.dataset.bmtFinal===e.querySelector('[aria-hidden=true]').textContent)}})()""")
            assert bounds['main']>450 and bounds['support']>250 and not bounds['overflow'] and bounds['sidebarX']==0 and bounds['logoVisible'] and bounds['finals'],bounds
            assert bounds['sameRow']==(w>982),bounds
            report['repeated_grid'].append(dict(width=w,dpr=dpr,attempt=attempt+1,**bounds))
        await photo('home-repeated-'+str(w))
    await size(1440,900,1)
    await c.evaluate("window.__legacyMotion=[];window.__legacyListener=e=>window.__legacyMotion.push({...e.detail,values:[...document.querySelectorAll('[data-bmt-count]')].map(n=>n.querySelector('[aria-hidden=true]')?.textContent)});addEventListener('bmt:motion',window.__legacyListener)")
    for key,selector,kinds in [('quality','.qp-root',('number','composition')),('concentration','.cn-root',('number','treemap')),('marketing','.mk-root',('number','dot'))]:
        await c.evaluate('window.__legacyMotion=[]')
        await nav(key);await wait('!!document.querySelector('+json.dumps(selector)+')');await idle()
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        await wait('window.BMTMotion.inspect().active===0')
        state=await c.evaluate("({events:window.__legacyMotion,finals:[...document.querySelectorAll('[data-bmt-count]')].map(e=>({value:e.dataset.bmtFinal,visual:e.querySelector('[aria-hidden=true]').textContent})),isolated:!document.querySelector('.st-key-home_redesign')})")
        assert state['isolated'] and state['finals'] and all(v['value']==v['visual'] for v in state['finals'])
        for kind in kinds:assert any(e['kind']==kind and e['phase']=='start' for e in state['events']),(key,kind)
        assert any('0,00%' in e['values'] for e in state['events'] if e['kind']=='number' and e['phase']=='start'),key
        if key=='quality':assert await c.evaluate("parseFloat(getComputedStyle(document.querySelector('.qp-stacked'),'::after').width)<1")
        report['legacy_motion'].append(dict(page=key,**state));await photo('legacy-motion-'+key)
    # The alternative metric exercises the unchanged horizontal-bar branch.
    await c.evaluate('window.__legacyMotion=[]')
    await c.evaluate("document.querySelectorAll('.mk-controls button')[1]?.click()")
    # Locate the native control if the CCv2 panel owns the metric instead.
    if not await c.evaluate("!!document.querySelector('.mk-bar')"):
        await c.evaluate("document.querySelector('[data-metric=arrears]')?.click()")
    await wait("!!document.querySelector('.mk-bar')");await idle()
    await c.evaluate("document.querySelector('.mk-bar').scrollIntoView({block:'center'})")
    await wait('window.BMTMotion.inspect().active===0')
    events=await c.evaluate('window.__legacyMotion')
    assert any(e['kind']=='horizontal' and e['phase']=='start' for e in events)
    report['legacy_motion'].append(dict(page='marketing-arrears',events=events))
    await c.evaluate("removeEventListener('bmt:motion',window.__legacyListener)")
    report['checks'].update(repeated_grid_all_viewports=True,legacy_motion=True,home_css_isolation=True)


async def exercise(c,wait,idle,click,nav,photo,report,output):
    """After-only controls and recording; no authentication bypass."""
    await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
    async def finals():
        return await c.evaluate("[...document.querySelectorAll('.home-kpis [data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,visual:e.querySelector('[aria-hidden=true]').textContent}))")
    await wait("window.BMTMotion?.inspect().active===0")
    original=await finals();assert len(original)==4 and all(v['final']==v['visual'] for v in original)
    await c.evaluate("document.querySelector('.st-key-executive_composition_basis button').click()")
    await wait("document.querySelector('.home-plot-total span')?.textContent==='Total kontrak aktif'");await idle()
    assert [v['final'] for v in await finals()]==[v['final'] for v in original]
    # A real metric action, executed without waiting for the animation to finish.
    active=await c.evaluate('window.BMTMotion.inspect().active')
    assert active>0,'Metric control was not exercised during animation'
    began=await c.evaluate('performance.now()')
    await c.evaluate("document.querySelectorAll('.st-key-executive_composition_basis button')[1].click()")
    await wait("document.querySelector('.home-plot-total span')?.textContent==='Total outstanding pokok'");await idle()
    report['metric_during_motion']={'active_before_click':active,'action_complete_ms':round((await c.evaluate('performance.now()'))-began,1)}
    async def choose(index,option=1):
        await c.evaluate('document.querySelectorAll(".st-key-executive_filters [role=combobox]")['+str(index)+'].focus()')
        for t in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=t,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
        await wait('document.querySelectorAll("[role=option]").length>1')
        await c.evaluate('document.querySelectorAll("[role=option]")['+str(option)+'].click()')
    await choose(0);await wait("document.querySelector('.home-kpis [data-bmt-count]')?.dataset.bmtFinal==='2'");await idle()
    await choose(1);await wait("document.querySelector('.home-kpis [data-bmt-count]')?.dataset.bmtFinal==='1'");await idle();await wait("window.BMTMotion.inspect().active===0")
    filtered=await finals();assert filtered[0]['final']=='1'
    await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.textContent.includes('Reset filter')).click()")
    await wait('document.querySelector(".home-kpis [data-bmt-count]")?.dataset.bmtFinal==='+json.dumps(original[0]['final']))
    await idle();await wait("window.BMTMotion.inspect().active===0")
    assert [v['final'] for v in await finals()]==[v['final'] for v in original]
    from tests.mysql_support import get_test_connection,test_database_name
    from src.database.active_kpis import get_active_kpis
    from src.ui.shared.formatters import compact_rupiah
    cfg=json.loads((BASE/'fixture.json').read_text());database=test_database_name(cfg['database'])
    expected=get_active_kpis(marketing_id=cfg['marketing'][1],connection_factory=lambda:get_test_connection(database=database))
    expected_amount=compact_rupiah(expected['kpis']['outstanding_principal'])
    await choose(0);await choose(0,2)
    await wait('document.querySelectorAll(".home-kpis [data-bmt-count]")[1]?.dataset.bmtFinal==='+json.dumps(expected_amount));await idle()
    await wait("window.BMTMotion.inspect().active===0")
    assert all(v['final']==v['visual'] for v in await finals())
    await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.textContent.includes('Reset filter')).click()")
    await wait('document.querySelector(".home-kpis [data-bmt-count]")?.dataset.bmtFinal==='+json.dumps(original[0]['final']))
    await idle();await wait("window.BMTMotion.inspect().active===0")
    # Hover/focus do not rerun or restart the existing motion controller.
    motion=await c.evaluate('window.BMTMotion.inspect()')
    await c.evaluate("document.querySelector('.home-column').focus()")
    assert await c.evaluate("getComputedStyle(document.querySelector('.home-chart-tip')).visibility==='visible'")
    assert (await c.evaluate('window.BMTMotion.inspect()'))['started']==motion['started']
    boundary=await c.evaluate('window.BMTMotion.domBoundary')
    assert boundary['sameDocument'] and boundary['mainReachable'] and not boundary['framed']
    focus=await c.evaluate("(()=>{let e=document.activeElement,s=getComputedStyle(e);return {outline:s.outlineStyle,width:s.outlineWidth,keyboard:e.matches(':focus-visible')}})()")
    assert focus['outline']=='solid' and float(focus['width'][:-2])>=2
    document=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=document['root']['nodeId'],selector='h1')
    fonts=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
    assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in fonts)
    report['font']=fonts;report['focus']=focus
    # A sidebar-only rerun must not restart snapshot-backed counters/graphs.
    before_rerun=await c.evaluate('window.BMTMotion.inspect()')
    await c.evaluate("(()=>{let e=document.querySelector('.st-key-executive_menu_search input');e.focus();e.select()})()")
    await c.call('Input.insertText',text='Beranda')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await wait("document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length===1");await idle()
    after_rerun=await c.evaluate('window.BMTMotion.inspect()')
    assert after_rerun['instance']==before_rerun['instance'] and after_rerun['started']==before_rerun['started']
    await c.evaluate("(()=>{let e=document.querySelector('.st-key-executive_menu_search input');e.focus();e.select()})()")
    await c.call('Input.insertText',text=' ')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await wait("document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length===9");await idle()
    report['checks']['ordinary_rerun_no_restart']=True
    # Selected text samples, not a blanket accessibility certification.
    from check_workspace_polish import rgba,blend,luminance
    samples=await c.evaluate("""[...document.querySelectorAll('.home-kpi-label,.home-kpi .bmt-kpi-value,.home-chart-note,.home-position,.home-column-label,.home-category small,.home-panel-heading p,.bmt-review-table th,.bmt-nav-group')].map(e=>{let n=e,b=[];while(n){b.unshift(getComputedStyle(n).backgroundColor);n=n.parentElement}let s=getComputedStyle(e);return {color:s.color,backgrounds:b,size:parseFloat(s.fontSize),weight:Number(s.fontWeight)}})""")
    ratios=[]
    for sample in samples:
        bg=[255,255,255,1]
        for color in sample['backgrounds']:bg=blend(rgba(color),bg)
        fg=blend(rgba(sample['color']),bg)
        light,dark=sorted((luminance(bg),luminance(fg)),reverse=True)
        ratio=(light+.05)/(dark+.05)
        required=3 if sample['size']>=24 or (sample['size']>=18.66 and sample['weight']>=700) else 4.5
        assert ratio>=required,(sample,ratio)
        ratios.append(round(ratio,2))
    report['contrast']={'samples':len(ratios),'minimum':min(ratios),'passed':True}
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await nav('quality');await nav('home');await wait("!!document.querySelector('.home-kpis')");await idle()
    assert all(v['final']==v['visual'] for v in await finals())
    assert (await c.evaluate('window.BMTMotion.inspect()'))['active']==0
    await photo('reduced-motion-982')
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'no-preference'}])
    await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
    await nav('monitoring');await wait("!!document.querySelector('.pm-table')")
    await click('.pm-table button[data-detail]');await wait("!!document.querySelector('[data-testid=stDialog]')")
    await photo('monitoring-detail');await click('[data-testid=stDialog] button[aria-label=Close]')
    await nav('quality');await wait("!!document.querySelector('.qp-npf-value')")
    # Native browser frames capture the actual route transition, not a mockup.
    await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
    await c.evaluate("document.querySelector('.st-key-executive_home_link a').click()")
    frames=[];states=[]
    for i in range(24):
        shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
        frames.append(shot['data'])
        states.append(await c.evaluate("({at:performance.now(),motion:window.BMTMotion?.inspect(),numbers:[...document.querySelectorAll('.home-kpis [data-bmt-count]')].map(e=>e.querySelector('[aria-hidden=true]').textContent)})"))
        await asyncio.sleep(.035)
    for i,frame in enumerate(frames):(output/f'transition-{i:02d}.png').write_bytes(base64.b64decode(frame))
    (output/'transition-frames.json').write_text(json.dumps(states,indent=2))
    await idle();await wait('window.BMTMotion.inspect().active===0')
    assert all(v['final']==v['visual'] for v in await finals())
    (output/'motion-final.json').write_text(json.dumps(await finals(),indent=2))
    report['checks'].update(filter_combination_reset=True,rapid_filter_final=True,metric=True,tooltip_focus_no_restart=True,reduced_motion=True,monitoring_detail=True,exact_final=True)



if __name__=='__main__':driver.check=check;driver.main()
