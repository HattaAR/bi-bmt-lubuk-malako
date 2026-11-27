"""Actual app.py browser checks with isolated synthetic authentication."""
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
    try:
        await run(ws_url,url,output)
    finally:
        async with connect(ws_url) as ws:
            await driver.CDP(ws).call('Browser.close')


async def run(ws_url,url,output):
    phase=os.getenv('BMT_CONCENTRATION_PHASE','before')
    if phase=='recording':
        import check_home_recording as recording
        recording.RECORDING=output/'concentration-motion.gif'
        return await recording.check(ws_url,url,output)
    private=json.loads((ROOT/'tests/.concentration-redesign-secret.json').read_text())
    async with connect(ws_url,max_size=24000000) as ws:
        class SerialCDP(driver.CDP):
            # Frames and actions share a socket; the simple driver has one reader.
            def __init__(self,socket):super().__init__(socket);self.lock=asyncio.Lock()
            async def call(self,method,**params):
                async with self.lock:return await super().call(method,**params)
        c=SerialCDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await asyncio.sleep(.15)
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await asyncio.sleep(.9)
        async def choose(label,text,settle=True):
            selector='[role=combobox][aria-label='+json.dumps(label)+']'
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
            await wait("document.querySelectorAll('[role=option]').length>0")
            await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(text)+')).click()')
            if settle:await idle();await asyncio.sleep(.8)
        async def geometry(selector):
            return await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+'),r=e.getBoundingClientRect(),s=getComputedStyle(e);return {width:r.width,height:r.height,font:s.fontFamily,fontSize:s.fontSize,background:s.backgroundColor}})()')
        await size(1440,900);await c.call('Page.navigate',url=url)
        await wait("!!document.querySelector('input[type=password]')");await idle()
        for selector,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=private[key])
        await click('[data-testid=stFormSubmitButton] button')
        await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(1)
        if phase=='hover-cancel':
            await nav('concentration','Konsentrasi Portofolio')
            return await hover_cancel(c,wait,idle,click,choose,output)
        if phase=='drilldown':
            await nav('concentration','Konsentrasi Portofolio')
            return await drilldowns(c,wait,idle,click,choose,output)
        if phase in ('remaining','finish'):
            await nav('concentration','Konsentrasi Portofolio')
            if phase=='finish':
                report=json.loads((output/'remaining-progress.json').read_text())
                await c.evaluate("window.__cnEvents=[];window.__cnListener=e=>window.__cnEvents.push(e.detail);window.addEventListener('bmt:motion',window.__cnListener)")
                return await finish_remaining(c,wait,idle,click,photo,size,nav,choose,output,private,report)
            return await remaining(c,wait,idle,click,photo,size,nav,choose,output,private)
        report={'home':await geometry('.home-plot')}
        await nav('quality','Kualitas Portofolio');report['quality']=await geometry('.qp-composition')
        await nav('monitoring','Pemantauan & Prioritas');report['monitoring']=await geometry('.pm-table')
        await nav('concentration','Konsentrasi Portofolio');await wait('document.querySelectorAll(".cn-tile").length===5')
        await photo(phase+'-1440')
        (output/(phase+'.json')).write_text(json.dumps(report,indent=2))
        if phase=='before':print('Actual app baseline captured.');return
        await exercise(c,wait,idle,click,photo,size,nav,choose,report,output)


