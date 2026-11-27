"""Marketing checks through real app.py and synthetic normal login only."""
import asyncio
import base64
import json
import os
from decimal import Decimal
from pathlib import Path
import sys
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


class CDP(driver.CDP):
    def __init__(self,ws):super().__init__(ws);self.lock=asyncio.Lock()
    async def call(self,method,**params):
        async with self.lock:return await super().call(method,**params)


async def check(ws_url,url,output,check_feedback=False):
    try:await run(ws_url,url,output)
    finally:
        async with connect(ws_url) as ws:await driver.CDP(ws).call('Browser.close')


async def run(ws_url,url,output):
    phase=os.getenv('BMT_MARKETING_PHASE','before')
    if phase=='recording':
        import check_home_recording as recording
        recording.RECORDING=output/'marketing-motion.gif'
        return await recording.check(ws_url,url,output)
    private=json.loads((ROOT/'tests/.marketing-redesign-secret.json').read_text())
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await asyncio.sleep(.15)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await asyncio.sleep(.85)
        async def choose(label,text,settle=True):
            sel='[role=combobox][aria-label='+json.dumps(label)+']'
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
            await wait("document.querySelectorAll('[role=option]').length>0")
            await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(text)+')).click()')
            if settle:await idle();await asyncio.sleep(.7)
        async def reset():
            await c.evaluate('[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset filter")).click()')
            await idle();await asyncio.sleep(.7)
        async def geometry(sel):
            return await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(sel)+'),r=e.getBoundingClientRect(),s=getComputedStyle(e);return {width:r.width,height:r.height,font:s.fontFamily,background:s.backgroundColor}})()')
        await size(1440,900);await c.call('Page.navigate',url=url)
        await wait("!!document.querySelector('input[type=password]')");await idle()
        for sel,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
        await click('[data-testid=stFormSubmitButton] button');await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(.9)
        report={}
        if phase in ('before','after'):
            report['home']=await geometry('.home-plot')
            for key,title,sel in [('quality','Kualitas Portofolio','.qp-composition'),('concentration','Konsentrasi Portofolio','.cn-treemap')]:
                await nav(key,title);report[key]=await geometry(sel)
        await nav('marketing','Portofolio Marketing')
        if phase=='motion-final':
            return await motion_final(c,wait,idle,click,size,photo,choose,reset,output)
        if phase=='flow':
            return await functional(c,wait,idle,click,size,photo,nav,choose,reset,output,{},record_only=True)
        if phase=='before':
            await photo('before-1440');(output/'before.json').write_text(json.dumps(report,indent=2));print('Marketing baseline captured.');return
        if phase=='after':
            assert report==json.loads((output/'before.json').read_text()),'Other page styles changed'
            await functional(c,wait,idle,click,size,photo,nav,choose,reset,output,report)
        elif phase=='remaining':
            await remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private)


