"""Simulation redesign through original app.py, normal synthetic authentication."""
import asyncio
import base64
import json
import os
from decimal import Decimal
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
    phase=os.getenv('BMT_SIMULATION_PHASE','before')
    if phase=='recording':
        import check_home_recording as recording
        recording.RECORDING=output/'simulation-motion.gif'
        return await recording.check(ws_url,url,output)
    cfg=json.loads((output/'fixture.json').read_text())
    private=json.loads((ROOT/'tests/.simulation-redesign-secret.json').read_text())
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def button(text,root='document'):
            expression='[...'+root+'.querySelectorAll("button")].find(e=>e.textContent.includes('+json.dumps(text)+'))'
            await c.evaluate(expression+'.scrollIntoView({block:"center"})');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            p=await c.evaluate('(()=>{let r=('+expression+').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**p)
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.15)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a');await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await asyncio.sleep(.85)
        async def fill(sel,text):
            previous=await c.evaluate('document.querySelector('+json.dumps(sel)+').value')
            await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(sel)+');e.focus();e.select()})()');await c.call('Input.insertText',text=str(text))
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13,**({'text':'\r'} if kind=='keyDown' else {}))
            if sel=='.st-key-sim_months input' and previous!=str(text):
                await wait("!document.querySelector('.sm-step,.sm-result')")
            await idle();await asyncio.sleep(.15)
        async def choose(code):
            sel='[role=combobox][aria-label="Kontrak pembiayaan"]'
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center"})');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            p=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**p)
            await wait("document.querySelectorAll('[role=option]').length>0")
            await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(code)+')).click()')
            # A widget click can precede the running state acknowledgement;
            # wait for the server-rendered contract, not the old idle flag.
            await wait('document.querySelector(".sm-contract")?.textContent.includes('+json.dumps(code)+')')
            await idle()
        async def set_date(day='31',month='01',year='2024'):
            for part,value in (('day',day),('month',month),('year',year)):
                sel='.st-key-sim_start [role=spinbutton][data-type='+part+']'
                await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()')
                for digit in value:
                    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),**({'text':digit} if kind=='keyDown' else {}))
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
            await c.evaluate("document.querySelector('.st-key-simulation_assumptions h2').scrollIntoView({block:'center'})")
            p=await c.evaluate("(()=>{let r=document.querySelector('.st-key-simulation_assumptions h2').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**p)
            await wait('document.querySelector(".st-key-sim_start input[type=date]")?.value==='+json.dumps(year+'-'+month+'-'+day));await idle();await asyncio.sleep(.2)
        async def calculate(n=3):
            await fill('.st-key-sim_months input',n);await set_date();await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")')
            await wait('document.querySelectorAll(".sm-schedule tbody tr").length==='+str(n));await idle();await asyncio.sleep(.6)
        async def geometry(sel):
            return await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(sel)+'),r=e.getBoundingClientRect(),s=getComputedStyle(e);return {width:r.width,height:r.height,font:s.fontFamily,background:s.backgroundColor}})()')
        await size(1440,900);await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')");await idle()
        for sel,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
        await click('[data-testid=stFormSubmitButton] button');await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(.9)
        report={'home':await geometry('.home-plot')}
        await nav('quality','Kualitas Portofolio');report['quality']=await geometry('.qp-composition')
        await nav('monitoring','Pemantauan & Prioritas');code=cfg['codes']['1000000.01']
        if phase=='back':
            await fill('.st-key-monitor_search input',code)
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length===1')
        await click('[data-detail="'+code+'"]');await wait("!!document.querySelector('.pm-detail-summary')")
        await button('Simulasikan Pokok','document.querySelector("[role=dialog]")');await wait("!!document.querySelector('.sm-contract')");await idle()
        assert await c.evaluate('document.querySelector(".sm-contract").textContent.includes('+json.dumps(code)+')')
        assert not await c.evaluate("!!document.querySelector('.sm-result,.sm-step')")
        await photo(phase+'-form-1440')
        if phase=='back':
            await nav('monitoring','Pemantauan & Prioritas');await wait("!!document.querySelector('.pm-detail-summary')")
            assert await c.evaluate('document.querySelector(".pm-detail-heading").textContent.includes('+json.dumps(code)+')')
            assert await c.evaluate('document.querySelector(".st-key-monitor_search input").value==='+json.dumps(code))
            await button('Kembali ke daftar','document.querySelector("[role=dialog]")');await wait("!document.querySelector('[role=dialog]')")
            assert await c.evaluate('document.querySelectorAll(".pm-table button[data-detail]").length===1&&document.querySelector(".st-key-monitor_search input").value==='+json.dumps(code))
            (output/'return-state.json').write_text(json.dumps(dict(detail_code_preserved=True,search_preserved=True,filtered_list_preserved=True)))
            print('Returning to Monitoring preserves detail and filtered list state.');return
        if phase=='flow':
            await fill('.st-key-sim_months input',3);await set_date()
            frames=[];recording=True
            async def capture():
                while recording:
                    at=await c.evaluate('performance.now()');shot=await c.call('Page.captureScreenshot',format='jpeg',quality=78)
                    (output/f'flow-{len(frames):03d}.jpg').write_bytes(base64.b64decode(shot['data']));frames.append(at);await asyncio.sleep(.1)
            task=asyncio.create_task(capture())
            try:
                await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelectorAll('.sm-step-point').length===4");await asyncio.sleep(.6)
                await fill('.st-key-sim_months input',6);await asyncio.sleep(.2)
                await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelectorAll('.sm-step-point').length===7");await asyncio.sleep(.6)
            finally:
                recording=False;await task;(output/'flow-times.json').write_text(json.dumps(frames))
            print('Final real-pointer flow recorded: calculate, invalidate input, calculate again.');return
        if phase=='shots':
            await calculate(3)
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)");await photo(f'result-{w}')
                height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
                await size(w,height,dpr);await asyncio.sleep(.55);await photo(f'result-{w}-full');await size(w,h,dpr)
            await button('Reset','document.querySelector(".st-key-simulation_assumptions")');await wait("!document.querySelector('.sm-result')")
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)");await photo(f'form-{w}')
            print('Final form/result shots captured using real pointer interactions.');return
        if phase=='inspect':
            await calculate()
            diagnostic=await c.evaluate("({svg:document.querySelectorAll('.sm-step svg').length,paths:document.querySelectorAll('.sm-step path').length,html:document.querySelector('.sm-step-canvas')?.innerHTML.slice(0,1100)})")
            (output/'svg-diagnostic.json').write_text(json.dumps(diagnostic,indent=2));print('Sanitized graph DOM diagnostic saved.');return
        if phase=='before':
            await calculate();await photo('before-result-1440');(output/'before.json').write_text(json.dumps(report,indent=2));print('Original-app simulation form/result baseline captured.');return
        if phase=='after':
            assert report==json.loads((output/'before.json').read_text()),'Other page layout changed'
            await functional(c,wait,idle,click,button,size,photo,nav,choose,fill,set_date,calculate,output,report,cfg)
        elif phase=='remaining':await remaining(c,wait,idle,click,button,size,photo,nav,choose,fill,set_date,calculate,output,private,cfg)