async def exercise(c,wait,idle,click,photo,size,nav,choose,report,output):
    cfg=json.loads((output/'fixture.json').read_text())
    from tests.mysql_support import get_test_connection
    from src.database.concentration import get_concentration
    from src.ui.shared.formatters import rupiah,number
    factory=lambda:get_test_connection(database=cfg['database'])
    baseline=json.loads((output/'before.json').read_text())
    assert report==baseline,'Other page layout changed'
    async def settle(**args):
        expected=get_concentration(connection_factory=factory,**args)
        await wait('document.querySelector(".cn-root")?.dataset.metric==='+json.dumps(expected['metric']))
        await idle();await asyncio.sleep(.6)
        actual=await c.evaluate("(()=>{let b=document.querySelector('.cn-treemap').getBoundingClientRect();return {summary:document.querySelector('.cn-summary').textContent,table:document.querySelector('.cn-details table').textContent,box:{width:b.width,height:b.height},tiles:[...document.querySelectorAll('.cn-tile')].map(e=>{let r=e.getBoundingClientRect(),raw=e.getAttribute('style'),pct=name=>Number(raw.match(new RegExp('(?:^|;)'+name+':([^%;]+)%'))[1]);return {id:Number(e.dataset.pick),weight:Number(e.dataset.weight),area:pct('width')*pct('height')/10000,cssomWidth:e.style.width,rawWidth:pct('width'),width:r.width,height:r.height,title:e.title}}),legend:document.querySelector('.cn-legend').textContent}})()")
        assert rupiah(expected['totals']['outstanding_principal']) in actual['table']
        key='active_contracts' if expected['metric']=='contracts' else 'outstanding_principal'
        if expected['metric_available']:
            assert abs(sum(t['area'] for t in actual['tiles'])-1)<1e-9,actual['tiles']
            from src.ui.executive.treemap import treemap_rectangles
            rects={r['id']:r for r in treemap_rectangles([(g['id'],g['kpis'][key]) for g in expected['groups']])}
            for tile in actual['tiles']:
                group=next(g for g in expected['groups'] if g['id']==tile['id'])
                assert abs(tile['area']-float(group['kpis'][key]/expected['totals'][key]))<1e-9
                for dimension in ('width','height'):
                    # Chromium layout quantizes dimensions to 1/64 CSS pixel.
                    assert abs(tile[dimension]-float(rects[tile['id']][dimension])*actual['box'][dimension])<.032
                assert rupiah(group['kpis']['outstanding_principal']) in tile['title']
        assert len(actual['tiles'])==sum(g['kpis'][key]>0 for g in expected['groups'])
        return expected
    await settle()
    report['geometry_note']='Raw inline percentages and actual dimensions verified; CSSOM serializes percentages with six significant digits.'
    # Functional sequence and sampled normal-time transition recording.
    frames=[];recording=True
    async def record():
        while recording:
            at=await c.evaluate('performance.now()')
            shot=await c.call('Page.captureScreenshot',format='jpeg',quality=78)
            (output/f'flow-{len(frames):03d}.jpg').write_bytes(base64.b64decode(shot['data']));frames.append(at)
            await asyncio.sleep(.10)
    task=asyncio.create_task(record())
    try:
        await click('[data-metric=contracts]');await settle(metric='contracts')
        await choose('Kelompokkan berdasarkan','Marketing');await settle(group_by='marketing',metric='contracts')
        await click('[data-metric=outstanding]');await settle(group_by='marketing')
        await choose('Sektor','Perdagangan');await settle(group_by='marketing',sector_id=cfg['sectors'][1])
        await c.evaluate('[...document.querySelectorAll(".st-key-concentration_filters button")].find(e=>e.textContent.includes("Reset filter")).click()')
        await settle()
    finally:
        recording=False;await task
        (output/'flow-times.json').write_text(json.dumps(frames))
    report['flow_frames']=len(frames)
    initial=await c.evaluate('window.BMTMotion.inspect()')
    await click('.cn-legend-item');await asyncio.sleep(.15)
    assert await c.evaluate('document.querySelectorAll("tr[data-selected=true]").length===1')
    assert await c.evaluate('window.BMTMotion.inspect().started')==initial['started'],'Highlight replayed motion'
    await click('.cn-clear');await settle()
    await click('[data-metric=contracts]');await click('[data-metric=outstanding]');await click('[data-metric=contracts]')
    await settle(metric='contracts');report['rapid_final_metric']='contracts'
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await click('[data-metric=outstanding]');await settle();report['reduced_motion']=True
    await c.call('Emulation.setEmulatedMedia',features=[])
    report['viewports']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await nav('home','Beranda');await nav('concentration','Konsentrasi Portofolio');await settle()
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=0")
        measurements=await c.evaluate("(()=>{let r=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio},overflow:document.querySelector('[data-testid=stMain]').scrollWidth>document.querySelector('[data-testid=stMain]').clientWidth,sidebar:r(document.querySelector('[data-testid=stSidebar]')),treemap:r(document.querySelector('.cn-treemap')),font:getComputedStyle(document.querySelector('.cn-root')).fontFamily,loaded:document.fonts.check('12px BmtExecutiveInter'),tiny:document.querySelectorAll('.cn-tile[data-size=tiny]').length}})()")
        assert not measurements['overflow'] and measurements['loaded'],measurements
        await photo(f'final-{w}')
        full=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+70)")
        await size(w,full,dpr);await photo(f'final-{w}-full');await size(w,h,dpr)
        report['viewports'].append(measurements)
    # Each group drilldown preserves the other dimension from the originating scope.
    await choose('Marketing','Petugas A');expected=await settle(marketing_id=cfg['marketing'][0])
    chosen=expected['groups'][0]['id'];await click(f'[data-open="{chosen}"]')
    await wait('document.querySelector("h1")?.textContent==="Pemantauan & Prioritas"');await idle()
    assert await c.evaluate('document.querySelector("[role=combobox][aria-label=Marketing]").value')=='Petugas A'
    await nav('concentration','Konsentrasi Portofolio')
    await c.evaluate('[...document.querySelectorAll(".st-key-concentration_filters button")].find(e=>e.textContent.includes("Reset filter")).click()');await settle()
    await choose('Sektor','Perdagangan');await choose('Kelompokkan berdasarkan','Marketing')
    expected=await settle(group_by='marketing',sector_id=cfg['sectors'][1]);chosen=expected['groups'][0]['id']
    await click(f'[data-open="{chosen}"]');await wait('document.querySelector("h1")?.textContent==="Pemantauan & Prioritas"');await idle()
    assert await c.evaluate('document.querySelector("[role=combobox][aria-label=Sektor]").value')=='Perdagangan'
    report['drilldown_both_dimensions']=True
    (output/'final.json').write_text(json.dumps(report,indent=2))
    print('Actual app checks passed; screenshots and sampled transition frames saved.')