async def functional(c,wait,idle,click,size,photo,nav,choose,reset,output,report,record_only=False):
    from tests.mysql_support import get_test_connection
    from src.database.concentration import get_concentration
    from src.ui.shared.formatters import rupiah,percent,number
    cfg=json.loads((output/'fixture.json').read_text());factory=lambda:get_test_connection(database=cfg['database'])
    async def settle(metric='npf',**filters):
        expected=get_concentration(connection_factory=factory,group_by='marketing',**filters)
        await wait('document.querySelector(".mk-root")?.dataset.metric==='+json.dumps(metric));await idle()
        await asyncio.sleep(.65)
        actual=await c.evaluate("({table:document.querySelector('.mk-details table').textContent,summary:document.querySelector('.mk-summary').textContent,reference:document.querySelector('.mk-reference')?.dataset.value??null,rows:[...document.querySelectorAll('.mk-chart-row')].map(e=>({id:Number(e.dataset.pick),value:e.dataset.value,title:e.title,left:parseFloat(e.querySelector('.mk-point,.mk-bar')?.style.left??'0'),width:parseFloat(e.querySelector('.mk-bar')?.style.width??'0')})),low:document.querySelector('.mk-plot')?.dataset.low,high:document.querySelector('.mk-plot')?.dataset.high})")
        assert len(actual['rows'])==len(expected['groups'])
        assert rupiah(expected['totals']['outstanding_principal']) in actual['table']
        assert number(expected['totals']['active_contracts'])+' kontrak' in actual['summary']
        assert actual['reference']==(str(expected['totals']['npf_percent']) if metric=='npf' and expected['totals']['npf_percent'] is not None else None)
        assert Decimal(actual['low'])<=0
        for row in actual['rows']:
            group=next(g for g in expected['groups'] if g['id']==row['id']);k=group['kpis'];field='npf_percent' if metric=='npf' else 'overdue_principal';value=k[field]
            assert row['value']==('' if value is None else str(value))
            assert rupiah(k['npf_outstanding']) in row['title'] and rupiah(k['outstanding_principal']) in row['title']
            assert str(k['active_contracts'])+' kontrak' in row['title']
            for field in ('outstanding_principal','overdue_principal','npf_outstanding'):assert rupiah(k[field]) in actual['table']
            if value is not None:
                low,high=Decimal(actual['low']),Decimal(actual['high']);position=float((value-low)/(high-low)*100)
                assert abs((row['left'] if metric=='npf' else row['width'])-position)<.0001
        return expected
    await settle()
    report['flow']=[];recording=True
    async def capture():
        while recording:
            at=await c.evaluate('performance.now()');shot=await c.call('Page.captureScreenshot',format='jpeg',quality=78)
            (output/f'flow-{len(report["flow"]):03d}.jpg').write_bytes(base64.b64decode(shot['data']));report['flow'].append(at);await asyncio.sleep(.1)
    recorder=asyncio.create_task(capture())
    try:
        await click('[data-metric=arrears]');await settle('arrears')
        await choose('Sektor','Perdagangan');await settle('arrears',sector_id=cfg['sectors'][1])
        await click('[data-metric=npf]');await settle(sector_id=cfg['sectors'][1])
        await choose('Marketing','Marketing A');await settle(marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][1])
        await reset();await settle()
    finally:
        recording=False;await recorder;(output/'flow-times.json').write_text(json.dumps(report.pop('flow')))
    if record_only:
        print('Final presentation flow recorded with original frame timings.');return
    report['filter_metric_reset_service_match']=True
    started=await c.evaluate('window.BMTMotion.inspect().started')
    await click('.mk-chart-row');assert await c.evaluate("document.querySelectorAll('tr[data-selected=true]').length===1")
    await asyncio.sleep(.1);assert await c.evaluate('window.BMTMotion.inspect().started')==started
    await click('.mk-clear')
    report['viewports']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await nav('concentration','Konsentrasi Portofolio');await nav('marketing','Portofolio Marketing');await settle()
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        view=await c.evaluate("(()=>{let q=s=>document.querySelector(s),m=q('[data-testid=stMain]'),logo=q('.bmt-brand img'),r=logo.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth-m.clientWidth,logoPainted:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===logo,menus:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length,font:getComputedStyle(q('.mk-root')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter')}})()")
        assert view['overflow']<=1 and view['logoPainted'] and view['menus']==9 and view['fontLoaded'],view
        await photo(f'final-{w}')
        height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
        await size(w,height,dpr);await photo(f'final-{w}-full');await size(w,h,dpr)
        report['viewports'].append(view)
    await choose('Sektor','Perdagangan');await settle(sector_id=cfg['sectors'][1])
    await click(f'[data-open="{cfg["marketing"][0]}"]');await wait('document.querySelector("h1")?.textContent==="Pemantauan & Prioritas"');await idle()
    actual=await c.evaluate("({m:document.querySelector('[role=combobox][aria-label=Marketing]').value,s:document.querySelector('[role=combobox][aria-label=Sektor]').value})")
    assert actual=={'m':'Marketing A','s':'Perdagangan'},actual
    report['drilldown_filters']=actual
    (output/'functional.json').write_text(json.dumps(report,indent=2));print('Marketing functional/service and three viewport checks passed.')


