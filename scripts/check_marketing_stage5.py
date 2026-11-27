"""Official-browser stage-five verification; private synthetic credentials only."""
import sys,json,asyncio,base64,hashlib,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import marketing_stage5_fixture as f

async def check(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    cfg=json.loads((f.OUT/'browser/fixture.json').read_text());secret=json.loads(f.SECRET.read_text())
    digest=hashlib.sha256(b''.join((ROOT/p).read_bytes() for p in ('pages/executive/marketing.py','src/ui/executive/marketing.py','assets/css/marketing.css','src/database/marketing_analysis.py','src/services/marketing_groups.py'))).hexdigest()
    report=dict(code_sha=digest,official_launcher=True,checks={},viewports=[])
    old=output/'progress.json'
    if old.exists():
        previous=json.loads(old.read_text())
        if previous.get('code_sha')==digest:report=previous
    output.mkdir(parents=True,exist_ok=True)
    def save():old.write_text(json.dumps(report,indent=2))
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        await c.call('Page.addScriptToEvaluateOnNewDocument',source='window.__events=[];addEventListener("bmt:motion",e=>window.__events.push(e.detail));')
        async def photo(name):
            result=await c.call('Page.captureScreenshot',format='png');(output/(name+'.png')).write_bytes(base64.b64decode(result['data']));save()
        async def wait(js):
            for _ in range(400):
                if await c.evaluate(js):return
                await asyncio.sleep(.04)
            report['last_failure']=dict(condition=js[:180],state=await c.evaluate('({title:document.querySelector("h1")?.textContent,state:document.querySelector("[data-testid=stApp]")?.dataset.testScriptState,selects:[...document.querySelectorAll("input[role=combobox]")].map(e=>({label:e.getAttribute("aria-label"),value:e.value,expanded:e.getAttribute("aria-expanded")})),options:[...document.querySelectorAll("[role=option]")].map(e=>e.textContent)})'))
            await photo('failure');raise AssertionError(js)
        async def idle():
            await wait('document.querySelector("[data-testid=stApp]")?.dataset.testScriptState==="notRunning"');await wait('!document.querySelector("[data-stale=\\"true\\"]")')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def settled():await idle();await wait('window.BMTMotion && window.BMTMotion.inspect().active===0')
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def run_action(action):
            result=await c.evaluate('''(()=>new Promise(resolve=>{let app=document.querySelector('[data-testid=stApp]'),ran=false,done=false;const observer=new MutationObserver(()=>{if(app.dataset.testScriptState==='running')ran=true;else if(ran)requestAnimationFrame(()=>requestAnimationFrame(()=>finish(true)))});function finish(ok){if(done)return;done=true;observer.disconnect();clearTimeout(timer);resolve({ok,ran})}observer.observe(app,{attributes:true,attributeFilter:['data-test-script-state']});const timer=setTimeout(()=>finish(false),12000);ACTION;}))()'''.replace('ACTION',action))
            assert result['ok'] and result['ran'],result
        async def fill(sel,value):
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus({preventScroll:true})')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='a',modifiers=2,windowsVirtualKeyCode=65)
            await c.call('Input.insertText',text=value)
        async def choose(label,value):
            sel='input[role=combobox][aria-label='+json.dumps(label)+']'
            if await c.evaluate('document.querySelector('+json.dumps(sel)+').value==='+json.dumps(value)):return
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center",behavior:"instant"})');await idle()
            point=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]"),r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
            await wait('[...document.querySelectorAll("[role=option]")].some(e=>e.textContent.trim()==='+json.dumps(value)+')')
            await run_action('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+').click()')
            await wait('document.querySelector('+json.dumps(sel)+')?.value==='+json.dumps(value));await idle()
        async def login(role='executive'):
            await wait('!!document.querySelector("input[type=password]")');await idle()
            prefix='' if role=='executive' else 'admin_' if role=='admin' else 'second_'
            await fill('input[aria-label=Username]',secret[prefix+'username']);await fill('input[type=password]',secret[prefix+'password'])
            await click('[data-testid=stFormSubmitButton] button')
            await wait('!document.querySelector("input[type=password]")');await idle()
            await wait('!!document.querySelector('+json.dumps('.st-key-admin_shell' if role=='admin' else '.st-key-executive_sidebar')+')');await idle()
        async def marketing():
            await wait('!!document.querySelector(".st-key-executive_marketing_link a")')
            await click('.st-key-executive_marketing_link a');await wait('!!document.querySelector(".mk5-charts")');await settled()
        async def reset():
            await run_action('[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset")).click()')
            await wait('document.querySelector(".mk5-summary")?.textContent.includes("20 kontrak")');await settled()
        async def sample(name,action,ms=1100):
            data=await c.evaluate('''(()=>new Promise(resolve=>{let start=performance.now(),frames=[];window.__events=[];ACTION;function tick(now){frames.push({ms:now-start,motion:window.BMTMotion?.inspect(),animations:document.getAnimations().filter(a=>a.effect?.target?.closest('.mk5-charts')).map(a=>({transform:getComputedStyle(a.effect.target).transform,opacity:getComputedStyle(a.effect.target).opacity}))});if(now-start<DURATION)requestAnimationFrame(tick);else resolve({frames,events:window.__events})}requestAnimationFrame(tick)}))()'''.replace('ACTION',action).replace('DURATION',str(ms)))
            (output/(name+'.json')).write_text(json.dumps(data,indent=2));return data
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url+'/portofolio-marketing');await login()
        await wait('!!document.querySelector(".st-key-executive_marketing_link a")');await marketing()
        if os.getenv('BMT_MARKETING_ZERO_ONLY'):
            await choose('Marketing','Kode belum dipetakan')
            await wait('document.querySelector(".mk5-summary").textContent.includes("1 kontrak")');await settled()
            assert await c.evaluate('document.querySelector("[data-chart=arrears_ratio_percent] .mk5-axis span:last-child").textContent==="—" && !document.querySelector("[data-chart=arrears_ratio_percent] [data-bmt-stage-bar]")')
            for w,h,dpr in ((1440,900,1),(982,776,1.25)):
                await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
                await c.evaluate('document.querySelector("[data-chart=arrears_ratio_percent]").scrollIntoView({block:"center",behavior:"instant"})');await settled();await photo('zero-scope-'+str(w))
            (output/'zero-only.json').write_text(json.dumps(dict(code_sha=digest,all_zero_outstanding_ratio_unavailable=True,previous_complete_browser='browser.json',note='Only unavailable-scale presentation changed since preceding complete browser checks.'),indent=2))
            print('Targeted all-zero portfolio ratio/scale remains unavailable, not fabricated zero.');return
        if not report['checks'].get('viewports'):
            for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
                await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
                await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo({top:0,behavior:"instant"})');await settled();await photo('marketing-'+str(w))
                geometry=await c.evaluate('(()=>{let m=document.querySelector("[data-testid=stMain]"),p=[...document.querySelectorAll(".mk5-panel")].map(e=>e.getBoundingClientRect());return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth>m.clientWidth+1,columns:p[0].x!==p[1].x?2:1,font:getComputedStyle(document.querySelector("h1")).fontFamily,rows:document.querySelectorAll(".mk5-row").length,tables:document.querySelectorAll(".st-key-marketing_stage5 table").length}})()')
                assert not geometry['overflow'] and geometry['tables']==0 and geometry['rows']==8,geometry
                assert geometry['columns']==(1 if w==982 else 2)
                await c.evaluate('document.querySelector(".mk5-selection").scrollIntoView({block:"end",behavior:"instant"})');await settled();await photo('selection-'+str(w))
                if w==982:
                    await c.evaluate('(()=>{if(document.querySelector("[data-testid=stSidebar]").getBoundingClientRect().x<0)document.querySelector("[data-testid=stExpandSidebarButton] button,[data-testid=stExpandSidebarButton]")?.click()})()')
                await wait('(()=>{let e=document.querySelector(".bmt-brand img"),r=e.getBoundingClientRect();return r.x>=0&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e})()')
                report['viewports'].append(geometry)
            report['checks']['viewports']=True;save()
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        if not report['checks'].get('selection_filter_state'):
            await choose('Marketing untuk diperiksa','Synthetic marketing · #'+str(cfg['marketing'][1]))
            assert await c.evaluate('document.querySelector(".mk5-selection").textContent.includes("25,00%")')
            await choose('Marketing','Synthetic marketing · #'+str(cfg['marketing'][0]))
            await wait('document.querySelector(".mk5-summary").textContent.includes("13 kontrak")')
            assert await c.evaluate('document.querySelector("input[aria-label=\\"Marketing untuk diperiksa\\"]").value==='+json.dumps('Synthetic marketing'))
            await choose('Sektor','Synthetic sector · #'+str(cfg['sectors'][1]))
            await wait('document.querySelector(".mk5-summary").textContent.includes("2 kontrak")')
            await reset()
            await choose('Marketing','Kode belum dipetakan')
            await choose('Sektor','Synthetic sector · #'+str(cfg['sectors'][0]))
            await wait('document.body.textContent.includes("Tidak ada pembiayaan pada cakupan filter ini")')
            assert await c.evaluate('!document.querySelector(".st-key-marketing_drilldown")');await photo('empty')
            back=await sample('empty-reset','[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset")).click()')
            await wait('document.querySelector(".mk5-summary").textContent.includes("20 kontrak")');await settled()
            assert sum(e['phase']=='start' and e['kind']=='horizontal' for e in back['events'])==6
            report['checks']['selection_filter_state']=True;save()
        await reset()
        if not report['checks'].get('drilldowns_pagination'):
            for review,count in ((False,13),(True,4)):
                await choose('Marketing untuk diperiksa','Synthetic marketing · #'+str(cfg['marketing'][0]))
                await click('.st-key-marketing_open_'+('review' if review else 'all')+' button')
                await wait('document.querySelector(".pm-scope-summary")?.textContent.includes('+json.dumps(str(count)+' kontrak')+')');await idle()
                if not review:
                    await c.evaluate('[...document.querySelectorAll(".st-key-monitor_pagination button")].find(e=>e.textContent.includes("Berikutnya")).click()');await wait('document.querySelector(".st-key-monitor_pagination").textContent.includes("Halaman 2")')
                await marketing()
            await reset();await choose('Sektor','Synthetic sector · #'+str(cfg['sectors'][1]))
            await choose('Marketing untuk diperiksa','Synthetic marketing · #'+str(cfg['marketing'][1]))
            await click('.st-key-marketing_open_all button');await wait('document.querySelector(".pm-scope-summary")?.textContent.includes("2 kontrak")')
            assert await c.evaluate('document.querySelector(".pm-scope-summary").textContent.includes("Rp100,00")')
            await marketing();await reset();await choose('Marketing untuk diperiksa','Tidak diketahui')
            await click('.st-key-marketing_open_all button');await wait('document.querySelector(".pm-scope-summary")?.textContent.includes("2 kontrak")')
            assert await c.evaluate('document.querySelector(".pm-scope-summary").textContent.includes("Rp200,00")')
            await marketing();await reset();report['checks']['drilldowns_pagination']=True;save()
        if not report['checks'].get('animation_and_accessibility'):
            await click('.st-key-executive_home_link a');await wait('!!document.querySelector(".ps-kpis")');await settled()
            motion=await sample('entry-motion','document.querySelector(".st-key-executive_marketing_link a").click()')
            await wait('!!document.querySelector(".mk5-charts")');await settled()
            assert any(a['transform'] not in ('none','matrix(1, 0, 0, 1, 0, 0)') for frame in motion['frames'] for a in frame['animations'])
            before=await c.evaluate('window.BMTMotion.inspect().started')
            await choose('Marketing untuk diperiksa','Synthetic marketing · #'+str(cfg['marketing'][1]));await settled()
            assert await c.evaluate('window.BMTMotion.inspect().started')==before
            await choose('Urutkan grafik','Rasio tunggakan terbesar');await settled()
            assert await c.evaluate('document.querySelector(".mk5-row").dataset.marketing==='+json.dumps(str(cfg['marketing'][1])))
            await c.evaluate('document.querySelector(".st-key-marketing_open_review button").focus({preventScroll:true})')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',windowsVirtualKeyCode=9)
            assert await c.evaluate('getComputedStyle(document.activeElement).outlineWidth!=="0px"')
            await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
            await click('.st-key-executive_home_link a');await wait('!!document.querySelector(".ps-kpis")');await settled()
            reduced=await sample('reduced-motion','document.querySelector(".st-key-executive_marketing_link a").click()');await wait('!!document.querySelector(".mk5-charts")');await settled()
            assert not any(e['phase']=='start' for e in reduced['events'])
            await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='no-preference')])
            await choose('Marketing untuk diperiksa','Kode belum dipetakan · belum terpetakan')
            assert await c.evaluate('document.querySelector(".mk5-selection").textContent.includes("—")')
            await photo('zero-outstanding')
            report['checks']['animation_and_accessibility']=True;save()
        if not report['checks'].get('stale_publication'):
            await reset();f.pointer(False)
            try:
                await click('.st-key-marketing_open_review button')
                await wait('document.body.textContent.includes("Publikasi telah berubah")')
                assert await c.evaluate('!document.querySelector(".pm-table [data-detail]")')
            finally:f.pointer(True)
            report['checks']['stale_publication']=True;save()
        await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Keluar")).click()');await wait('!!document.querySelector("input[type=password]")');await idle()
        assert await c.evaluate('!window.BMTMotion && document.querySelector(".st-key-bmt_login").getBoundingClientRect().x===0')
        await login('second');await marketing()
        assert await c.evaluate('document.querySelector("input[aria-label=Marketing]").value==="Semua Marketing" && document.querySelector("input[aria-label=Sektor]").value==="Semua Sektor"')
        await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Keluar")).click()');await wait('!!document.querySelector("input[type=password]")')
        await login('admin');await c.call('Page.navigate',url=url+'/portofolio-marketing')
        await wait('!!document.querySelector(".st-key-admin_shell") || !!document.querySelector("input[type=password]")');await idle()
        assert await c.evaluate('!document.querySelector(".mk5-charts")')
        report['checks']['cross_session_logout_admin_guard']=True
        report.pop('last_failure',None);save();(output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Stage-five browser checks passed on synthetic data through official launcher/middleware.')

if __name__=='__main__':
    from scripts import check_login_visual as driver
    cfg=json.loads((f.OUT/'browser/fixture.json').read_text());driver.check=check
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(f.OUT/'browser/final')]
    driver.main()
