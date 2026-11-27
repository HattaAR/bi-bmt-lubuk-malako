"""Actual-app Beranda motion reproduction and after checks; synthetic login only."""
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
BASE=ROOT/'docs/screenshots/home-motion'


async def check(ws_url,url,output,check_feedback=False):
    after=os.getenv('BI_BMT_HOME_MOTION_PHASE')=='after'
    private=json.loads((ROOT/'tests/.home-motion-secret.json').read_text())
    report={'phase':'after' if after else 'before','traces':[],'views':[]}
    frames=[];frame_states=[]
    async with connect(ws_url,max_size=24000000) as ws:
        c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        a=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=a['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        await c.call('Page.addScriptToEvaluateOnNewDocument',source=(ROOT/'scripts/probe_home_motion.js').read_text())
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def nav(key):
            await click('.st-key-executive_'+key+'_link a')
            await wait("document.querySelector('h1')?.textContent==="+json.dumps({'home':'Beranda','quality':'Kualitas Portofolio'}[key]));await idle()
        async def choose(index,option):
            await c.evaluate('document.querySelectorAll(".st-key-executive_filters [role=combobox]")['+str(index)+'].focus()')
            for t in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=t,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
            await wait('document.querySelectorAll("[role=option]").length>'+str(option))
            await c.evaluate('document.querySelectorAll("[role=option]")['+str(option)+'].click()')
        async def metric(index):
            await c.evaluate("document.querySelector('.st-key-executive_composition_basis').scrollIntoView({block:'nearest'})")
            await c.evaluate('document.querySelectorAll(".st-key-executive_composition_basis button")['+str(index)+'].click()')
        async def reset():await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.textContent.includes('Reset filter')).click()")
        async def trace(label,action,record=False):
            await c.evaluate('HomeMotionProbe.begin('+json.dumps(label)+')')
            await action()
            start=asyncio.get_running_loop().time()
            while asyncio.get_running_loop().time()-start<1.65:
                if record:
                    shot=await c.call('Page.captureScreenshot',format='jpeg',quality=80,captureBeyondViewport=False)
                    frames.append(shot['data']);frame_states.append(await c.evaluate('performance.now()'))
                await asyncio.sleep(.055 if record else .035)
            r=await c.evaluate('HomeMotionProbe.end()');report['traces'].append(r)
            (output/'progress.json').write_text(json.dumps(report,indent=2))
            return r
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')");await idle()
        for selector,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=private[key])
        await c.evaluate("HomeMotionProbe.begin('login-entry')")
        await click('[data-testid=stFormSubmitButton] button');await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(1.1)
        report['traces'].append(await c.evaluate('HomeMotionProbe.end()'))
        if os.getenv('BI_BMT_HOME_MOTION_VISIBLE_ONLY')=='1':
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
                await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
                for index,name in ((0,'contracts'),(1,'outstanding')):
                    r=await trace(f'visible-{name}-{w}',lambda i=index:metric(i))
                    assert any(e['kind']=='vertical' and e['phase']=='start' for e in r['events'])
                    assert any(e['kind']=='number' and e['phase']=='start' for e in r['events'])
                    assert all(n['value']==n['final'] for n in r['samples'][-1]['numbers'])
                    typography=await c.evaluate("({font:getComputedStyle(document.querySelector('.home-plot-total [aria-hidden=true]')).fontSize,height:document.querySelector('.home-plot-total strong').getBoundingClientRect().height})")
                    assert typography['font']=='25px' and typography['height']==32,typography
                shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
                (output/f'home-visible-{w}.png').write_bytes(base64.b64decode(shot['data']))
            async def rapid_filter():
                await choose(0,1)
                await wait("document.querySelector('.home-plot [data-bmt-count]')?.dataset.bmtFinal==='Rp1,25 miliar'")
                assert await c.evaluate('BMTMotion.inspect().active>0')
                await choose(0,2)
            r=await trace('rapid-filter-last-second',rapid_filter)
            assert await c.evaluate("document.querySelector('.home-plot [data-bmt-count]').dataset.bmtFinal==='Rp720,00 juta'")
            assert all(n['value']==n['final'] for n in r['samples'][-1]['numbers'])
            (output/'visible-metrics.json').write_text(json.dumps(report,indent=2))
            print('Visible metric motion at all viewports and rapid-filter final result verified.')
            return
        if os.getenv('BI_BMT_HOME_MOTION_ENTRY_RERUN_ONLY')=='1':
            async def ordinary():
                await c.evaluate("(()=>{let e=document.querySelector('.st-key-executive_menu_search input');e.focus();e.select()})()")
                await c.call('Input.insertText',text=' ')
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
            r=await trace('entry-ordinary-rerun',ordinary)
            assert not any(e['phase']=='start' for e in r['events']),r['events']
            (output/'entry-rerun.json').write_text(json.dumps(report,indent=2))
            print('Ordinary rerun immediately after entry does not restart motion.')
            return
        await nav('quality')
        await trace('return-entry',lambda:nav('home'),record=True)
        await trace('marketing',lambda:choose(0,1),record=True)
        await trace('sector-combination',lambda:choose(1,1),record=True)
        await trace('metric-count-equal-shares',lambda:metric(0),record=True)
        await trace('metric-outstanding-equal-shares',lambda:metric(1),record=True)
        await trace('reset',reset,record=True)
        if after and os.getenv('BI_BMT_HOME_MOTION_RECORD_ONLY')!='1':
            await after_checks(c,trace,choose,metric,reset,nav,wait,idle,report,output)
        for i,frame in enumerate(frames):(output/f'flow-{i:03d}.jpg').write_bytes(base64.b64decode(frame))
        (output/'flow-times.json').write_text(json.dumps(frame_states))
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        await c.evaluate('HomeMotionProbe.dispose()')
        print('Home motion '+report['phase']+' traces captured; no credentials in output.')