async def motion_final(c,wait,idle,click,size,photo,choose,reset,output):
    from src.database.concentration import get_concentration
    from tests.mysql_support import get_test_connection
    from src.ui.shared.formatters import rupiah,compact_rupiah
    cfg=json.loads((output/'fixture.json').read_text())
    scopes=[get_concentration(group_by='marketing',sector_id=s,connection_factory=lambda:get_test_connection(database=cfg['database'])) for s in cfg['sectors']]
    report={}
    await click('[data-metric=arrears]')
    await wait("document.querySelector('.mk-root')?.dataset.metric==='arrears'&&document.getAnimations().some(a=>a.effect?.target.matches('.mk-bar'))")
    samples=[]
    for delay in (0,.08,.12,.4):
        if delay:await asyncio.sleep(delay)
        samples.append(await c.evaluate("[...document.querySelectorAll('.mk-bar')].filter(e=>parseFloat(e.style.width)>0).map(e=>({scale:new DOMMatrixReadOnly(getComputedStyle(e).transform).a,width:e.getBoundingClientRect().width}))"))
    assert any(0<s['scale']<1 for frame in samples for s in frame)
    assert all(s['scale']==1 for s in samples[-1])
    assert await c.evaluate("document.querySelector('.mk-distribution footer').textContent.includes('bukan outstanding KL/D/M')")
    report['bar_frames']=samples
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        bounds=await c.evaluate("(()=>{let panel=document.querySelector('.mk-panel').getBoundingClientRect();return [...document.querySelectorAll('.mk-bar-value')].map(e=>{let r=e.getBoundingClientRect();return {right:r.right,panelRight:panel.right}})})()")
        assert all(b['right']<=b['panelRight'] for b in bounds)
        await photo(f'final-arrears-{w}')
    await size(1440,900);await click('[data-metric=npf]');await wait("document.querySelector('.mk-root')?.dataset.metric==='npf'");await idle();await asyncio.sleep(.4)
    geometry=await c.evaluate("(()=>{let g=document.querySelector('.mk-grid').getBoundingClientRect(),low=Number(document.querySelector('.mk-plot').dataset.low),high=Number(document.querySelector('.mk-plot').dataset.high),ref=document.querySelector('.mk-reference'),r=ref.getBoundingClientRect();return {referenceError:Math.abs(r.x-g.x-Number(ref.dataset.value)/(high-low)*g.width),points:[...document.querySelectorAll('.mk-chart-row')].filter(e=>e.querySelector('.mk-point')).map(e=>{let r=e.querySelector('.mk-point i').getBoundingClientRect();return Math.abs(r.x+r.width/2-g.x-(Number(e.dataset.value)-low)/(high-low)*g.width)})}})()")
    assert geometry['referenceError']<1 and all(e<1 for e in geometry['points']),geometry
    report['pixel_geometry']=geometry
    # Change filter before an active chart transition finishes; only the last
    # source scope may survive, with correctly bound labels and reference.
    await choose('Sektor','Perdagangan',settle=False)
    await wait('document.querySelector(".mk-details table").textContent.includes('+json.dumps(rupiah(scopes[1]['totals']['outstanding_principal']))+')&&document.getAnimations().some(a=>a.effect?.target.matches(".mk-point i"))')
    await choose('Sektor','Pertanian',settle=False)
    await wait('document.querySelector(".mk-details table").textContent.includes('+json.dumps(rupiah(scopes[0]['totals']['outstanding_principal']))+')')
    await idle();await asyncio.sleep(.6)
    assert await c.evaluate('document.querySelector("[role=combobox][aria-label=Sektor]").value==="Pertanian"&&document.querySelector(".mk-summary").textContent.includes('+json.dumps(compact_rupiah(scopes[0]['totals']['outstanding_principal']))+')')
    report['rapid_filter_last_scope']=True
    await reset();await photo('final-1440')
    (output/'motion-final.json').write_text(json.dumps(report,indent=2));print('Intermediate/final bar geometry, pixel axis alignment and rapid filter scope verified.')


