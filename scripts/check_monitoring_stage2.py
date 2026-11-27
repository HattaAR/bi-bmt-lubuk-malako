"""Actual browser + official launcher. Synthetic data only; no authentication bypass."""
import asyncio,base64,json,sys,os
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import monitoring_stage2_fixture as fixture
OUT=fixture.OUT


async def check(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    cfg=json.loads((OUT/'fixture.json').read_text());private=json.loads(fixture.SECRET.read_text())
    report={'views':[],'checks':{},'official_launcher':True}
    if os.getenv('BMT_RESUME_NAVIGATION') and (output/'progress.json').exists():
        report=json.loads((output/'progress.json').read_text())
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
            await photo('failure');raise AssertionError('Condition not met: '+js[:160])
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def click(selector):await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def fill(selector,text,commit=False):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='Backspace',windowsVirtualKeyCode=8)
            if text:await c.call('Input.insertText',text=text)
            if commit:
                for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='Enter',windowsVirtualKeyCode=13)
        async def login(admin=False):
            await wait('!!document.querySelector("input[type=password]")');await idle()
            await fill('input[aria-label=Username]',private['admin_username' if admin else 'username'])
            await fill('input[type=password]',private['admin_password' if admin else 'password'])
            await click('[data-testid=stFormSubmitButton] button')
            await wait('!document.querySelector("input[type=password]")')
            await wait('!!document.querySelector('+json.dumps('.st-key-admin_account' if admin else '.st-key-executive_monitoring_link a')+')');await idle()
        async def monitoring():
            await wait('document.querySelector("h1")?.innerText==="Pemantauan Pembiayaan"');await idle()
            await wait('!!document.querySelector(".pm-table")')
        async def choose(label,value):
            selector='input[role=combobox][aria-label='+json.dumps(label)+']'
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            await c.call('Input.dispatchMouseEvent',type='mousePressed',button='left',clickCount=1,**point)
            await c.call('Input.dispatchMouseEvent',type='mouseReleased',button='left',clickCount=1,**point)
            await photo('period-popup')
            await wait('document.querySelectorAll("[role=option]").length>0')
            await wait('(()=>{let e=[...document.querySelectorAll("[role=option]")].find(e=>e.innerText.trim()==='+json.dumps(value)+');if(!e)return false;e.click();return true})()')
            await wait('document.querySelector('+json.dumps(selector)+').value==='+json.dumps(value));await idle()
        async def open_detail(index):
            code=f'PB-{cfg["dataset"]:06d}-{cfg["facts"][index]:06d}'
            await fill('input[aria-label="Cari kode pembiayaan"]',code,True)
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length===1 && document.querySelector(".pm-table button[data-detail]").dataset.detail==='+json.dumps(code));await idle()
            await click('.pm-table button[data-detail]')
            await wait('document.querySelector(".pm-detail-heading code")?.innerText==='+json.dumps(code));await idle()
            assert await c.evaluate('!document.querySelector(".st-key-model_analysis")')
        async def close():
            await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText.includes('Kembali ke daftar')).click()")
            await wait('!document.querySelector("[role=dialog]")');await idle()
        async def input_date():
            for part,value in (('day','31'),('month','01'),('year','2024')):
                selector='.st-key-monitor_sim_start [role=spinbutton][data-type='+part+']'
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                for digit in value:
                    for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),**({'text':digit} if event=='keyDown' else {}))
            for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='Tab',windowsVirtualKeyCode=9)
            # Leave the entire segmented date control to commit its value.
            # Tab alone focuses the calendar button and does not commit it.
            await c.evaluate('document.querySelector(".st-key-monitor_sim_expander [data-testid=stCaptionContainer]").scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=document.querySelector(".st-key-monitor_sim_expander [data-testid=stCaptionContainer]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for event in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=event,button='left',clickCount=1,**point)
            await wait('document.querySelector(".st-key-monitor_sim_start input[type=date]")?.value==="2024-01-31"')
            await idle()
        await c.call('Emulation.setDeviceMetricsOverride',width=1366,height=768,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url+'/simulasi-jadwal');await login();await monitoring()
        await wait('!!window.BMTMotion')
        await c.evaluate('window.__stage2Motion=[];window.__stage2MotionListener=e=>window.__stage2Motion.push(e.detail);window.addEventListener("bmt:motion",window.__stage2MotionListener)')
        assert await c.evaluate("!location.pathname.includes('simulasi-jadwal')")
        for w,h,dpr in (() if os.getenv('BMT_RESUME_INTERACTIONS') else ((1366,768,1),(1440,900,1),(982,776,1.25))):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0)');await idle()
            await photo('list-'+str(w))
            await open_detail(0)
            view=await c.evaluate("""(()=>{let d=document.querySelector('[role=dialog]'),r=d.getBoundingClientRect(),logo=document.querySelector('.bmt-brand img'),b=logo.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.querySelector('[data-testid=stMain]').scrollWidth>document.querySelector('[data-testid=stMain]').clientWidth+1,dialogInside:r.x>=0&&r.right<=innerWidth+1,logoVisible:document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===logo,menus:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length,installment:[...d.querySelectorAll('dt')].find(e=>e.innerText==='Angsuran pokok per periode')?.nextElementSibling.innerText}})()""")
            # A native modal dims the sidebar, so visibility is checked below after close.
            assert not view['overflow'] and view['dialogInside'] and view['menus']==7
            assert view['installment']=='Rp1.500,25',view
            await photo('detail-'+str(w));report['views'].append(view)
            await close()
            if w==982:
                # The narrow native sidebar is collapsible; explicitly open it.
                await c.evaluate('(()=>{let s=document.querySelector("[data-testid=stSidebar]");if(s.getBoundingClientRect().x<0)document.querySelector("[data-testid=stExpandSidebarButton] button,[data-testid=stExpandSidebarButton]")?.click()})()')
            await wait('(()=>{let e=document.querySelector(".bmt-brand img"),r=e.getBoundingClientRect();return r.x>=0&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e})()')
            view['sidebarVisibleAfterClose']=True
            await c.evaluate('document.querySelector(".st-key-executive_monitoring_link a").focus()')
            for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='Tab',code='Tab',windowsVirtualKeyCode=9)
            view['keyboardFocus']=await c.evaluate('(()=>{let s=getComputedStyle(document.activeElement);return {tag:document.activeElement.tagName,width:s.outlineWidth,color:s.outlineColor}})()')
            assert view['keyboardFocus']['width']!='0px',view
        if report['views']:report['checks']['old_url_and_positive_installment_three_viewports']=True
        if report['views'] and not os.getenv('BMT_RESUME_INTERACTIONS'):
            report['detail_motion_started']=await c.evaluate('window.__stage2Motion.some(e=>e.kind==="detail"&&e.phase==="start")')
            assert report['detail_motion_started']
        for i,expected in (() if os.getenv('BMT_RESUME_INTERACTIONS') else ((1,'Rp0,00'),(2,'—'))):
            await open_detail(i)
            actual=await c.evaluate("[...document.querySelectorAll('[role=dialog] dt')].find(e=>e.innerText==='Angsuran pokok per periode').nextElementSibling.innerText")
            assert actual==expected
            await photo('installment-'+str(i));await close()
        if not os.getenv('BMT_RESUME_NAVIGATION'):
            await open_detail(0);await click('.st-key-monitor_sim_expander summary')
            await wait('!!document.querySelector(".st-key-monitor_sim_calculate button")')
            assert await c.evaluate('!document.querySelector(".pm-simulation-result")')
            await click('.st-key-monitor_sim_calculate button');await idle()
            await wait('document.body.innerText.includes("Pilih periode skenario dan isi tanggal pembayaran pertama.")')
            await idle()
            assert await c.evaluate('!document.querySelector(".pm-simulation-result")')
            await choose('Periode skenario','Bulanan — asumsi skenario')
            await fill('.st-key-monitor_sim_months input','7',True)
            await input_date();await click('.st-key-monitor_sim_calculate button')
            await wait('document.querySelectorAll(".sm-schedule tbody tr").length===7');await idle()
            schedule=await c.evaluate("[...document.querySelectorAll('.sm-schedule tbody tr')].map(e=>[...e.cells].map(c=>c.innerText))")
            parse=lambda text:Decimal(text.replace('Rp','').replace('.','').replace(',','.'))
            assert sum(parse(row[2]) for row in schedule)==Decimal('9000000')
            assert parse(schedule[-1][3])==0 and schedule[1][1]=='29-02-2024'
            await c.evaluate('document.querySelector(".pm-simulation-result").scrollIntoView({block:"center"})');await photo('simulation-result')
            await fill('.st-key-monitor_sim_months input','4',True)
            await wait('!document.querySelector(".pm-simulation-result")')
            await click('.st-key-monitor_sim_calculate button');await wait('document.querySelectorAll(".sm-schedule tbody tr").length===4')
            await click('.st-key-monitor_sim_reset button');await wait('!document.querySelector(".pm-simulation-result")')
            await close()
            assert await c.evaluate("document.querySelector('input[aria-label=\"Cari kode pembiayaan\"]').value.startsWith('PB-')")
            report['checks']['explicit_scenario_rounding_leap_date_invalidation_reset']=True
            await c.evaluate("[...document.querySelectorAll('.st-key-monitor_filters button')].find(e=>e.innerText.includes('Reset filter')).click()")
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length===10');await idle()
            await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText==='Berikutnya').click()")
            await wait('document.querySelector(".st-key-monitor_pagination").innerText.includes("Halaman 2")');await idle()
            await click('.pm-table button[data-detail]');await wait('!!document.querySelector(".pm-detail-heading")');await close()
            assert await c.evaluate('document.querySelector(".st-key-monitor_pagination").innerText.includes("Halaman 2")')
            report['checks']['pagination_survives_detail']=True
        await click('.st-key-executive_home_link a');await wait('!!document.querySelector(".ps-kpis")');await idle()
        from src.database.active_kpis import get_active_kpis
        current=get_active_kpis(include_context=True,connection_factory=fixture.factory())
        before=await c.evaluate('document.querySelector(".ps-kpis").dataset.bmtSnapshot')
        await choose('Marketing',current['context']['marketing'][0]['label']+' · #'+str(current['context']['marketing'][0]['id']))
        await wait('document.querySelector(".ps-kpis").dataset.bmtSnapshot!=='+json.dumps(before));await idle()
        before=await c.evaluate('document.querySelector(".ps-kpis").dataset.bmtSnapshot')
        await choose('Sektor',current['context']['sectors'][0]['label']+' · #'+str(current['context']['sectors'][0]['id']))
        await wait('document.querySelector(".ps-kpis").dataset.bmtSnapshot!=='+json.dumps(before));await idle()
        await click('.st-key-summary_monitor_review button');await monitoring()
        from src.database.monitoring import get_monitoring
        expected=get_monitoring(marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][0],connection_factory=fixture.factory())
        codes=await c.evaluate("[...document.querySelectorAll('.pm-table button[data-detail]')].map(e=>e.dataset.detail)")
        assert codes==[r['financing_code'] for r in expected['rows']]
        report['checks']['summary_drilldown_preserves_scope']=True
        await click('.st-key-executive_account button');await wait('!!document.querySelector("input[type=password]")');await idle()
        await login(admin=True);await c.call('Page.navigate',url=url+'/simulasi-jadwal')
        await wait('document.body.innerText.includes("Anda tidak memiliki akses")');await idle()
        assert await c.evaluate('!document.querySelector(".pm-table")')
        await click('.st-key-admin_account button');await wait('!!document.querySelector("input[type=password]")');await idle()
        await login();await click('.st-key-executive_monitoring_link a');await monitoring()
        assert await c.evaluate('!document.querySelector("[role=dialog]") && !document.querySelector(".pm-simulation-result")')
        assert not (OUT/'unexpected-model-call').exists()
        report['checks']['cross_role_logout_guard_and_no_inference']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Monitoring stage-two browser checks passed; synthetic data only.')


if __name__=='__main__':
    from scripts import check_login_visual as driver
    cfg=json.loads((OUT/'fixture.json').read_text());driver.check=check
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(OUT/'final')]
    driver.main()
