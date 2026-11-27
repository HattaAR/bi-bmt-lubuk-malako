"""Original launcher + synthetic cookie login, no application auth bypass."""
import asyncio,base64,json,sys,os
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import maturity_fixture as f


async def check(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    cfg=json.loads((f.OUT/'fixture.json').read_text());private=json.loads(f.SECRET.read_text())
    report=dict(views=[],checks={},official_launcher=True)
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
            (output/'progress.json').write_text(json.dumps(report,indent=2))
        async def wait(js):
            for _ in range(700):
                if await c.evaluate(js):return
                await asyncio.sleep(.035)
            await photo('failure');raise AssertionError('Browser condition: '+js[:160])
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def fill(sel,text):
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Backspace',windowsVirtualKeyCode=8)
            if text:await c.call('Input.insertText',text=text)
        async def login(admin=False):
            await wait('!!document.querySelector("input[type=password]")');await idle()
            await fill('input[aria-label=Username]',private['admin_username' if admin else 'username'])
            await fill('input[type=password]',private['admin_password' if admin else 'password'])
            await click('[data-testid=stFormSubmitButton] button')
            await wait('!document.querySelector("input[type=password]")')
            await wait('!!document.querySelector('+json.dumps('.st-key-admin_account' if admin else '.st-key-executive_maturity_link a')+')');await idle()
        async def page():await wait('document.querySelector("h1")?.innerText==="Jatuh Tempo Pembiayaan"');await idle()
        async def choose(label,value):
            sel='input[role=combobox][aria-label='+json.dumps(label)+']'
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
            await wait('(()=>{let e=[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+');if(!e)return false;e.click();return true})()')
            await wait('document.querySelector('+json.dumps(sel)+').value==='+json.dumps(value));await idle()
        async def filter_choice(label,identifier):
            before=await c.evaluate('document.querySelector(".mt-panel").dataset.bmtSnapshot')
            await choose(label,('Synthetic marketing' if label=='Marketing' else 'Synthetic sector')+' · #'+str(identifier))
            await wait('document.querySelector(".mt-panel").dataset.bmtSnapshot!=='+json.dumps(before));await idle()
        async def reset():
            await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.innerText.includes('Reset filter')).click()")
            await wait('document.querySelector(".mt-row[data-group=overdue]")?.dataset.count==="11"');await idle()
        await c.call('Emulation.setDeviceMetricsOverride',width=1366,height=768,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url+'/jatuh-tempo');await login();await page()
        for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0)');await idle()
            await wait('document.querySelectorAll(".mt-row[data-group]").length===6')
            view=await c.evaluate('''(()=>{let main=document.querySelector('[data-testid=stMain]'),panels=[...document.querySelectorAll('.mt-panel')].map(e=>e.getBoundingClientRect()),logo=document.querySelector('.bmt-brand img'),r=logo.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:main.scrollWidth>main.clientWidth+1,panelsSideBySide:Math.abs(panels[0].y-panels[1].y)<1,font:getComputedStyle(document.querySelector('h1')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter'),logoInViewport:r.x>=0,counts:[...document.querySelectorAll('[data-group]')].map(e=>Number(e.dataset.count)),amounts:[...document.querySelectorAll('[data-group]')].map(e=>e.dataset.amount),tooltip:document.querySelector('[data-category]')?.getAttribute('title')}})()''')
            assert not view['overflow'] and view['fontLoaded'],view
            assert view['counts']==[11,1,2,2,2,1] and sum(map(Decimal,view['amounts']))==Decimal('1900.00')
            assert bool(view['tooltip']) and 'kontrak' in view['tooltip'] and 'Rp' in view['tooltip']
            assert view['panelsSideBySide']==(w>=1366)
            await photo('maturity-'+str(w));report['views'].append(view)
            await c.evaluate('document.querySelector(".st-key-maturity_drilldown").scrollIntoView({block:"end"})');await photo('maturity-bottom-'+str(w))
        report['checks']['three_viewports_totals_tooltips_and_no_overflow']=True
        # Narrow sidebar may be collapsed by the native control; opening reveals logo/menu.
        if not await c.evaluate('document.querySelector("[data-testid=stSidebar]").getBoundingClientRect().x>=0'):
            await click('[data-testid=stExpandSidebarButton] button')
        await wait('document.querySelector("[data-testid=stSidebar]").getBoundingClientRect().x>=0')
        await c.evaluate('document.querySelector(".st-key-executive_maturity_link a").focus()')
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        report['focus']=await c.evaluate('(()=>{let s=getComputedStyle(document.activeElement);return {width:s.outlineWidth,color:s.outlineColor}})()')
        assert report['focus']['width']!='0px'
        if os.getenv('BMT_MATURITY_VISUAL_FINAL'):
            await choose('Kelompok jatuh tempo','Lewat 91–180 hari · 2 kontrak')
            await click('.st-key-maturity_open_monitoring button')
            await wait('document.querySelector("h1")?.innerText==="Pemantauan Pembiayaan"');await idle()
            await wait('document.querySelectorAll(".pm-table [data-detail]").length===2')
            assert await c.evaluate('document.body.innerText.includes("Filter jatuh tempo aktif: Lewat 91–180 hari")')
            await photo('aging-drilldown')
            f.pointer(False)
            try:
                await c.call('Page.navigate',url=url+'/jatuh-tempo');await page()
                await wait('document.body.innerText.includes("Analisis jatuh tempo belum dapat dihitung")')
                assert await c.evaluate('!document.querySelector(".mt-chart-grid")')
                await photo('position-unknown')
            finally:f.pointer(True)
            report['checks']['final_caption_and_aging_group_selection']=True
            (output/'visual-final.json').write_text(json.dumps(report,indent=2))
            print('Final maturity visuals and aging-group drilldown passed.')
            return
        await filter_choice('Marketing',cfg['marketing'][0])
        await wait('document.querySelector("[data-group=overdue]").dataset.count==="6"')
        await filter_choice('Sektor',cfg['sectors'][1])
        await wait('document.body.innerText.includes("Tidak ada record pada kombinasi filter")');await photo('empty')
        await reset();await filter_choice('Marketing',cfg['marketing'][0]);await filter_choice('Sektor',cfg['sectors'][0])
        await click('.st-key-maturity_open_monitoring button')
        await wait('document.querySelector("h1")?.innerText==="Pemantauan Pembiayaan"');await idle()
        await wait('!!document.querySelector(".pm-table")')
        assert await c.evaluate('document.body.innerText.includes("Filter jatuh tempo aktif: Sudah lewat jatuh tempo")')
        from src.database.monitoring import get_monitoring
        expected=get_monitoring(scope='all',marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][0],maturity_group='overdue',expected_publication_id=cfg['publication'],connection_factory=f.factory())
        codes=await c.evaluate('[...document.querySelectorAll(".pm-table [data-detail]")].map(e=>e.dataset.detail)')
        assert codes==[r['financing_code'] for r in expected['rows']]
        report['checks']['combined_filters_empty_reset_and_bound_drilldown']=True
        await c.evaluate("[...document.querySelectorAll('.st-key-monitor_filters button')].find(e=>e.innerText.includes('Reset filter')).click()")
        await wait('!document.body.innerText.includes("Filter jatuh tempo aktif:")');await idle()
        await click('.st-key-executive_maturity_link a');await page();await reset()
        await click('.st-key-maturity_open_monitoring button');await wait('!!document.querySelector(".pm-table")');await idle()
        # All overdue includes 11 contracts, so pagination must apply after the predicate.
        await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText==='Berikutnya').click()")
        await wait('document.querySelector(".st-key-monitor_pagination")?.innerText.includes("Halaman 2")');await idle()
        assert await c.evaluate('document.querySelectorAll(".pm-table [data-detail]").length===1')
        f.pointer(False)
        try:
            # A hard refresh creates a new Streamlit session and legitimately
            # cancels the old filter. First test a rerun in the existing session.
            await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText==='Sebelumnya').click()")
            await wait('document.body.innerText.includes("Publikasi telah berubah")');await idle()
            assert await c.evaluate('!document.querySelector(".pm-table")')
            await c.call('Page.reload',ignoreCache=True)
            await wait('!!document.querySelector(".st-key-executive_maturity_link a")');await idle()
            await click('.st-key-executive_maturity_link a');await page()
            await wait('document.body.innerText.includes("Analisis jatuh tempo belum dapat dihitung")')
            assert await c.evaluate('!document.querySelector(".mt-chart-grid") && document.querySelector(".mt-kpis").innerText.includes("—")')
            await photo('position-unknown')
        finally:f.pointer(True)
        report['checks']['pagination_publication_change_refresh_and_position_unknown']=True
        await click('.st-key-executive_home_link a');await wait('!!document.querySelector(".ps-kpis")');await idle()
        assert await c.evaluate('!document.querySelector(".mt-chart-grid")')
        await click('.st-key-summary_monitor_review button');await wait('!!document.querySelector(".pm-table")');await idle()
        assert await c.evaluate('!document.body.innerText.includes("Filter jatuh tempo aktif:")')
        await click('.st-key-executive_account button');await wait('!!document.querySelector("input[type=password]")');await idle()
        assert await c.evaluate('!document.querySelector(".mt-kpis,.pm-table")')
        await login(admin=True);await c.call('Page.navigate',url=url+'/jatuh-tempo')
        await wait('document.body.innerText.includes("Anda tidak memiliki akses")');await idle()
        assert await c.evaluate('!document.querySelector(".mt-kpis")')
        await click('.st-key-admin_account button');await wait('!!document.querySelector("input[type=password]")');await login()
        await click('.st-key-executive_maturity_link a');await page()
        report['checks']['summary_regression_cross_role_logout_guard_and_login']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2));print('Maturity browser checks passed; synthetic data only.')


if __name__=='__main__':
    from scripts import check_login_visual as driver
    cfg=json.loads((f.OUT/'fixture.json').read_text());driver.check=check
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(f.OUT/'final')]
    driver.main()