async def functional(c,wait,idle,click,button,size,photo,nav,choose,fill,set_date,calculate,output,report,cfg):
    from src.services.simulation import simulate_principal
    from src.ui.shared.formatters import rupiah
    from datetime import date
    async def reconcile(amount,months):
        expected=simulate_principal(Decimal(amount),months,date(2024,1,31))
        actual=await c.evaluate("({points:[...document.querySelectorAll('.sm-step-point')].map(e=>({period:Number(e.dataset.period),date:e.dataset.date,payment:e.dataset.payment,balance:e.dataset.balance,title:e.title})),rows:[...document.querySelectorAll('.sm-schedule tbody tr')].map(e=>[...e.children].map(c=>c.textContent)),path:document.querySelector('.sm-step-line').getAttribute('d'),alternatives:document.querySelector('.st-key-simulation_comparison').textContent})")
        assert len(actual['points'])==months+1 and len(actual['rows'])==months
        assert Decimal(actual['points'][0]['balance'])==Decimal(amount)
        for p,r,row in zip(actual['points'][1:],expected['schedule'],actual['rows']):
            assert p['date']==str(r['date']) and Decimal(p['payment'])==r['principal'] and Decimal(p['balance'])==r['balance']
            assert row[2]==rupiah(r['principal']) and row[3]==rupiah(r['balance'])
        assert sum(Decimal(p['payment']) for p in actual['points'][1:])==Decimal(amount)
        assert Decimal(actual['points'][-1]['balance'])==0
        assert actual['path'].count('H')==months and actual['path'].count('V')==months and 'L' not in actual['path']
        for n in (6,12,18,months):assert str(n)+' bulan' in actual['alternatives']
        return actual
    await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await idle()
    assert not await c.evaluate("!!document.querySelector('.sm-step')")
    report['missing_date_rejected']=True
    recording=True;frames=[]
    async def capture():
        while recording:
            at=await c.evaluate('performance.now()');shot=await c.call('Page.captureScreenshot',format='jpeg',quality=78)
            (output/f'flow-{len(frames):03d}.jpg').write_bytes(base64.b64decode(shot['data']));frames.append(at);await asyncio.sleep(.1)
    await fill('.st-key-sim_months input',3);await set_date()
    await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,260)")
    recorder=asyncio.create_task(capture())
    try:
        await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelectorAll('.sm-step-point').length===4");await idle();await asyncio.sleep(.6)
        await reconcile('1000000.01',3)
        await fill('.st-key-sim_months input',6);await wait("!document.querySelector('.sm-step,.sm-schedule')")
        await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelectorAll('.sm-step-point').length===7");await idle();await asyncio.sleep(.6)
        await reconcile('1000000.01',6)
    finally:
        recording=False;await recorder;(output/'flow-times.json').write_text(json.dumps(frames))
    report['recording_frames']=len(frames)
    # Stable presentation shots and both metric sizes; dates/amounts all come
    # from the same service schedule, not alternate browser formulas.
    await calculate(3);report['reconciled']=await reconcile('1000000.01',3)
    report['viewports']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)");await asyncio.sleep(.5)
        view=await c.evaluate("(()=>{let m=document.querySelector('[data-testid=stMain]'),l=document.querySelector('.bmt-brand img'),r=l.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth-m.clientWidth,logoPainted:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===l,font:getComputedStyle(document.querySelector('.sm-step')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter')}})()")
        assert view['overflow']<=1 and view['logoPainted'] and view['fontLoaded'],view
        await photo(f'result-{w}')
        height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
        await size(w,height,dpr);await asyncio.sleep(.6);await photo(f'result-{w}-full');await size(w,h,dpr)
        report['viewports'].append(view)
    for amount,months in [('100.00',3),('0.02',4),('0.00',3)]:
        await choose(cfg['codes'][amount]);assert not await c.evaluate("!!document.querySelector('.sm-step')")
        await calculate(months);await reconcile(amount,months)
    await photo('zero-outstanding')
    await choose(cfg['codes']['1000000.01']);await calculate(3)
    await set_date('29','02','2024');await wait("!document.querySelector('.sm-step,.sm-schedule')")
    await button('Reset','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelector('.st-key-sim_start input[type=date]').value===''&&!document.querySelector('.sm-result,.sm-step')")
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)");await photo(f'form-{w}')
    report['input_contract_reset_zero_tiny_rounding']=True
    (output/'functional.json').write_text(json.dumps(report,indent=2));print('Simulation workflow, chart/table reconciliation, invalidation and three viewports passed.')