async def remaining(c,wait,idle,click,photo,size,nav,choose,output,private):
    report={}
    async def reset():
        await c.evaluate('[...document.querySelectorAll(".st-key-concentration_filters button")].find(e=>e.textContent.includes("Reset filter")).click()')
        await idle();await asyncio.sleep(.55)
    await choose('Marketing','Petugas B');await choose('Sektor','Pertanian / Perkebunan')
    await wait("document.querySelectorAll('.cn-tile').length===0")
    assert await c.evaluate("document.querySelector('.cn-details tbody').textContent.includes('Tidak ada kontrak')")
    await photo('empty-selection');await reset()
    await choose('Sektor','Kelompok bernilai nol')
    await wait("document.querySelectorAll('.cn-tile').length===0")
    assert await c.evaluate("document.querySelector('.cn-details tbody').textContent.includes('Rp0,00')")
    await photo('zero-outstanding')
    await click('[data-metric=contracts]');await idle()
    await wait("document.querySelectorAll('.cn-tile').length===1")
    assert await c.evaluate("document.querySelector('.cn-tile').dataset.weight==='1'")
    await reset();await choose('Sektor','UNKNOWN')
    await wait("document.querySelectorAll('.cn-tile').length===1")
    assert await c.evaluate("document.querySelector('.cn-legend').textContent.includes('belum terpetakan')")
    report['empty_zero_unknown']=True;await reset()
    # Record real controller events and computed intermediate opacity, rather
    # than infer animation from the presence of DOM nodes.
    await c.evaluate("window.__cnEvents=[];window.__cnListener=e=>window.__cnEvents.push(e.detail);window.addEventListener('bmt:motion',window.__cnListener)")
    await c.evaluate("window.__cnClick=performance.now();document.querySelector('[data-metric=contracts]').click()")
    await wait("document.querySelector('.cn-root')?.dataset.metric==='contracts'")
    report['animation_sample']=await c.evaluate("({ready_ms:performance.now()-window.__cnClick,opacity:getComputedStyle(document.querySelector('.cn-treemap')).opacity,running:document.getAnimations().filter(a=>a.effect?.target===document.querySelector('.cn-treemap')).map(a=>({duration:a.effect.getTiming().duration,currentTime:a.currentTime})),events:window.__cnEvents})")
    assert report['animation_sample']['running'],report['animation_sample']
    assert .84<=float(report['animation_sample']['opacity'])<1
    await click('.cn-legend-item') # usable during animation, no server rerun
    assert await c.evaluate("!!document.querySelector('tr[data-selected=true]')")
    await asyncio.sleep(.5)
    report['animation_end']=await c.evaluate("({opacity:getComputedStyle(document.querySelector('.cn-treemap')).opacity,events:window.__cnEvents})")
    assert report['animation_end']['opacity']=='1'
    ends=[x['at'] for x in report['animation_end']['events'] if x['phase']=='end' and x['kind']=='treemap']
    assert ends
    report['animation_end']['click_to_end_ms']=ends[-1]-await c.evaluate('window.__cnClick')
    # Plain search rerun and hover preserve data DOM and do not replay treemap.
    await c.evaluate("window.__cnNode=document.querySelector('.cn-treemap');document.querySelector('[aria-label=\"Cari menu\"]').focus()")
    started=await c.evaluate('window.BMTMotion.inspect().started')
    await c.call('Input.insertText',text='Konsentrasi');await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r')
    await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await idle();await asyncio.sleep(.3)
    assert await c.evaluate('window.__cnNode===document.querySelector(".cn-treemap")')
    assert await c.evaluate('window.BMTMotion.inspect().started')==started
    await c.evaluate("(()=>{let e=document.querySelector('[aria-label=\"Cari menu\"]');e.focus();e.select()})()")
    await c.call('Input.dispatchKeyEvent',type='keyDown',key='Backspace',code='Backspace',windowsVirtualKeyCode=8)
    await c.call('Input.dispatchKeyEvent',type='keyUp',key='Backspace',code='Backspace',windowsVirtualKeyCode=8)
    await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r')
    await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13);await idle()
    await reset();report['ordinary_rerun_preserves_dom']=True
    (output/'remaining-progress.json').write_text(json.dumps(report,indent=2))
    return await finish_remaining(c,wait,idle,click,photo,size,nav,choose,output,private,report)


