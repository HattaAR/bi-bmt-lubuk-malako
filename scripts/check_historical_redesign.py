"""Real app.py historical redesign checks using normal synthetic login."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
from websockets.asyncio.client import connect
from check_marketing_redesign import CDP
import check_login_visual as driver
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


async def check(ws_url,url,output,check_feedback=False):
    try:await run(ws_url,url,output)
    finally:
        async with connect(ws_url) as ws:await driver.CDP(ws).call('Browser.close')


async def run(ws_url,url,output):
    phase=os.getenv('BMT_HISTORICAL_PHASE','before')
    if phase=='recording':
        import check_home_recording as recording
        recording.RECORDING=output/'historical-motion.gif'
        return await recording.check(ws_url,url,output)
    private=json.loads((ROOT/'tests/.historical-redesign-secret.json').read_text())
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
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.15)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a');await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await asyncio.sleep(.85)
        async def choose(label,text,settle=True):
            sel='[role=combobox][aria-label='+json.dumps(label)+']'
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center"})');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            p=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**p)
            await wait("document.querySelectorAll('[role=option]').length>0")
            await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(text)+')).click()')
            if settle:await idle();await asyncio.sleep(.7)
        async def reset():await click('.st-key-historical_filters [data-testid=stButton] button');await idle();await asyncio.sleep(.7)
        async def geometry(sel):
            return await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(sel)+'),r=e.getBoundingClientRect(),s=getComputedStyle(e);return {width:r.width,height:r.height,font:s.fontFamily,background:s.backgroundColor}})()')
        await size(1440,900);await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')");await idle()
        for sel,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
        await click('[data-testid=stFormSubmitButton] button');await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(.9)
        report={}
        if phase in ('before','after'):
            report['home']=await geometry('.home-plot')
            await nav('marketing','Portofolio Marketing');report['marketing']=await geometry('.mk-panel')
        await nav('historical','Analisis Historis')
        if phase=='shots':return await final_shots(c,wait,size,photo,output)
        if phase=='flow':
            recording=True;frames=[]
            async def capture():
                while recording:
                    at=await c.evaluate('performance.now()');shot=await c.call('Page.captureScreenshot',format='jpeg',quality=78)
                    (output/f'flow-{len(frames):03d}.jpg').write_bytes(base64.b64decode(shot['data']));frames.append(at);await asyncio.sleep(.1)
            recorder=asyncio.create_task(capture())
            try:
                await asyncio.sleep(.25)
                await choose('Durasi kontrak','90')
                assert await c.evaluate("[...document.querySelectorAll('.hi-stacked')].filter(e=>Number(e.dataset.denominator)===0).length===3")
                await asyncio.sleep(.35);await reset();await asyncio.sleep(.2)
                assert await c.evaluate("[...document.querySelectorAll('.hi-stacked')].every(e=>Number(e.dataset.denominator)>0)")
            finally:
                recording=False;await recorder;(output/'flow-times.json').write_text(json.dumps(frames))
            print('Recorded duration filter -> three empty groups -> reset with original capture intervals.');return
        if phase=='reset-motion':
            await choose('Durasi kontrak','90')
            await c.evaluate("window.__hiResetEvents=[];window.__hiResetListener=e=>window.__hiResetEvents.push(e.detail);window.addEventListener('bmt:motion',window.__hiResetListener)")
            await reset()
            count=await c.evaluate("window.__hiResetEvents.filter(e=>e.phase==='start'&&e.kind==='composition').length")
            (output/'reset-motion.json').write_text(json.dumps(dict(changed_groups_replayed=count,expected=3)))
            assert count==3,f'Expected three groups returning from empty to replay; got {count}'
            print('Reset replays only the three changed groups; unchanged group remains stable.');return
        if phase=='finish':
            report=json.loads((output/'remaining-progress.json').read_text())
            await c.evaluate("window.__hiEvents=[];window.__hiListener=e=>window.__hiEvents.push(e.detail);window.addEventListener('bmt:motion',window.__hiListener)")
            return await finish_remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private,report)
        if phase=='before':
            await photo('before-1440');(output/'before.json').write_text(json.dumps(report,indent=2));print('Historical original-app baseline captured.');return
        if phase=='after':
            assert report==json.loads((output/'before.json').read_text()),'Other page geometry/style changed'
            await functional(c,wait,idle,click,size,photo,nav,choose,reset,output,report)
        elif phase=='remaining':await remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private)


async def functional(c,wait,idle,click,size,photo,nav,choose,reset,output,report):
    from tests.mysql_support import get_test_connection
    from src.database.historical_analysis import get_historical_summary
    from src.ui.shared.formatters import number,percent
    cfg=json.loads((output/'fixture.json').read_text());factory=lambda:get_test_connection(database=cfg['database'])
    async def settle(**filters):
        expected=get_historical_summary(connection_factory=factory,**filters);await idle();await asyncio.sleep(.65)
        actual=await c.evaluate("({counts:[...document.querySelectorAll('.hi-kpis [data-bmt-final]')].map(e=>e.dataset.bmtFinal),scope:document.querySelector('.hi-scope').textContent,tracks:[...document.querySelectorAll('.hi-stacked')].map(e=>({key:e.dataset.group,n:Number(e.dataset.denominator),title:e.title,label:e.parentElement.querySelector('.hi-group-label').textContent,segments:[...e.querySelectorAll('.hi-segment')].map(s=>({count:Number(s.dataset.contracts),share:Number(s.dataset.share),width:s.getBoundingClientRect().width,total:e.getBoundingClientRect().width}))}))})")
        assert actual['counts']==[number(expected[k]) for k in ('contracts','on_time','late')]+[number(expected['quality']['excluded_dates'])]
        assert number(expected['quality']['source_rows'])+' record' in actual['scope']
        for track,g in zip(actual['tracks'],expected['duration_groups']):
            assert track['n']==g['contracts'] and track['key']==g['key']
            assert sum(s['count'] for s in track['segments'])==g['contracts']
            if g['contracts']:
                assert abs(sum(s['share'] for s in track['segments'])-100)<1e-9
                for segment in track['segments']:assert abs(segment['width']/segment['total']*100-segment['share'])<.01
            else:assert not track['segments']
            assert number(g['contracts'])+' record' in track['title']
            median=g['median_late_days']
            days=number(median,1 if median is not None and median % 1 else 0)
            assert ('median '+days+(' hari' if median is not None else '')) in track['label']
        return expected
    await settle();recording=True;frames=[]
    async def capture():
        while recording:
            at=await c.evaluate('performance.now()');shot=await c.call('Page.captureScreenshot',format='jpeg',quality=78)
            (output/f'flow-{len(frames):03d}.jpg').write_bytes(base64.b64decode(shot['data']));frames.append(at);await asyncio.sleep(.1)
    recorder=asyncio.create_task(capture())
    try:
        await choose('Tahun realisasi','2020');await settle(year=2020)
        await choose('Durasi kontrak','91');await settle(year=2020,duration='180')
        await choose('Nominal pembiayaan','Rp50.000.000');await settle(year=2020,duration='180',nominal='menengah')
        await reset();await settle()
    finally:
        recording=False;await recorder;(output/'flow-times.json').write_text(json.dumps(frames))
    report['filters_reset_service_match']=True;report['viewports']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await nav('home','Beranda');await nav('historical','Analisis Historis');await settle()
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        view=await c.evaluate("(()=>{let m=document.querySelector('[data-testid=stMain]'),e=document.querySelector('.bmt-brand img'),r=e.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth-m.clientWidth,logoPainted:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e,font:getComputedStyle(document.querySelector('.hi-root')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter')}})()")
        assert view['overflow']<=1 and view['logoPainted'] and view['fontLoaded'],view
        await photo(f'final-{w}');height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
        await size(w,height,dpr);await photo(f'final-{w}-full');await size(w,h,dpr);report['viewports'].append(view)
    (output/'functional.json').write_text(json.dumps(report,indent=2));print('Historical counts, denominators, filters and three viewports match service.')


async def remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private):
    from tests.mysql_support import get_test_connection
    from src.database.historical_analysis import get_historical_summary
    from src.ui.shared.formatters import number
    from check_workspace_polish import rgba,blend,luminance
    cfg=json.loads((output/'fixture.json').read_text());factory=lambda:get_test_connection(database=cfg['database'])
    report={}
    for year,kind in ((2021,'hi-on'),(2022,'hi-late')):
        await choose('Tahun realisasi',str(year))
        assert await c.evaluate('[...document.querySelectorAll(".hi-segment")].every(e=>e.classList.contains('+json.dumps(kind)+')&&Number(e.dataset.share)===100)')
        assert await c.evaluate("document.querySelectorAll('.hi-segment').length===4")
        await photo('all-on-time' if year==2021 else 'all-late')
    await choose('Tahun realisasi','2023')
    assert await c.evaluate("!document.querySelector('.hi-segment')&&document.querySelector('.hi-kpis>div:last-child [data-bmt-final]').dataset.bmtFinal==='3'")
    await photo('only-exclusions');await reset()
    await choose('Tahun realisasi','2021');await choose('Durasi kontrak','90');await choose('Nominal pembiayaan','> Rp50')
    assert await c.evaluate("!document.querySelector('.hi-segment')&&document.querySelector('.hi-kpis [data-bmt-final]').dataset.bmtFinal==='0'")
    await photo('empty-selection');await reset();report['single_outcome_excluded_empty']=True
    await click('[data-testid=stExpander] summary')
    expected=get_historical_summary(connection_factory=factory)
    text=await c.evaluate("document.querySelector('[data-testid=stExpander]').textContent")
    assert 'tanggal dikecualikan' in text and '3' in text and 'tidak valid' in text
    await photo('quality-report')
    # Every source record is accounted for, and counters have accessible final text.
    assert expected['quality']['source_rows']==expected['quality']['in_scope']+expected['quality']['excluded_filters']+expected['quality']['unassignable_filters']
    points=await c.evaluate("[...document.querySelectorAll('.hi-stacked')].map(e=>{let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}).filter(p=>p.y<innerHeight)")
    started=await c.evaluate('window.BMTMotion.inspect().started')
    for p in points:await c.call('Input.dispatchMouseEvent',type='mouseMoved',**p)
    await click('[data-testid=stExpander] summary');await asyncio.sleep(.1)
    assert await c.evaluate('window.BMTMotion.inspect().started')==started
    report['hover_expander_no_replay']=True
    # Sample active number and composition animations, then cancel with a
    # second filter while they are running. Final data must match latest scope.
    await c.evaluate("window.__hiEvents=[];window.__hiListener=e=>window.__hiEvents.push(e.detail);window.addEventListener('bmt:motion',window.__hiListener);window.__hiClick=performance.now()")
    await choose('Tahun realisasi','2020',settle=False)
    final=number(get_historical_summary(year=2020,connection_factory=factory)['contracts'])
    await wait('document.querySelector(".hi-kpis [data-bmt-final]")?.dataset.bmtFinal==='+json.dumps(final)+'&&window.__hiEvents.some(e=>e.phase==="start"&&e.kind==="number")')
    samples=[]
    for delay in (0,.1,.15):
        if delay:await asyncio.sleep(delay)
        samples.append(await c.evaluate("({at:performance.now()-window.__hiClick,visual:document.querySelector('.hi-kpis [aria-hidden=true]').textContent,final:document.querySelector('.hi-kpis [data-bmt-final]').dataset.bmtFinal,mask:[...document.querySelectorAll('[data-bmt-history-stack]')].map(e=>({cover:parseFloat(getComputedStyle(e,'::after').width),width:e.getBoundingClientRect().width}))})"))
    assert any(s['visual']!=s['final'] for s in samples)
    assert any(0<m['cover']<m['width'] for s in samples for m in s['mask'])
    await choose('Tahun realisasi','2022',settle=False)
    await wait("document.querySelector('.hi-kpis [data-bmt-final]')?.dataset.bmtFinal==='4'&&document.querySelector('.hi-kpis>div:nth-child(2) [data-bmt-final]')?.dataset.bmtFinal==='0'")
    await idle();await asyncio.sleep(.7)
    assert await c.evaluate("[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
    assert await c.evaluate("window.__hiEvents.some(e=>e.phase==='cancel')")
    report['animation_samples']=samples;report['rapid_filter_cancelled']=True
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await c.evaluate('window.__hiEvents=[]');await reset()
    assert not await c.evaluate("window.__hiEvents.some(e=>e.phase==='start')")
    assert await c.evaluate("[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
    report['reduced_motion']=True;await c.call('Emulation.setEmulatedMedia',features=[])
    (output/'remaining-progress.json').write_text(json.dumps(report,indent=2))
    return await finish_remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private,report)


async def finish_remaining(c,wait,idle,click,size,photo,nav,choose,reset,output,private,report):
    from tests.mysql_support import get_test_connection
    from check_workspace_polish import rgba,blend,luminance
    cfg=json.loads((output/'fixture.json').read_text());factory=lambda:get_test_connection(database=cfg['database'])
    ratios=[];report['viewports']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await c.evaluate("document.querySelector('.hi-stacked').scrollIntoView({block:'center'});document.querySelector('.hi-stacked').focus()")
        # Focus-visible follows keyboard modality; programmatic focus after a
        # mouse click is not itself evidence of keyboard navigation.
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        await c.evaluate("document.querySelector('.hi-stacked').focus()")
        assert await c.evaluate("document.activeElement.matches('.hi-stacked')&&getComputedStyle(document.activeElement).outlineStyle==='solid'&&document.activeElement.getAttribute('aria-label').includes('kontrak layak')")
        await photo(f'keyboard-{w}')
        colors=await c.evaluate("[...document.querySelectorAll('.hi-root *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!e.closest('[aria-hidden=true]')&&getComputedStyle(e).display!=='none').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))")
        # Segment labels are aria-hidden visual duplicates; test their colors too.
        colors+=await c.evaluate("[...document.querySelectorAll('.hi-segment')].filter(e=>e.textContent).map(e=>({color:getComputedStyle(e).color,bgs:[getComputedStyle(e).backgroundColor]}))")
        for sample in colors:
            bg=[255,255,255,1]
            for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
            light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
            ratio=(light+.05)/(dark+.05);assert ratio>=4.5,sample;ratios.append(ratio)
        report['viewports'].append(dict(width=w,height=h,dpr=dpr,sidebar=True,keyboard=True))
    report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
    (output/'remaining-progress.json').write_text(json.dumps(report,indent=2))
    # No publication is a real empty state, never an active-data substitute.
    with factory() as connection:
        with connection.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='historical'")
        connection.commit()
    try:
        await nav('home','Beranda');await nav('historical','Analisis Historis')
        await wait("!!document.querySelector('.hi-empty')")
        assert not await c.evaluate("!!document.querySelector('.hi-kpis,.hi-stacked')")
        for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await size(w,h,dpr);await photo(f'no-publication-{w}')
        report['no_publication']=True
    finally:
        with factory() as connection:
            with connection.cursor() as q:q.execute("INSERT INTO current_publications(dataset_kind,publication_id) VALUES('historical',%s)",(cfg['historical_publication'],))
            connection.commit()
    report['regression']={}
    for key,title,kind in [('home','Beranda','vertical'),('quality','Kualitas Portofolio','donut'),('marketing','Portofolio Marketing','dot')]:
        await c.evaluate('window.__hiEvents=[]');await nav(key,title)
        events=await c.evaluate('window.__hiEvents')
        assert any(e['phase']=='start' and e['kind']==kind for e in events),(key,events)
        assert await c.evaluate("[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
        report['regression'][key]=True
    await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
    assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-historical_redesign')")
    await photo('login-isolation')
    for sel,key in [('input[aria-label=Username]','username'),('input[type=password]','password')]:
        await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
    await click('[data-testid=stFormSubmitButton] button');await wait("document.querySelector('h1')?.textContent==='Unggah & Validasi Data'");await idle()
    assert not await c.evaluate("!!document.querySelector('.st-key-executive_historical_link,.hi-root')")
    report['logout_login_and_admin_denied']=True
    await c.evaluate("window.removeEventListener('bmt:motion',window.__hiListener)")
    (output/'remaining.json').write_text(json.dumps(report,indent=2));print('Historical outcomes/exclusions, motion, accessibility, empty state and regressions passed.')


async def final_shots(c,wait,size,photo,output):
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        await asyncio.sleep(.7);await photo(f'final-{w}')
        height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
        await size(w,height,dpr)
        await wait("!document.getAnimations().some(a=>a.effect?.target.closest?.('.hi-root'))")
        assert await c.evaluate("[...document.querySelectorAll('[data-bmt-history-stack]')].every(e=>parseFloat(getComputedStyle(e,'::after').width)===0)")
        await photo(f'final-{w}-full');await size(w,h,dpr)
    (output/'capture-final.json').write_text(json.dumps(dict(final_masks_zero=True,full_height_waits_for_newly_visible_animations=True)))
    print('Final viewport/full-page screenshots captured after newly visible stacks settle.')


if __name__=='__main__':driver.check=check;driver.main()