async def remaining(c,wait,idle,click,button,size,photo,nav,choose,fill,set_date,calculate,output,private,cfg):
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    from types import SimpleNamespace
    from check_workspace_polish import rgba,blend,luminance
    factory=lambda:get_test_connection(database=cfg['database'])
    report={}
    await fill('.st-key-sim_months input',3);await set_date()
    await c.evaluate("window.__smEvents=[];window.__smListener=e=>window.__smEvents.push(e.detail);window.addEventListener('bmt:motion',window.__smListener);window.__smClick=performance.now()")
    await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")')
    await wait("document.querySelectorAll('.sm-step-point').length===4&&document.getAnimations().some(a=>a.effect?.target.matches('[data-bmt-simulation-step]'))")
    samples=[]
    for delay in (0,.08,.12,.4):
        if delay:await asyncio.sleep(delay)
        samples.append(await c.evaluate("({at:performance.now()-window.__smClick,clip:getComputedStyle(document.querySelector('.sm-step-canvas')).clipPath,points:[...document.querySelectorAll('.sm-step-point')].map(e=>e.dataset.balance)})"))
    assert any(s['clip']!='none' for s in samples)
    assert samples[-1]['clip']=='none'
    assert all(s['points']==samples[0]['points'] for s in samples)
    assert not await c.evaluate("document.getAnimations().some(a=>a.effect?.target.closest('.sm-table-scroll'))")
    report['animation_samples']=samples
    await c.evaluate('window.__smEvents=[]');await fill('.st-key-sim_months input',4)
    assert not await c.evaluate("!!document.querySelector('.sm-step')")
    await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")')
    await wait("document.querySelectorAll('.sm-step-point').length===5&&document.getAnimations().some(a=>a.effect?.target.matches('[data-bmt-simulation-step]'))")
    await fill('.st-key-sim_months input',5);await wait("!document.querySelector('.sm-step,.sm-result')")
    assert await c.evaluate("window.__smEvents.some(e=>e.phase==='cancel')")
    await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelectorAll('.sm-step-point').length===6");await idle();await asyncio.sleep(.5)
    assert await c.evaluate("document.querySelectorAll('.sm-schedule tbody tr').length===5&&document.querySelector('.sm-step-point:last-child').dataset.balance==='0.00'")
    report['rapid_input_last_result']=True
    before=await c.evaluate('window.BMTMotion.inspect().started')
    await c.evaluate("document.querySelector('.sm-step').scrollIntoView({block:'center'})")
    points=await c.evaluate("[...document.querySelectorAll('.sm-step-point')].map(e=>{let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})")
    for p in points:await c.call('Input.dispatchMouseEvent',type='mouseMoved',**p)
    await asyncio.sleep(.1);assert await c.evaluate('window.BMTMotion.inspect().started')==before
    report['hover_no_replay']=True
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await fill('.st-key-sim_months input',3);await c.evaluate('window.__smEvents=[]')
    await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")');await wait("document.querySelectorAll('.sm-step-point').length===4");await idle()
    assert not await c.evaluate("window.__smEvents.some(e=>e.phase==='start')")
    report['reduced_motion']=True;await c.call('Emulation.setEmulatedMedia',features=[])
    ratios=[];report['viewports']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr)
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await c.evaluate("document.querySelector('.sm-step').scrollIntoView({block:'center'})")
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        await c.evaluate("document.querySelector('.sm-step-point').focus()")
        assert await c.evaluate("getComputedStyle(document.activeElement).outlineStyle==='solid'&&document.activeElement.getAttribute('aria-label').includes('sebelum pembayaran pertama')")
        await photo(f'keyboard-{w}')
        colors=await c.evaluate("[...document.querySelectorAll('.sm-result *,.sm-step *,.sm-contract *,.sm-info,.sm-warning,.sm-table-scroll th,.sm-table-scroll td')].filter(e=>e.children.length===0&&e.textContent.trim()&&getComputedStyle(e).display!=='none').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))")
        for sample in colors:
            bg=[255,255,255,1]
            for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
            light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
            ratio=(light+.05)/(dark+.05);assert ratio>=4.5,sample;ratios.append(ratio)
        main=await c.evaluate("({overflow:document.querySelector('[data-testid=stMain]').scrollWidth-document.querySelector('[data-testid=stMain]').clientWidth})")
        assert main['overflow']<=1
        report['viewports'].append(dict(width=w,height=h,dpr=dpr,keyboard=True,sidebar=True,overflow=main['overflow']))
    report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
    (output/'remaining-progress.json').write_text(json.dumps(report,indent=2))
    # Publication changed in the test database only: old contract/result must
    # be refused, not silently rebound. Restore the fixture pointer afterwards.
    try:
        ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),[('L','100','90','0',0,0)])
        await button('Hitung Simulasi','document.querySelector(".st-key-simulation_assumptions")')
        await wait("document.querySelector('.st-key-executive_simulation_page').textContent.includes('Publikasi aktif berubah')")
        assert not await c.evaluate("!!document.querySelector('.sm-result,.sm-step')")
        await photo('stale-publication');report['old_publication_refused']=True
    finally:
        with factory() as connection:
            with connection.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(cfg['publication'],))
            connection.commit()
    report['regression']={}
    for key,title,kind in [('home','Beranda','vertical'),('quality','Kualitas Portofolio','donut'),('marketing','Portofolio Marketing','dot')]:
        await c.evaluate('window.__smEvents=[]');await nav(key,title)
        events=await c.evaluate('window.__smEvents')
        assert any(e['phase']=='start' and e['kind']==kind for e in events),(key,events)
        assert await c.evaluate("[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
        report['regression'][key]=True
    await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
    assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-simulation_redesign')")
    await photo('login-isolation')
    for sel,key in [('input[aria-label=Username]','username'),('input[type=password]','password')]:
        await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
    await click('[data-testid=stFormSubmitButton] button');await wait("document.querySelector('h1')?.textContent==='Unggah & Validasi Data'");await idle()
    assert not await c.evaluate("!!document.querySelector('.st-key-executive_simulation_link,.sm-step')")
    report['logout_login_admin_denied']=True
    await c.evaluate("window.removeEventListener('bmt:motion',window.__smListener)")
    (output/'remaining.json').write_text(json.dumps(report,indent=2));print('Simulation animation/cancellation, accessibility, stale version and regressions passed.')


if __name__=='__main__':driver.check=check;driver.main()