async def finish_remaining(c,wait,idle,click,photo,size,nav,choose,output,private,report):
    from check_workspace_polish import rgba,blend,luminance
    # Actual geometry/clipping, focused keyboard control, native tooltips,
    # sidebar occlusion and scoped color contrast at every requested viewport.
    report['viewports']=[];ratios=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
            await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        view=await c.evaluate("(()=>{let logo=document.querySelector('.bmt-brand img'),r=logo.getBoundingClientRect(),m=document.querySelector('[data-testid=stMain]');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,logoPainted:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===logo,menus:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length,overflow:m.scrollWidth-m.clientWidth}})()")
        assert view['logoPainted'] and view['menus']==9 and view['overflow']<=1,view
        await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        view['closed_main_x']=await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x")
        await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        # Highlight is intentionally retained on benign reruns/metric changes.
        # Start this keyboard toggle test from a known, unselected state.
        if await c.evaluate("!!document.querySelector('tr[data-selected=true]')"):
            await click('.cn-clear')
        await c.evaluate("document.querySelector('.cn-legend-item').scrollIntoView({block:'center'});document.querySelector('.cn-legend-item').focus()")
        await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r')
        await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13)
        assert await c.evaluate("!!document.querySelector('tr[data-selected=true]')")
        assert await c.evaluate("getComputedStyle(document.activeElement).outlineStyle==='solid'")
        await photo(f'keyboard-{w}');await click('.cn-clear')
        labels=await c.evaluate("[...document.querySelectorAll('.cn-tile')].map(e=>{let r=e.getBoundingClientRect(),children=[...e.children].filter(n=>getComputedStyle(n).display!=='none').map(n=>{let a=n.getBoundingClientRect();return {left:a.left,top:a.top,right:a.right,bottom:a.bottom}});return {tile:{left:r.left,top:r.top,right:r.right,bottom:r.bottom},children,title:e.title,size:e.dataset.size}})")
        for label in labels:
            assert label['title']
            for a in label['children']:
                assert a['left']>=label['tile']['left']-.1 and a['right']<=label['tile']['right']+.1
                assert a['top']>=label['tile']['top']-.1 and a['bottom']<=label['tile']['bottom']+.1
            for i,a in enumerate(label['children']):
                for b in label['children'][i+1:]:
                    assert min(a['bottom'],b['bottom'])<=max(a['top'],b['top'])+.1 or min(a['right'],b['right'])<=max(a['left'],b['left'])+.1
        colors=await c.evaluate("[...document.querySelectorAll('.cn-root *')].filter(e=>e.children.length===0&&e.textContent.trim()&&getComputedStyle(e).display!=='none').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))")
        for sample in colors:
            bg=[255,255,255,1]
            for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
            light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
            ratio=(light+.05)/(dark+.05);assert ratio>=4.5,sample;ratios.append(ratio)
        report['viewports'].append(view)
    report['contrast']={'samples':len(ratios),'minimum':min(ratios)}
    # Shared controller regression: changed code only opts Concentration into
    # 420ms fade. Existing page animation types must still begin and settle.
    report['motion_regression']={}
    for key,title,kind in [('home','Beranda','vertical'),('quality','Kualitas Portofolio','donut'),('marketing','Portofolio Marketing','dot')]:
        await c.evaluate('window.__cnEvents=[]');await nav(key,title)
        events=await c.evaluate('window.__cnEvents')
        assert any(e['kind']==kind and e['phase']=='start' for e in events),(key,events)
        assert await c.evaluate("[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
        report['motion_regression'][key]=True
    await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
    assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-concentration_redesign')")
    await photo('login-isolation')
    for selector,key in [('input[aria-label=Username]','username'),('input[type=password]','password')]:
        await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=private[key])
    await click('[data-testid=stFormSubmitButton] button');await wait("document.querySelector('h1')?.textContent==='Unggah & Validasi Data'");await idle()
    assert not await c.evaluate("!!document.querySelector('.st-key-executive_concentration_link,.cn-root')")
    report['admin_denied_and_login_isolation']=True
    await c.evaluate("window.removeEventListener('bmt:motion',window.__cnListener)")
    (output/'remaining.json').write_text(json.dumps(report,indent=2))
    print('Remaining empty/zero/unknown, real motion, keyboard/contrast/sidebar and regression checks passed.')


