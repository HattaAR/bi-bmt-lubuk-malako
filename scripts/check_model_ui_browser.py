"""Original app + ASGI middleware, synthetic credentials, real browser interactions."""
import asyncio,base64,json,sys,os
from pathlib import Path
from types import SimpleNamespace
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/model-ui'


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads((OUT/'fixture.json').read_text());private=json.loads((ROOT/'tests/.model-ui-secret.json').read_text())
    from tests.mysql_support import get_test_connection,test_database_name
    from src.database.active_review import financing_code
    from src.database.model_input import read_model_record
    from src.services.model_inference import LightGBMInference
    from src.ui.shared.formatters import number
    database=test_database_name(cfg['database']);factory=lambda:get_test_connection(database=database)
    engine=LightGBMInference.load_default()
    expected=engine.predict([read_model_record(detail_code=financing_code(cfg['dataset'],cfg['facts'][0]),
        expected_publication_id=cfg['publication'],connection_factory=factory)])[0]
    report=dict(views=[],checks={},synthetic_database=True,official_launcher=True)
    async with connect(ws_url,max_size=24000000) as ws:
        c=driver.CDP(ws)
        async def target():
            c.session=None  # browser-context commands must target the browser, not a page session
            context=await c.call('Target.createBrowserContext')
            t=await c.call('Target.createTarget',url='about:blank',browserContextId=context['browserContextId'])
            attached=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True)
            c.session=attached['sessionId'];await c.call('Page.enable');return c.session
        first=await target()
        async def wait(js):
            for _ in range(500):
                if await c.evaluate(js):return
                await asyncio.sleep(.03)
            await photo('failure')
            (OUT/'failure.json').write_text(json.dumps(dict(condition=js[:180],
                dom=await c.evaluate("({title:document.querySelector('h1')?.innerText,login:!!document.querySelector('input[type=password]'),sidebar:!!document.querySelector('[data-testid=stSidebar]'),model:document.querySelector('[data-model-status]')?.dataset.modelStatus,alerts:[...document.querySelectorAll('[data-testid=stAlert]')].map(e=>e.innerText)})")),indent=2))
            raise AssertionError('Browser condition failed: '+js[:140])
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def button(text):await c.evaluate('(()=>{let b=[...document.querySelectorAll("button")].find(e=>e.innerText.includes('+json.dumps(text)+'));if(!b)throw Error("Button missing");b.click()})()')
        async def text_input(selector,value,commit=True):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            await c.call('Input.dispatchKeyEvent',type='keyDown',key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            await c.call('Input.dispatchKeyEvent',type='keyUp',key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            await c.call('Input.dispatchKeyEvent',type='keyDown',key='Backspace',windowsVirtualKeyCode=8)
            await c.call('Input.dispatchKeyEvent',type='keyUp',key='Backspace',windowsVirtualKeyCode=8)
            if value:await c.call('Input.insertText',text=value)
            if commit:
                await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',windowsVirtualKeyCode=13)
                await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',windowsVirtualKeyCode=13)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (OUT/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
            progress='browser-extra-progress.json' if os.getenv('BI_BMT_MODEL_UI_EXTRA')=='1' else 'browser-progress.json'
            (OUT/progress).write_text(json.dumps(dict(last_capture=name,**report),indent=2))
        async def login(name='username',password='password'):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            await text_input('input[aria-label=Username]',private[name],commit=False)
            # Password has no Enter submit until its native form button is clicked.
            await c.evaluate("document.querySelector('input[type=password]').focus()")
            await c.call('Input.insertText',text=private[password])
            await click('[data-testid=stFormSubmitButton] button')
            await wait("!document.querySelector('input[type=password]') && !!document.querySelector('section[data-testid=stSidebar]')");await idle()
        async def navigate(key,title):
            await wait('!!document.querySelector('+json.dumps('.st-key-executive_'+key+'_link a')+')')
            await click('.st-key-executive_'+key+'_link a')
            await wait('document.querySelector("h1")?.innerText==='+json.dumps(title));await idle()
        async def find(index):
            code=financing_code(cfg['dataset'],cfg['facts'][index])
            await text_input('input[aria-label="Cari kode pembiayaan"]',code)
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length===1 && document.querySelector(".pm-table button[data-detail]").dataset.detail==='+json.dumps(code));await idle()
        async def open_detail(status):
            await click('.pm-table button[data-detail]')
            await wait('!!document.querySelector("[data-model-status='+status+']")')
            await wait("document.querySelector('.st-key-model_analysis')?.innerText.includes('Skor model belum dikalibrasi')")
            await c.evaluate("document.querySelector('.st-key-model_analysis').scrollIntoView({block:'center'})")
            await idle()
        async def close():
            await button('Kembali ke daftar');await wait("!document.querySelector('[role=dialog]')");await idle()
        async def logout():
            await button('Keluar')
            await wait("!!document.querySelector('input[type=password]')");await idle()
        async def view(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
        await view(1440,900);await c.call('Page.navigate',url=url);await login()
        await navigate('monitoring','Pemantauan & Prioritas')
        if os.getenv('BI_BMT_MODEL_UI_EXTRA')=='1':
            extra={}
            async def choose(label,index):
                selector='[role=combobox][aria-label='+json.dumps(label)+']'
                await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
                await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                await c.evaluate('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").click()')
                await wait('document.querySelectorAll("[role=option]").length>=3')
                await c.evaluate('document.querySelectorAll("[role=option]")['+str(index)+'].click()');await idle()
            await choose('Marketing',1);await choose('Sektor',2)
            from src.database.monitoring import get_monitoring
            expected_list=get_monitoring(marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][1],connection_factory=factory)
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length==='+str(len(expected_list['rows'])))
            actual=await c.evaluate('[...document.querySelectorAll(".pm-table button[data-detail]")].map(e=>e.dataset.detail)')
            assert actual==[r['financing_code'] for r in expected_list['rows']]
            extra['combined_dimension_filters_match_service']=True
            await button('Reset filter');await wait('document.querySelectorAll(".pm-table button[data-detail]").length===10');await idle();await find(0)
            (OUT/'fault-model').write_text('synthetic only')
            try:
                await open_detail('model_unavailable');await photo('model-unavailable-final')
                await button('Simulasikan Pokok');await wait('!!document.querySelector(".sm-contract")');await idle()
                assert financing_code(cfg['dataset'],cfg['facts'][0]) in await c.evaluate('document.querySelector(".sm-contract").innerText')
                await wait('!!document.querySelector(".st-key-sim_start")')
                await c.evaluate("document.querySelector('.st-key-sim_start').scrollIntoView({block:'center'})")
                await wait('!!document.querySelector(".st-key-sim_start [role=spinbutton]")')
                for part,value in (('day','31'),('month','01'),('year','2024')):
                    selector='.st-key-sim_start [role=spinbutton][data-type='+part+']'
                    await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                    for digit in value:
                        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),**({'text':digit} if kind=='keyDown' else {}))
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',windowsVirtualKeyCode=9)
                await c.evaluate("document.querySelector('.st-key-simulation_assumptions h2').scrollIntoView({block:'center'})")
                point=await c.evaluate("(()=>{let r=document.querySelector('.st-key-simulation_assumptions h2').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
                for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
                await wait("document.querySelector('.st-key-sim_start input[type=date]').value==='2024-01-31'");await idle()
                await asyncio.sleep(.2)  # native date blur/commit, same procedure as existing simulation browser check
                await button('Hitung Simulasi');await wait('!!document.querySelector(".sm-schedule tbody tr")')
                assert await c.evaluate('document.querySelectorAll(".sm-schedule tbody tr").length===12')
                extra['simulation_calculates_when_model_unavailable']=True
                await navigate('quality','Kualitas Portofolio');await wait('!!document.querySelector(".qp-root")');await idle()
                assert not await c.evaluate('!!document.querySelector("[data-testid=stException]")')
                extra['quality_bi_works_when_model_unavailable']=True
            finally:
                if (OUT/'fault-model').exists():(OUT/'fault-model').unlink()
            await navigate('monitoring','Pemantauan & Prioritas')
            # Returning from Simulation may restore the existing dialog, as designed.
            if await c.evaluate('!!document.querySelector("[role=dialog]")'):await close()
            for index,status,name in ((1,'invalid_input','invalid-final'),(2,'out_of_training_range','out-of-range-final')):
                await find(index);await open_detail(status)
                await wait("document.querySelector('.st-key-model_analysis [data-testid=stMetricValue]')?.innerText==='—'")
                await photo(name);await close()
            await navigate('methodology','Model & Metodologi')
            await c.evaluate("[...document.querySelectorAll('[role=tab]')].find(e=>e.textContent.includes('Evaluasi Model')).click()")
            await wait("document.querySelector('.mm-evaluation-table')?.innerText.includes('0.6213')")
            await c.evaluate("document.querySelector('.mm-verified-evaluation').scrollIntoView({block:'center'})")
            await photo('evaluation-confusion-matrix')
            extra['evaluation_and_confusion_matrix_visible']=True
            await logout();extra['logout_completed']=True
            (OUT/'browser-extra.json').write_text(json.dumps(extra,indent=2))
            print('Additional filter, unavailable-model BI/Simulation and visual checks completed.');return
        count_file=OUT/'inference-counts.jsonl'
        async def initial_checks():
            initial_calls=len(count_file.read_text().splitlines()) if count_file.exists() else 0
            report['checks']['list_does_not_score']=True  # checked again before any detail below
            for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
                await view(w,h,dpr);await find(0);await photo(f'list-{w}')
                if not report['views']:
                    assert (len(count_file.read_text().splitlines()) if count_file.exists() else 0)==initial_calls
                await open_detail('scored')
                await c.evaluate("document.querySelector('.st-key-model_analysis').scrollIntoView({block:'center'})")
                await wait("document.querySelector('.st-key-model_analysis [data-testid=stMetricValue]')?.innerText.length>0")
                text=await c.evaluate("document.querySelector('.st-key-model_analysis').innerText")
                if not (number(expected.class_1_score,6) in text and 'belum dikalibrasi' in text and '%' not in text):
                    await photo('failure-score')
                    dom=await c.evaluate("(()=>{let p=document.querySelector('.st-key-model_analysis');return {html:p.innerHTML,metrics:[...document.querySelectorAll('[data-testid*=Metric]')].map(e=>({id:e.dataset.testid,tag:e.tagName,shadow:!!e.shadowRoot,text:e.textContent,display:getComputedStyle(e).display}))}})()")
                    (OUT/'score-diagnostic.json').write_text(json.dumps(dict(expected=number(expected.class_1_score,6),model_panel=text,dom=dom),indent=2))
                    raise AssertionError('Model panel final score/text differs from service')
                await c.evaluate("document.querySelector('.st-key-model_analysis').scrollIntoView({block:'center'})")
                await photo(f'detail-valid-{w}')
                geometry=await c.evaluate("(()=>{let d=document.querySelector('[role=dialog]'),r=d.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,dialog:{x:r.x,right:r.right,width:r.width},sidebarVisible:[...document.querySelectorAll('[data-testid=stSidebar] a')].some(e=>{let r=e.getBoundingClientRect();return r.x>=0&&r.right<=innerWidth&&r.width>0})}})()")
                assert not geometry['overflow'] and geometry['dialog']['x']>=0 and geometry['dialog']['right']<=w+1
                report['views'].append(geometry);await close()
            await find(1);await open_detail('invalid_input');await photo('detail-invalid');await close()
            await find(2);await open_detail('out_of_training_range');await photo('detail-out-of-range');await close()
            (OUT/'fault-model').write_text('synthetic fault only')
            await find(0);await open_detail('model_unavailable');await photo('detail-model-unavailable');await close();(OUT/'fault-model').unlink()
            await open_detail('scored');await close()
            report['checks']['valid_invalid_range_failure_recovery']=True
            await text_input('input[aria-label="Cari kode pembiayaan"]','')
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length===10');await idle()
            await button('Berikutnya');await idle()
            await wait('!document.querySelector(".pm-table").innerText.includes('+json.dumps(financing_code(cfg['dataset'],cfg['facts'][0]))+')')
            code_before=await c.evaluate("document.querySelector('.pm-table button[data-detail]').dataset.detail")
            await open_detail('scored');await close()
            assert await c.evaluate('document.querySelector(".pm-table button[data-detail]").dataset.detail==='+json.dumps(code_before))
            report['checks']['pagination_preserved_after_detail']=True
            await button('Reset filter');await idle();await find(0);await open_detail('scored')
            # Pointer switch in dedicated DB only; old dialog must discard its model result.
            from tests.test_active_kpis import ActiveKPIMySQLTests
            newer=ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),[('L','12000000','5000000','10000',0,0)])
            await c.evaluate("[...document.querySelectorAll('[role=dialog] summary')].find(e=>e.textContent.includes('Cakupan analisis model')).click()")
            await wait("document.querySelector('.st-key-model_analysis')?.innerText.includes('Publikasi atau record berubah')")
            assert not await c.evaluate('!!document.querySelector("[data-model-status=scored]")')
            report['checks']['old_publication_score_discarded']=True
            # Restore the synthetic pointer, not production, so remaining checks use same fixture.
            with factory() as db:
                with db.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(cfg['publication'],))
                db.commit()
            await close();await navigate('methodology','Model & Metodologi')
            await c.evaluate("[...document.querySelectorAll('[role=tab]')].find(e=>e.textContent.includes('Evaluasi Model')).click()")
            await wait("document.querySelector('.mm-evaluation-table')?.innerText.includes('0.6213')");await idle()
            assert await c.evaluate("document.querySelector('.mm-verified-evaluation').innerText.includes('227')")
            for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
                await view(w,h,dpr);await asyncio.sleep(.15);await photo(f'evaluation-{w}')
            report['checks']['evaluation_verified_only_lightgbm']=True
        if os.getenv('BI_BMT_MODEL_UI_RESUME')=='1':
            prior=json.loads((OUT/'browser-progress.json').read_text())
            report.update(views=prior['views'],checks=prior['checks'])
        else:
            await initial_checks()
        # Second isolated browser context: real login, then its own selected record.
        second=await target();await view(982,776,1.25);await c.call('Page.navigate',url=url)
        await login('second_username','second_password');await navigate('monitoring','Pemantauan & Prioritas')
        assert not await c.evaluate('!!document.querySelector("[data-model-status]")')
        await find(1);await open_detail('invalid_input');await close()
        c.session=first;await navigate('monitoring','Pemantauan & Prioritas');await find(0);await open_detail('scored');await close()
        report['checks']['separate_sessions_do_not_share_detail_results']=True
        # Remove executive role while logged in, trigger a genuine protected rerun.
        with factory() as db:
            with db.cursor() as q:q.execute("DELETE FROM app_user_roles WHERE user_id=%s AND role_code='executive'",(cfg['executive_id'],))
            db.commit()
        await click('.st-key-executive_quality_link a')
        await wait("!document.querySelector('[data-model-status]') && (document.querySelector('input[type=password]') || !document.querySelector('.pm-table'))")
        report['checks']['role_revocation_denies_protected_content']=True
        with factory() as db:
            with db.cursor() as q:q.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,'executive')",(cfg['executive_id'],))
            db.commit()
        # Fresh navigation to login, then actual cross-role logout/login cycles.
        await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')")
        await login('admin_username','admin_password');assert not await c.evaluate('!!document.querySelector("[data-model-status]")')
        await c.call('Page.navigate',url=url+'/pemantauan');await wait("document.body.innerText.includes('Anda tidak memiliki akses')");await idle()
        assert not await c.evaluate('!!document.querySelector("[data-model-status]")')
        # Admin sidebar is retained even on a disallowed deep link.
        if await c.evaluate('!!document.querySelector(".st-key-admin_logout button")'):await logout()
        else:
            await c.call('Page.navigate',url=url);await idle();await logout()
        await login();await navigate('monitoring','Pemantauan & Prioritas');await find(0);await open_detail('scored');await close();await logout()
        report['checks']['cross_role_login_logout_and_admin_denial']=True
        await photo('logout-login')
        if count_file.exists():
            calls=[json.loads(line) for line in count_file.read_text().splitlines()]
            assert all(r['records']==1 for r in calls)
            report['checks']['only_one_record_scored_per_detail']=True
        (OUT/'browser.json').write_text(json.dumps(report,indent=2))
        print('Actual-launcher synthetic browser checks completed; no credentials printed.')


if __name__=='__main__':
    driver.check=check
    sys.argv=[sys.argv[0],'--url','http://127.0.0.1:8563','--output',str(OUT)]
    driver.main()
