"""Real app.py history checks, synthetic authentication and isolated SQL fixtures."""
import asyncio
import base64
from datetime import date
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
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
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    from src.database.history_trends import get_history_trends
    from check_workspace_polish import rgba,blend,luminance
    phase=os.getenv('BMT_HISTORY_PHASE','main')
    cfg=json.loads((output/('empty/fixture.json' if phase=='empty' else 'fixture.json')).read_text())
    private=json.loads((ROOT/'tests/.history-redesign-secret.json').read_text())
    factory=lambda:get_test_connection(database=cfg['database'])
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            await photo('failure-'+phase);raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def pointer(sel):
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(sel)+').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.15)
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a');await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await asyncio.sleep(.35)
        async def login(admin=False):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for sel,key in [('input[aria-label=Username]','username' if admin else 'executive_username'),('input[type=password]','password' if admin else 'executive_password')]:
                await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=private[key])
            await click('[data-testid=stFormSubmitButton] button')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps('Unggah & Validasi Data' if admin else 'Beranda'));await idle()
        async def expander(label,opened):
            expr='[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes('+json.dumps(label)+'))'
            if await c.evaluate(expr+'.parentElement.open')!=opened:await c.evaluate(expr+'.click()')
            await asyncio.sleep(.1)
        async def reconcile():
            r=get_history_trends(connection_factory=factory)
            ids=await c.evaluate("[...document.querySelectorAll('.rt-reports-frame tr[data-publication]')].map(e=>({id:Number(e.dataset.publication),current:e.dataset.current==='true'}))")
            assert ids==[dict(id=x['publication_id'],current=bool(r['current'] and x['publication_id']==r['current']['publication_id'])) for x in r['reports']],ids
            assert not await c.evaluate("!!document.querySelector('.st-key-trend_periods,[data-testid=stPlotlyChart],.st-key-history_redesign [data-testid=stButtonGroup]')")
            assert not r['readiness']['available']
            return r
        async def full_photo(name,w,h,dpr):
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
            await size(w,max(h,height),dpr);await asyncio.sleep(.35);await photo(name);await size(w,h,dpr)
        await size(1440,900);await c.call('Page.navigate',url=url);await login()
        await c.evaluate("window.__rtEvents=[];window.__rtListener=e=>window.__rtEvents.push(e.detail);window.addEventListener('bmt:motion',window.__rtListener)")
        await nav('history_trends','Riwayat & Tren')
        r=await reconcile();report={'initial_reports':len(r['reports']),'initial_readiness':r['readiness'],'viewports':[]}
        if phase=='focus':
            await c.evaluate("document.querySelector('.st-key-trend_report_details summary').focus()")
            styles=await c.evaluate("[document.querySelector('.st-key-trend_report_details summary'),document.querySelector('.st-key-trend_report_details details')].map(e=>({tag:e.tagName,shadow:getComputedStyle(e).boxShadow,outline:getComputedStyle(e).outline,border:getComputedStyle(e).border}))")
            (output/'focus-styles.json').write_text(json.dumps(styles,indent=2));print('Native expander focus styles measured.');return
        if phase=='final':
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
                await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
                await full_photo(f'final-history-{w}',w,h,dpr)
                await expander('Detail metadata laporan',True);await wait("!!document.querySelector('.rt-detail')");await idle()
                await pointer('.st-key-trend_report_selection .react-aria-ComboBox button[aria-label=Open]')
                await wait("document.querySelectorAll('[role=option]').length>0")
                await c.evaluate("[...document.querySelectorAll('[role=option]')].find(e=>e.textContent.includes('posisi belum dikonfirmasi')).click()")
                await wait("document.querySelector('.rt-detail h3')?.textContent.includes('posisi belum dikonfirmasi')")
                await idle();await asyncio.sleep(.3)
                await full_photo(f'final-detail-{w}',w,h,dpr)
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
                await c.evaluate("document.querySelector('.st-key-trend_report_details summary').focus()")
                assert await c.evaluate("getComputedStyle(document.activeElement).outlineStyle==='solid'&&getComputedStyle(document.activeElement).boxShadow==='none'")
                assert await c.evaluate("document.querySelector('[data-testid=stMain]').scrollWidth===document.querySelector('[data-testid=stMain]').clientWidth")
                await expander('Detail metadata laporan',False);await wait("!document.querySelector('.rt-detail')")
                report['viewports'].append(dict(width=w,height=h,dpr=dpr,focus_teal_only=True,overflow=0,selection_updated=True))
            (output/'final.json').write_text(json.dumps(report,indent=2));print('Final three-viewport screenshots, metadata selection and teal focus passed.');return
        if phase=='empty':
            assert not r['reports'] and not r['inventory'] and r['current'] is None
            assert await c.evaluate("document.querySelector('.rt-current').textContent.includes('Belum ada publikasi aktif')")
            await expander('Detail metadata laporan',True);await wait("document.querySelector('.st-key-trend_reports').textContent.includes('Belum ada metadata')")
            assert not await c.evaluate("!!document.querySelector('.rt-detail,[data-testid=stDataFrame]')")
            await expander('Detail metadata laporan',False)
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                overflow=await c.evaluate("document.querySelector('[data-testid=stMain]').scrollWidth-document.querySelector('[data-testid=stMain]').clientWidth")
                assert overflow<=1
                report['viewports'].append(dict(width=w,height=h,dpr=dpr,overflow=overflow))
                await full_photo(f'empty-{w}-full',w,h,dpr)
            (output/'empty.json').write_text(json.dumps(report,indent=2));print('No-publication state passed through original app.');return
        assert len(r['reports'])==1 and r['readiness']['unknown_positions']==1
        assert not await c.evaluate("!!document.querySelector('.rt-detail,[data-testid=stDataFrame]')")
        assert any(e['phase']=='start' and e['kind']=='panel' for e in await c.evaluate('window.__rtEvents'))
        ratios=[]
        for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await size(w,h,dpr)
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
            await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            visible=await c.evaluate("(()=>{let l=document.querySelector('.bmt-brand img'),r=l.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===l})()")
            assert visible
            assert await c.evaluate("document.fonts.check('12px BmtExecutiveInter')")
            await photo(f'history-{w}');await full_photo(f'history-{w}-full',w,h,dpr)
            await expander('Detail metadata laporan',True);await wait("!!document.querySelector('.rt-detail')");await idle();await asyncio.sleep(.3)
            assert not await c.evaluate("!!document.querySelector('[data-testid=stDataFrame]')")
            await full_photo(f'detail-{w}-full',w,h,dpr)
            await c.evaluate("document.querySelector('.rt-table-scroll').scrollIntoView({block:'center'});document.querySelector('.rt-table-scroll').focus()")
            assert await c.evaluate("getComputedStyle(document.activeElement).outlineStyle==='solid'")
            await c.call('Input.dispatchKeyEvent',type='keyDown',key='Tab',code='Tab',windowsVirtualKeyCode=9)
            await c.call('Input.dispatchKeyEvent',type='keyUp',key='Tab',code='Tab',windowsVirtualKeyCode=9)
            assert await c.evaluate("document.activeElement.tagName==='SUMMARY'&&getComputedStyle(document.activeElement).outlineStyle==='solid'")
            colors=await c.evaluate("[...document.querySelectorAll('.st-key-history_redesign *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!e.closest('[data-testid=stIconMaterial]')&&getComputedStyle(e).display!=='none').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))")
            for sample in colors:
                bg=[255,255,255,1]
                for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
                light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
                ratio=(light+.05)/(dark+.05);assert ratio>=4.5,sample;ratios.append(ratio)
            assert await c.evaluate("[...document.querySelectorAll('.rt-table-scroll tbody tr')].every(e=>e.getAnimations().length===0)")
            await expander('Detail metadata laporan',False);await wait("!document.querySelector('.rt-detail')")
            await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            geometry=await c.evaluate("({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.querySelector('[data-testid=stMain]').scrollWidth-document.querySelector('[data-testid=stMain]').clientWidth,font:getComputedStyle(document.querySelector('.rt-current')).fontFamily})")
            assert geometry['overflow']<=1;report['viewports'].append(geometry)
        report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
        events=await c.evaluate('window.__rtEvents.length')
        # A harmless expander rerun must not restart the report panel animation.
        await expander('Kapan tren dapat ditampilkan?',True);await idle();await asyncio.sleep(.3)
        assert not any(e['phase']=='start' and e['kind']=='panel' for e in (await c.evaluate('window.__rtEvents'))[events:])
        await expander('Kapan tren dapat ditampilkan?',False)
        await expander('Riwayat pencatatan, unggah, dan publikasi',True);await wait("!!document.querySelector('[data-testid=stDataFrame]')");await idle()
        await photo('events-open')
        await expander('Riwayat pencatatan, unggah, dan publikasi',False);await wait("!document.querySelector('[data-testid=stDataFrame]')")
        report['lazy_detail_events_and_no_replay']=True
        # New publications/corrections in the dedicated test DB only. No Excel/ETL.
        cases=[]
        for name,position in [('Laporan posisi Januari',date(2026,1,31)),('Koreksi posisi Januari',date(2026,1,31)),('Laporan posisi Februari',date(2026,2,28))]:
            stored=ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']))
            with factory() as conn:
                with conn.cursor() as q:
                    q.execute('UPDATE dataset_versions SET report_name=%s,position_date=%s,position_date_status=%s WHERE dataset_version_id=%s',(name,position,'confirmed',stored['dataset']))
                    q.execute('''INSERT INTO dataset_sources(dataset_version_id,source_file_id,source_role,sheet_name)
                        SELECT %s,source_file_id,'active_primary','SQLRESULT' FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s LIMIT 1''',(stored['dataset'],stored['dataset']))
                conn.commit()
            await nav('quality','Kualitas Portofolio');await nav('history_trends','Riwayat & Tren');r=await reconcile()
            cases.append(dict(reports=len(r['reports']),confirmed_positions=r['readiness']['distinct_confirmed_positions'],reason=r['readiness']['reason']))
        assert cases[0]['confirmed_positions']==cases[1]['confirmed_positions']==1
        assert cases[-1]['reason']=='scope_unverified'
        await full_photo('corrections-982-full',982,776,1.25);report['cases']=cases
        await expander('Detail metadata laporan',True);await wait("!!document.querySelector('.rt-detail')")
        assert await c.evaluate("document.querySelector('.rt-detail h3').textContent==='Laporan posisi Februari'")
        await expander('Detail metadata laporan',False)
        await click('.st-key-trend_empty [data-testid=stPageLink] a');await wait("document.querySelector('h1')?.textContent==='Kualitas Portofolio'");await idle()
        assert await c.evaluate("!!document.querySelector('[data-bmt-quality-donut]')");report['quality_link']=True
        await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
        await c.evaluate('window.__rtEvents=[]');await nav('history_trends','Riwayat & Tren')
        await expander('Detail metadata laporan',True);await wait("!!document.querySelector('.rt-detail')");await idle()
        assert not any(e['phase']=='start' for e in await c.evaluate('window.__rtEvents'));report['reduced_motion']=True
        await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='no-preference')])
        report['regression']={}
        for key,title,kind in [('home','Beranda','vertical'),('quality','Kualitas Portofolio','donut'),('simulation','Simulasi Jadwal',None)]:
            await c.evaluate('window.__rtEvents=[]');await nav(key,title)
            assert not await c.evaluate("!!document.querySelector('.st-key-history_redesign')")
            if kind:assert any(e['phase']=='start' and e['kind']==kind for e in await c.evaluate('window.__rtEvents'))
            report['regression'][key]=True
        await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
        assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-history_redesign')")
        await photo('login-isolation');await login(admin=True)
        assert not await c.evaluate("!!document.querySelector('.st-key-executive_history_trends_link')")
        await c.call('Page.navigate',url=url+'/riwayat-tren');await asyncio.sleep(.8);await idle()
        assert not await c.evaluate("!!document.querySelector('.rt-current,.rt-reports-frame')");report['admin_direct_denied']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2));print('History scenarios, lazy detail, three viewports, motion, navigation and role checks passed.')


if __name__=='__main__':driver.check=check;driver.main()