async def drilldowns(c,wait,idle,click,choose,output):
    cfg=json.loads((output/'fixture.json').read_text())
    from tests.mysql_support import get_test_connection
    from src.database.monitoring import get_monitoring
    from src.ui.shared.formatters import rupiah,number
    report=[]
    async def reset():
        await c.evaluate('[...document.querySelectorAll(".st-key-concentration_filters button")].find(e=>e.textContent.includes("Reset filter")).click()')
        await idle();await asyncio.sleep(.2)
    for grouping,m,s in [('sector',0,0),('marketing',1,1)]:
        await reset()
        if grouping=='sector':await choose('Marketing','Petugas A')
        else:
            await choose('Sektor','Perdagangan');await choose('Kelompokkan berdasarkan','Marketing')
        identifier=cfg['sectors'][s] if grouping=='sector' else cfg['marketing'][m]
        await click(f'[data-open="{identifier}"]')
        await wait('document.querySelector("h1")?.textContent==="Pemantauan & Prioritas"');await idle()
        actual=await c.evaluate("({marketing:document.querySelector('[role=combobox][aria-label=Marketing]').value,sector:document.querySelector('[role=combobox][aria-label=Sektor]').value,summary:document.querySelector('.pm-scope-summary').textContent,scope:document.querySelector('.st-key-monitor_scope').textContent})")
        assert actual['marketing']==('Petugas A' if m==0 else 'Petugas B') and actual['sector']==('Pertanian / Perkebunan' if s==0 else 'Perdagangan'),actual
        expected=get_monitoring(marketing_id=cfg['marketing'][m],sector_id=cfg['sectors'][s],scope='all',connection_factory=lambda:get_test_connection(database=cfg['database']))
        assert number(expected['summary']['contracts'])+' kontrak' in actual['summary']
        assert await c.evaluate('document.querySelector(".pm-scope-summary b").title')==rupiah(expected['summary']['outstanding_principal'])
        assert 'Semua Pembiayaan' in actual['scope']
        report.append(dict(grouping=grouping,both_dimensions_preserved=True,summary_matches_service=True))
        await click('.st-key-executive_concentration_link a');await wait('document.querySelector("h1")?.textContent==="Konsentrasi Portofolio"');await idle()
    (output/'drilldown-final.json').write_text(json.dumps(report,indent=2))
    print('Both drilldown dimensions and whole-scope totals verified against service.')