async def remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private):
    from check_workspace_polish import rgba,blend,luminance
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    from types import SimpleNamespace
    cfg=json.loads((output/'fixture.json').read_text());factory=lambda:get_test_connection(database=cfg['database'])
    report={}
    await choose('Marketing','Marketing Outstanding Nol');await choose('Sektor','Pertanian')
    await wait("document.querySelectorAll('.mk-chart-row').length===0")
    assert await c.evaluate("document.querySelector('.mk-details tbody').textContent.includes('Tidak ada kontrak')")
    await photo('empty-selection');await reset()
    await choose('Marketing','Marketing Outstanding Nol')
    await wait("document.querySelectorAll('.mk-unavailable').length===1&&!document.querySelector('.mk-reference')")
    assert await c.evaluate("document.querySelector('.mk-chart-row').dataset.value===''")
    await photo('zero-denominator');await click('[data-metric=arrears]');await idle();await asyncio.sleep(.6)
    assert await c.evaluate("[...document.querySelectorAll('.mk-bar')].every(e=>parseFloat(e.style.width)===0)")
    await reset();await choose('Marketing','UNKNOWN')
    assert await c.evaluate("document.querySelector('.mk-row-name').textContent.includes('belum terpetakan')")
    await reset();report['empty_zero_single_unknown_mapping']=True
    # Hover and a benign Streamlit rerun preserve both graph and local highlight.
    before=await c.evaluate('window.BMTMotion.inspect().started')
    points=await c.evaluate("[...document.querySelectorAll('.mk-chart-row')].map(e=>{let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}).filter(p=>p.y<innerHeight)")
    for p in points:await c.call('Input.dispatchMouseEvent',type='mouseMoved',**p)
    await click('.mk-chart-row');await asyncio.sleep(.1)
    assert await c.evaluate('window.BMTMotion.inspect().started')==before
    await c.evaluate("window.__mkPlot=document.querySelector('.mk-plot');document.querySelector('[aria-label=\"Cari menu\"]').focus()")
    await c.call('Input.insertText',text='Marketing')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13,**({'text':'\r'} if kind=='keyDown' else {}))
    await idle();await asyncio.sleep(.2)
    assert await c.evaluate("window.__mkPlot===document.querySelector('.mk-plot')&&!!document.querySelector('tr[data-selected=true]')")
    assert await c.evaluate('window.BMTMotion.inspect().started')==before
    await c.evaluate("(()=>{let e=document.querySelector('[aria-label=\"Cari menu\"]');e.focus();e.select()})()")
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Backspace',code='Backspace',windowsVirtualKeyCode=8)
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13,**({'text':'\r'} if kind=='keyDown' else {}))
    await idle();await click('.mk-clear');report['hover_and_ordinary_rerun_no_replay']=True
    # Observe actual intermediate transforms and cancel a transition in flight.
    await c.evaluate("window.__mkEvents=[];window.__mkListener=e=>window.__mkEvents.push(e.detail);window.addEventListener('bmt:motion',window.__mkListener);window.__mkClick=performance.now()")
    await click('[data-metric=arrears]')
    await wait("document.querySelector('.mk-root')?.dataset.metric==='arrears'&&document.getAnimations().some(a=>a.effect?.target.matches('.mk-bar'))")
    report['animation_sample']=await c.evaluate("({ready_ms:performance.now()-window.__mkClick,transforms:[...document.querySelectorAll('.mk-bar')].map(e=>getComputedStyle(e).transform),plotOpacity:getComputedStyle(document.querySelector('.mk-plot')).opacity})")
    assert any(t!='none' and t!='matrix(1, 0, 0, 1, 0, 0)' for t in report['animation_sample']['transforms'])
    await click('[data-metric=npf]');await wait("document.querySelector('.mk-root')?.dataset.metric==='npf'");await idle();await asyncio.sleep(.65)
    events=await c.evaluate('window.__mkEvents')
    assert any(e['phase']=='cancel' and e['kind']=='horizontal' for e in events)
    assert await c.evaluate("!document.querySelector('.mk-bar')&&document.querySelectorAll('.mk-point').length===5")
    report['rapid_metric_cancel']=events
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await c.evaluate('window.__mkEvents=[]');await click('[data-metric=arrears]');await wait("document.querySelector('.mk-root')?.dataset.metric==='arrears'");await idle()
    assert not await c.evaluate("window.__mkEvents.some(e=>e.phase==='start')")
    assert await c.evaluate("[...document.querySelectorAll('.mk-bar')].every(e=>getComputedStyle(e).transform==='none')")
    report['reduced_motion']=True;await c.call('Emulation.setEmulatedMedia',features=[]);await reset()
    report['viewports']=[];ratios=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await c.evaluate("document.querySelector('.mk-chart-row').scrollIntoView({block:'center'});document.querySelector('.mk-chart-row').focus()")
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13,**({'text':'\r'} if kind=='keyDown' else {}))
        assert await c.evaluate("!!document.querySelector('tr[data-selected=true]')&&getComputedStyle(document.activeElement).outlineStyle==='solid'")
        await photo(f'keyboard-{w}');await click('.mk-clear')
        # Label/value rows must not collide; final marker centers agree with
        # grid coordinates, and bounds stay inside the panel.
        boxes=await c.evaluate("[...document.querySelectorAll('.mk-chart-row')].map(e=>{let rect=n=>{let r=n.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom}},value=e.querySelector('.mk-point strong,.mk-unavailable');return {row:rect(e),name:rect(e.querySelector('.mk-row-name')),value:rect(value)}})")
        for box in boxes:assert box['name']['right']<=box['value']['x']+.1,box
        colors=await c.evaluate("[...document.querySelectorAll('.mk-root *')].filter(e=>e.children.length===0&&e.textContent.trim()&&getComputedStyle(e).display!=='none').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))")
        for sample in colors:
            bg=[255,255,255,1]
            for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
            light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
            ratio=(light+.05)/(dark+.05);assert ratio>=4.5,sample;ratios.append(ratio)
        report['viewports'].append({'width':w,'height':h,'dpr':dpr,'keyboard':True,'sidebar':True,'labels':True})
    report['contrast']={'samples':len(ratios),'minimum':min(ratios)}
    (output/'remaining-progress.json').write_text(json.dumps(report,indent=2))
    # Special published fixtures exercise UNKNOWN collectibility and all-zero
    # data; restore only this test database's pointer, preserving its history.
    try:
        f=SimpleNamespace(factory=factory,actor=cfg['user_id'])
        ActiveKPIMySQLTests.portfolio(f,[('UNKNOWN','100','100','2',0,0),('L','50','50','0',1,1)])
        await nav('home','Beranda');await nav('marketing','Portofolio Marketing')
        assert await c.evaluate("!document.querySelector('.mk-reference')&&document.querySelectorAll('.mk-unavailable').length===1&&document.querySelector('.mk-benchmark-note').textContent.includes('belum lengkap')")
        await photo('unknown-collectibility')
        ActiveKPIMySQLTests.portfolio(f,[('L','0','0','0',0,0),('M','0','0','0',1,1)])
        await nav('home','Beranda');await nav('marketing','Portofolio Marketing')
        assert await c.evaluate("!document.querySelector('.mk-reference,.mk-point')&&document.querySelectorAll('.mk-unavailable').length===2")
        await click('[data-metric=arrears]');await idle();await asyncio.sleep(.6)
        assert await c.evaluate("[...document.querySelectorAll('.mk-bar')].every(e=>parseFloat(e.style.width)===0)")
        await photo('all-zero');report['unknown_collectibility_all_zero_and_publication_refresh']=True
    finally:
        with factory() as connection:
            with connection.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(cfg['publication'],))
            connection.commit()
    report['regression']={}
    for key,title,kind in [('home','Beranda','vertical'),('quality','Kualitas Portofolio','donut'),('concentration','Konsentrasi Portofolio','treemap')]:
        await c.evaluate('window.__mkEvents=[]');await nav(key,title)
        events=await c.evaluate('window.__mkEvents')
        assert any(e['phase']=='start' and e['kind']==kind for e in events),(key,events)
        assert await c.evaluate("[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
        report['regression'][key]=True
    await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
    assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-marketing_redesign')")
    await photo('login-isolation')
    for sel,key in [('input[aria-label=Username]','username'),('input[type=password]','password')]:
        await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
    await click('[data-testid=stFormSubmitButton] button');await wait("document.querySelector('h1')?.textContent==='Unggah & Validasi Data'");await idle()
    assert not await c.evaluate("!!document.querySelector('.st-key-executive_marketing_link,.mk-root')")
    report['logout_login_and_admin_denied']=True
    await c.evaluate("window.removeEventListener('bmt:motion',window.__mkListener)")
    (output/'remaining.json').write_text(json.dumps(report,indent=2));print('Marketing edge cases, animations, accessibility and shared regressions passed.')


if __name__=='__main__':driver.check=check;driver.main()