async def after_checks(c,trace,choose,metric,reset,nav,wait,idle,report,output):
    def starts(r):return [e for e in r['events'] if e['phase']=='start']
    for r in report['traces']:
        if r['label'] in ('marketing','sector-combination','reset'):
            assert not any(e['kind'] in ('card','panel') for e in starts(r)),r['label']
        if r['label'].startswith('metric-'):
            assert any(e['kind']=='number' for e in starts(r)),r['label']
            assert len([e for e in starts(r) if e['kind']=='vertical'])==4,r['label']
        if r['label'] in ('login-entry','return-entry'):
            assert any(e['kind']=='panel' for e in starts(r))
            assert any(a['options']['duration']==300 for a in r['animations'])
        for a in r['animations']:assert a['options']['duration'] in (300,760)
    async def rapid():
        await metric(0);await wait("document.querySelector('.home-plot-total span')?.textContent==='Total kontrak aktif'")
        assert await c.evaluate('window.BMTMotion.inspect().active>0')
        await metric(1);await wait("document.querySelector('.home-plot-total span')?.textContent==='Total outstanding pokok'")
        await metric(0)
    await trace('rapid-metric-last-count',rapid)
    assert await c.evaluate("document.querySelector('.home-plot-total span').textContent==='Total kontrak aktif' && document.querySelector('.home-plot-total [data-bmt-count]').dataset.bmtFinal==='5 kontrak'")
    await trace('back-to-outstanding',lambda:metric(1))
    await trace('zero-outstanding',lambda:choose(0,3))
    assert await c.evaluate("document.querySelectorAll('.home-kpi')[3].textContent.includes('—') && document.querySelectorAll('[data-bmt-home-bar]').length===0")
    await trace('empty-combination',lambda:choose(1,1))
    assert await c.evaluate("document.querySelectorAll('[data-bmt-home-bar]').length===0 && document.querySelector('.home-kpis [data-bmt-count]').dataset.bmtFinal==='0'")
    assert not starts(report['traces'][-1]),'No fake data animation on empty result'
    await trace('reset-after-empty',reset)
    from tests.mysql_support import get_test_connection,test_database_name
    from src.database.active_kpis import get_active_kpis
    from src.ui.shared.formatters import number,compact_rupiah,percent
    cfg=json.loads((BASE/'fixture.json').read_text());db=test_database_name(cfg['database'])
    data=get_active_kpis(connection_factory=lambda:get_test_connection(database=db))
    expected=[number(data['kpis']['active_contracts']),compact_rupiah(data['kpis']['outstanding_principal']),compact_rupiah(data['kpis']['overdue_principal']),percent(data['kpis']['npf_percent'])]
    async def final_values():
        return await c.evaluate("[...document.querySelectorAll('.home-kpis [data-bmt-count]')].map(e=>({value:e.querySelector('[aria-hidden=true]').textContent,final:e.dataset.bmtFinal}))")
    assert [v['final'] for v in await final_values()]==expected
    # Sidebar-only rerun does not restart the data animations.
    before=await c.evaluate('BMTMotion.inspect()')
    await c.evaluate("(()=>{let e=document.querySelector('.st-key-executive_menu_search input');e.focus();e.select()})()")
    await c.call('Input.insertText',text='Beranda')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await wait("document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length===1");await idle()
    same=await c.evaluate('BMTMotion.inspect()');assert same['instance']==before['instance'] and same['started']==before['started']
    await c.evaluate("(()=>{let e=document.querySelector('.st-key-executive_menu_search input');e.focus();e.select()})()")
    await c.call('Input.insertText',text=' ')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await wait("document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length===9");await idle()
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
            await c.evaluate("document.querySelector('button[aria-label=\"Expand sidebar\"]').click()")
        await wait("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0")
        await nav('quality');await trace('return-'+str(w),lambda:nav('home'))
        await c.evaluate("document.querySelector('.home-kpis').scrollIntoView({block:'center'})")
        await wait('BMTMotion.inspect().active===0')
        assert all(v['value']==v['final'] for v in await final_values())
        geometry=await c.evaluate("(()=>{let m=document.querySelector('[data-testid=stMain]'),l=document.querySelector('.bmt-brand img').getBoundingClientRect();return {width:innerWidth,dpr:devicePixelRatio,overflow:m.scrollWidth>m.clientWidth+1,logoVisible:l.x>=0&&l.width===34}})()")
        assert not geometry['overflow'] and geometry['logoVisible'];report['views'].append(geometry)
        await trace('metric-count-'+str(w),lambda:metric(0));await trace('metric-outstanding-'+str(w),lambda:metric(1))
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
        (output/f'home-{w}.png').write_bytes(base64.b64decode(shot['data']))
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await nav('quality');r=await trace('reduced-return',lambda:nav('home'))
    assert not starts(r) and all(v['value']==v['final'] for v in await final_values())
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'no-preference'}])
    # Existing behavior outside Beranda remains 500ms, with real legacy targets.
    legacy=[]
    for key,selector in [('quality','.qp-root'),('concentration','.cn-root'),('marketing','.mk-root')]:
        await c.evaluate("window.__legacy=[];window.__legacyObserver=e=>window.__legacy.push(e.detail);addEventListener('bmt:motion',window.__legacyObserver)")
        await c.evaluate('document.querySelector(".st-key-executive_'+key+'_link a").click()')
        await wait('!!document.querySelector('+json.dumps(selector)+')');await idle()
        await wait('BMTMotion.inspect().active===0')
        state=await c.evaluate("({events:window.__legacy,finals:[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)})")
        assert state['finals'] and any(e['phase']=='start' for e in state['events'])
        legacy.append(dict(page=key,**state));await c.evaluate("removeEventListener('bmt:motion',window.__legacyObserver)")
    report['legacy']=legacy
    report['checks']={'trigger_rhythm':True,'rapid_last_result':True,'zero_empty':True,'ordinary_rerun_no_restart':True,'reduced_motion':True,'final_values':True,'legacy_motion':True}


if __name__=='__main__':driver.check=check;driver.main()