async def hover_cancel(c,wait,idle,click,choose,output):
    from decimal import Decimal
    before=await c.evaluate('window.BMTMotion.inspect().started')
    points=await c.evaluate("[...document.querySelectorAll('.cn-tile,.cn-legend-item')].map(e=>{let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}).filter(p=>p.y>0&&p.y<innerHeight)")
    for point in points:await c.call('Input.dispatchMouseEvent',type='mouseMoved',**point)
    await asyncio.sleep(.15)
    assert await c.evaluate('window.BMTMotion.inspect().started')==before
    await c.evaluate("window.__cnCancel=[];window.__cnCancelListener=e=>window.__cnCancel.push(e.detail);window.addEventListener('bmt:motion',window.__cnCancelListener)")
    await click('[data-metric=contracts]')
    await wait("document.querySelector('.cn-root')?.dataset.metric==='contracts'&&document.getAnimations().some(a=>a.effect?.target===document.querySelector('.cn-treemap'))")
    await click('[data-metric=outstanding]')
    await wait("document.querySelector('.cn-root')?.dataset.metric==='outstanding'")
    await idle();await asyncio.sleep(.5)
    assert await c.evaluate("window.__cnCancel.some(e=>e.phase==='cancel'&&e.kind==='treemap')")
    await choose('Sektor','Pertanian / Perkebunan',settle=False)
    await wait("document.querySelectorAll('.cn-tile').length===1&&document.querySelector('.cn-tile').title.includes('Pertanian')&&document.getAnimations().some(a=>a.effect?.target===document.querySelector('.cn-treemap'))")
    await choose('Sektor','Perdagangan',settle=False)
    await wait("document.querySelectorAll('.cn-tile').length===1&&document.querySelector('.cn-tile').title.includes('Perdagangan')")
    await idle();await asyncio.sleep(.5)
    actual=await c.evaluate("({metric:document.querySelector('.cn-root').dataset.metric,weight:document.querySelector('.cn-tile').dataset.weight,label:document.querySelector('.cn-tile-name').textContent,opacity:getComputedStyle(document.querySelector('.cn-treemap')).opacity,events:window.__cnCancel})")
    assert actual['metric']=='outstanding' and Decimal(actual['weight'])==Decimal('270000000.00') and actual['label']=='Perdagangan' and actual['opacity']=='1',actual
    actual['hover_no_replay']=True
    await c.evaluate("window.removeEventListener('bmt:motion',window.__cnCancelListener)")
    (output/'hover-cancel.json').write_text(json.dumps(actual,indent=2))
    print('Real hover does not replay; rapid metric/filter changes cancel old transitions and finish on latest values.')


if __name__=='__main__':
    driver.check=check;driver.main()
