"""Real browser animation observations. All credentials/data from private test fixture."""
import asyncio,base64,json,sys,os,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import stage_motion_fixture as f


async def check(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    cfg=json.loads((f.OUT/'browser/fixture.json').read_text());private=json.loads(f.SECRET.read_text())
    report=dict(official_launcher=True,checks={},observations={},viewports=[])
    saved=output/('browser.json' if os.getenv('BMT_MOTION_REVIEW_ONLY') and not os.getenv('BMT_MOTION_REVIEW_INTERACTIONS') else 'progress.json')
    if (os.getenv('BMT_MOTION_SIM_ONLY') or os.getenv('BMT_MOTION_REVIEW_ONLY')) and saved.exists():report=json.loads(saved.read_text())
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        await c.call('Page.addScriptToEvaluateOnNewDocument',source='window.__motionEvents=[];window.__motionErrors=[];addEventListener("bmt:motion",e=>window.__motionEvents.push(e.detail));addEventListener("error",e=>window.__motionErrors.push(e.message));')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
            (output/'progress.json').write_text(json.dumps(report,indent=2))
        async def wait(js):
            for _ in range(500):
                if await c.evaluate(js):return
                await asyncio.sleep(.03)
            diag=await c.evaluate('({motion:window.BMTMotion?.inspect(),focused:document.activeElement?.getAttribute("aria-label"),combos:[...document.querySelectorAll("input[role=combobox]")].map(e=>({label:e.getAttribute("aria-label"),expanded:e.getAttribute("aria-expanded"),r:e.getBoundingClientRect().toJSON(),hidden:!!e.closest("[data-stale=true]"),visible:getComputedStyle(e).visibility})),options:[...document.querySelectorAll("[role=option]")].map(e=>e.textContent)})')
            (output/'failure-state.json').write_text(json.dumps(diag,indent=2))
            await photo('failure');raise AssertionError('Browser condition: '+js[:180])
        async def idle():
            await wait('document.querySelector("[data-testid=stApp]")?.dataset.testScriptState==="notRunning"')
            await wait('!document.querySelector("[data-stale=\\"true\\"]")')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def run_action(action):
            # Arm before the action, so a still-notRunning old run cannot pass.
            js='''(()=>new Promise(resolve=>{const app=document.querySelector('[data-testid=stApp]');let ran=false,done=false;const observer=new MutationObserver(()=>{if(app.dataset.testScriptState==='running')ran=true;else if(ran)requestAnimationFrame(()=>requestAnimationFrame(()=>finish(true)));});function finish(ok,error=null){if(done)return;done=true;observer.disconnect();clearTimeout(timer);resolve({ok,ran,state:app.dataset.testScriptState,error});}observer.observe(app,{attributes:true,attributeFilter:['data-test-script-state']});const timer=setTimeout(()=>finish(false),12000);try{ACTION;}catch(error){finish(false,error.name+': '+error.message);}}))()'''.replace('ACTION',action)
            result=await c.evaluate(js)
            (output/'last-run-cycle.json').write_text(json.dumps(result))
            assert result['ok'] and result['ran'],result
        async def fill(sel,text,commit=False):
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus({preventScroll:true})')
            for e in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=e,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            for e in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=e,key='Backspace',windowsVirtualKeyCode=8)
            if text:await c.call('Input.insertText',text=text)
            if commit:
                for e in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=e,key='Enter',windowsVirtualKeyCode=13)
        async def sample(name,action,selector,ms=1500):
            js='''(()=>new Promise(resolve=>{let began=performance.now(),frames=[];window.__motionEvents=[];ACTION;function tick(now){let e=document.querySelector(SELECTOR),r=e?.getBoundingClientRect(),s=e?getComputedStyle(e):null;frames.push({ms:now-began,present:!!e,visible:!!r&&r.width>0&&r.height>0&&r.y<innerHeight&&r.bottom>0,opacity:s?.opacity,transform:s?.transform,counters:[...document.querySelectorAll('[data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,text:e.querySelector('[aria-hidden=true]')?.textContent})),animations:document.getAnimations().filter(a=>a.effect?.target?.closest('[data-testid=stMain], [role=dialog]')).map(a=>({class:a.effect.target.className,opacity:getComputedStyle(a.effect.target).opacity,transform:getComputedStyle(a.effect.target).transform})),motion:window.BMTMotion?.inspect()});if(now-began<DURATION)requestAnimationFrame(tick);else resolve({frames,events:window.__motionEvents,errors:window.__motionErrors});}requestAnimationFrame(tick);}))()'''.replace('ACTION',action).replace('SELECTOR',json.dumps(selector)).replace('DURATION',str(ms))
            result=await c.evaluate(js);report['observations'][name]=result
            (output/(name+'.json')).write_text(json.dumps(result,indent=2))
            return result
        async def nav(key,target,name):
            result=await sample(name,'document.querySelector(".st-key-executive_'+key+'_link a").click()',target)
            await wait('!!document.querySelector('+json.dumps(target)+')');await idle()
            return result
        async def scroll(selector):
            # Scroll only the nearest actual scroller. scrollIntoView may also
            # scroll the page behind a native modal and trigger its scroll lock.
            await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');for(let p=e.parentElement;p;p=p.parentElement){let s=getComputedStyle(p);if(/auto|scroll/.test(s.overflowY)&&p.scrollHeight>p.clientHeight){p.scrollTop+=e.getBoundingClientRect().top-p.getBoundingClientRect().top-p.clientHeight/3;break}}})()');await idle()
        async def choose(label,value):
            sel='input[role=combobox][aria-label='+json.dumps(label)+']'
            await scroll(sel)
            if await c.evaluate('!!document.querySelector('+json.dumps(sel)+').closest("[role=dialog]")'):
                # A native modal may restore scroll after its fragment arrives.
                # Use the real wheel path, then await the control's actual hit
                # target instead of assuming two RAFs mean scroll has settled.
                await c.call('Input.dispatchMouseEvent',type='mouseWheel',x=700,y=500,deltaX=0,deltaY=650)
                await wait('(()=>{let e=document.querySelector('+json.dumps(sel)+'),r=e.getBoundingClientRect();return r.top>50&&r.bottom<innerHeight-120})()')
                await c.evaluate('new Promise((resolve,reject)=>{let start=performance.now(),last=start,top=null;function tick(now){let y=document.querySelector('+json.dumps(sel)+').getBoundingClientRect().top;if(top===null||Math.abs(y-top)>.1){top=y;last=now}if(now-start>250&&now-last>180)resolve(true);else if(now-start>3000)reject(new Error("Modal scroll did not settle"));else requestAnimationFrame(tick)}requestAnimationFrame(tick)})')
            if os.getenv('BMT_MOTION_DROPDOWN_PROBE'):
                await c.evaluate('window.__dropFrames=[];window.__dropFocus=[];window.__dropFocusListener=e=>window.__dropFocus.push({type:e.type,tag:e.target.tagName,label:e.target.getAttribute?.("aria-label"),at:performance.now()});addEventListener("focusin",window.__dropFocusListener);addEventListener("focusout",window.__dropFocusListener);window.__dropDone=new Promise(resolve=>{let start=performance.now();function tick(now){let e=document.querySelector('+json.dumps(sel)+');window.__dropFrames.push({ms:now-start,expanded:e?.getAttribute("aria-expanded"),options:[...document.querySelectorAll("[role=option]")].map(e=>e.textContent),focus:document.activeElement?.getAttribute("aria-label"),state:document.querySelector("[data-testid=stApp]").dataset.testScriptState,motion:window.BMTMotion?.inspect(),top:e?.getBoundingClientRect().top});if(now-start<1200)requestAnimationFrame(tick);else resolve({frames:window.__dropFrames,focus:window.__dropFocus});}requestAnimationFrame(tick);});')
            # Modal focus scopes need a real focus-taking activation. A synthetic
            # HTMLElement.click can open then immediately blur/close the popup.
            point=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]"),r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;return {x,y,hit:e.contains(document.elementFromPoint(x,y))}})()')
            assert point.pop('hit'),point
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
            if os.getenv('BMT_MOTION_DROPDOWN_PROBE'):
                data=await c.evaluate('window.__dropDone');(output/'dropdown-probe.json').write_text(json.dumps(data,indent=2))
                return
            await wait('document.querySelector('+json.dumps(sel)+').getAttribute("aria-expanded")==="true"')
            (output/'dropdown-debug.json').write_text(json.dumps(await c.evaluate('({options:[...document.querySelectorAll("[role=option]")].map(e=>e.textContent),expanded:document.querySelector('+json.dumps(sel)+').getAttribute("aria-expanded"),script:document.querySelector("[data-testid=stApp]").dataset.testScriptState})'),indent=2))
            await wait('[...document.querySelectorAll("[role=option]")].some(e=>e.textContent.trim()==='+json.dumps(value)+')')
            await run_action('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+').click()')
            await idle()
        async def review():
            """Remaining coverage only; preserve the already-passing scenario run."""
            def starts(r,kind=None):return sum(e['phase']=='start' and (kind is None or e['kind']==kind) for e in r['events'])
            async def settled():await wait('window.BMTMotion && window.BMTMotion.inspect().active===0')
            pages=(('home','.ps-kpis'),('monitoring','.pm-table'),('maturity','.mt-kpis'),('concentration','.ca-charts'))
            for w,h,dpr in (() if os.getenv('BMT_MOTION_REVIEW_INTERACTIONS') else ((1366,768,1),(1440,900,1),(982,776,1.25))):
                await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
                for key,target in pages:
                    await nav(key,target,f'{key}-entry-{w}');await settled()
                    if key in ('home','maturity','concentration'):
                        dest={'home':'.ps-chart-grid','maturity':'.mt-chart-grid','concentration':'.ca-charts'}[key]
                        await sample(f'{key}-scroll-{w}','document.querySelector('+json.dumps(dest)+').scrollIntoView({block:"end",behavior:"instant"})',dest)
                        await settled()
                        again=await sample(f'{key}-scroll-repeat-{w}','document.querySelector('+json.dumps(dest)+').scrollIntoView({block:"start",behavior:"instant"})',dest,600)
                        assert starts(again)==0,(key,w,'Scroll replay')
                    geometry=await c.evaluate('(()=>{let m=document.querySelector("[data-testid=stMain]"),s=document.querySelector("[data-testid=stSidebar]"),e=document.querySelector(".bmt-brand img"),r=e.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth>m.clientWidth+1,sidebarX:s.getBoundingClientRect().x,logoWidth:r.width,logoX:r.x,logoHit:r.x>=0&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e,motion:window.BMTMotion.inspect(),finalCounts:[...document.querySelectorAll("[data-bmt-count]")].every(e=>e.querySelector("[aria-hidden=true]")?.textContent===e.dataset.bmtFinal)}})()')
                    assert not geometry['overflow'] and geometry['finalCounts'],(key,geometry)
                    if w>982:assert geometry['logoHit'],geometry
                    report['viewports'].append(dict(page=key,**geometry))
                    await photo(f'{key}-{w}')
                    if key=='monitoring':
                        await sample(f'detail-open-{w}','document.querySelector(".pm-table [data-detail]").click()','.pm-detail-heading')
                        await wait('!!document.querySelector(".pm-detail-heading")');await settled()
                        bounds=await c.evaluate('(()=>{let r=document.querySelector("[role=dialog]").getBoundingClientRect();return r.x>=0&&r.right<=innerWidth+1})()')
                        assert bounds
                        await photo(f'detail-{w}')
                        await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Kembali ke daftar")).click()')
                        await wait('!document.querySelector("[role=dialog]")');await idle()
                if w==982:
                    await c.evaluate('(()=>{let e=document.querySelector("[data-testid=stSidebar]");if(e.getBoundingClientRect().x<0)document.querySelector("[data-testid=stExpandSidebarButton] button,[data-testid=stExpandSidebarButton]")?.click()})()')
                    await wait('(()=>{let e=document.querySelector(".bmt-brand img"),r=e.getBoundingClientRect();return r.x>=0&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e})()')
                    await photo('sidebar-982')
            report['checks']['three_viewports_scroll_no_replay_counters_final_sidebar_dialog_bounds']=True
            # Actual keyboard focus and paint feedback, without replaying data.
            await c.evaluate('document.querySelector(".st-key-executive_concentration_link a").focus({preventScroll:true})')
            for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='Tab',code='Tab',windowsVirtualKeyCode=9)
            focus=await c.evaluate('({tag:document.activeElement.tagName,outline:getComputedStyle(document.activeElement).outlineWidth,color:getComputedStyle(document.activeElement).outlineColor})')
            assert focus['outline']!='0px',focus
            report['checks']['keyboard_focus']=focus
            await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
            await nav('concentration','.ca-charts','concentration-interactions')
            instance=await c.evaluate('window.BMTMotion.inspect().instance')
            for label,dimension in (('Tenor tercatat','tenor'),('Nominal awal','nominal'),('Sektor ekonomi','sector')):
                action='[...document.querySelectorAll("[role=tab]")].find(e=>e.textContent.includes('+json.dumps(label)+')).click()'
                obs=await sample('dimension-'+dimension,action,'.ca-charts')
                await wait('document.querySelector(".ca-charts").dataset.dimension==='+json.dumps(dimension));await settled()
                if dimension=='sector':
                    assert starts(obs,'horizontal')==0,'Returning unchanged geometry should not replay'
                else:assert starts(obs,'horizontal')>0,(dimension,'No changed chart motion')
            unchanged=await sample('chart-hover-focus','document.querySelector(".ca-row").focus({preventScroll:true})','.ca-charts',600)
            assert starts(unchanged)==0
            assert await c.evaluate('window.BMTMotion.inspect().instance==='+json.dumps(instance))
            report['checks']['dimension_changes_hover_focus_no_controller_replacement']=True
            # Group callback uses latest native widget, then BI scope is intact.
            await choose('Kelompok untuk diperiksa','Synthetic sector · kelompok '+str(cfg['sectors'][1]))
            count=await c.evaluate('document.querySelector('+json.dumps('.ca-row[data-group="'+str(cfg['sectors'][1])+'"]')+').dataset.count')
            await c.evaluate('[...document.querySelectorAll(".st-key-concentration_drilldown button")].find(e=>e.textContent.includes("Lihat pembiayaan")).click()');await wait('!!document.querySelector(".pm-table")');await idle()
            assert await c.evaluate('document.querySelector(".pm-scope-summary").textContent.includes('+json.dumps(count+' kontrak')+')')
            report['checks']['group_drilldown_count_after_animation']=True
            # Interrupt an active filter reveal with reset; final DOM must win.
            await nav('concentration','.ca-charts','rapid-filter-entry')
            await c.evaluate('window.__rapidEvents=[];window.__rapidFired=false;window.__rapidListener=e=>{window.__rapidEvents.push(e.detail);if(!window.__rapidFired&&e.detail.phase==="start"&&e.detail.kind==="horizontal"){window.__rapidFired=true;[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset")).click()}};addEventListener("bmt:motion",window.__rapidListener)')
            try:
                # The second marketing changes the maximum/geometry; the first
                # leaves surviving sector bars exactly unchanged (no replay).
                await choose('Marketing','Synthetic marketing · #'+str(cfg['marketing'][1]))
                await wait('window.__rapidFired')
                await wait('document.querySelector(".ca-summary").textContent.includes("22 kontrak")');await settled()
            finally:await c.evaluate('removeEventListener("bmt:motion",window.__rapidListener)')
            rapid=await c.evaluate('({events:window.__rapidEvents})')
            (output/'rapid-filter-reset.json').write_text(json.dumps(rapid,indent=2))
            assert sum(e['phase']=='cancel' for e in rapid['events'])>0,'Active filter motion was not exercised'
            assert await c.evaluate('[...document.querySelectorAll(".ca-row")].every(e=>getComputedStyle(e).opacity==="1"&&!e.getAnimations().length)')
            report['checks']['rapid_filter_reset_cancels_old_motion_last_scope_wins']=True
            # Sampled frames at their actual capture cadence, not a 60fps video.
            import io,time
            from PIL import Image
            frames=[];times=[]
            for key,target in pages:
                await click('.st-key-executive_'+key+'_link a')
                for _ in range(12):
                    times.append(time.monotonic())
                    shot=await c.call('Page.captureScreenshot',format='png')
                    frames.append(Image.open(io.BytesIO(base64.b64decode(shot['data']))).convert('RGB').resize((960,600)))
                    await asyncio.sleep(.07)
                await wait('!!document.querySelector('+json.dumps(target)+')');await idle()
            durations=[max(20,round((b-a)*1000)) for a,b in zip(times,times[1:])]+[100]
            frames[0].save(output/'four-pages-motion.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0)
            with Image.open(output/'four-pages-motion.gif') as clip:
                assert clip.n_frames>1
                clip.seek(clip.n_frames-1);clip.load()
                report['recording']=dict(file='four-pages-motion.gif',sampled=True,frames=clip.n_frames,elapsed_ms=sum(durations),realtime_60fps=False)
            (output/'recording.json').write_text(json.dumps(report['recording'],indent=2))
            # Existing outside-page animation rules remain active; no redesign.
            legacy=await nav('marketing','[data-bmt-marketing-plot]','marketing-regression')
            assert starts(legacy)>0
            report['checks']['legacy_marketing_motion_still_active']=True
            # Reduced motion applies to entry, scroll, dialog, data/final text.
            await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
            for key,target in pages:
                result=await nav(key,target,'reduced-'+key)
                await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo({top:10000,behavior:"instant"})');await idle()
                assert starts(result)==0 and await c.evaluate('window.BMTMotion.inspect().active===0&&window.BMTMotion.inspect().reduced'),key
                if key=='monitoring':
                    r=await sample('reduced-detail','document.querySelector(".pm-table [data-detail]").click()','.pm-detail-heading',600)
                    assert starts(r)==0
                    await wait('!!document.querySelector(".pm-detail-heading")')
                    await click('.st-key-monitor_sim_expander summary');await wait('!!document.querySelector(".st-key-monitor_sim_calculate button")')
                    assert await c.evaluate('!document.querySelector(".pm-simulation-result")'),'Scenario leaked into reopened detail'
                    await choose('Periode skenario','Bulanan — asumsi skenario')
                    for part,value in (('day','31'),('month','01'),('year','2024')):
                        await c.evaluate('document.querySelector('+json.dumps('.st-key-monitor_sim_start [role=spinbutton][data-type='+part+']')+').focus()')
                        for digit in value:
                            for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),**({'text':digit} if event=='keyDown' else {}))
                    await c.evaluate('document.querySelector(".st-key-monitor_sim_calculate button").focus()');await idle()
                    await wait('document.querySelector(".st-key-monitor_sim_start input[type=date]").value==="2024-01-31"')
                    result=await sample('reduced-simulation','document.querySelector(".st-key-monitor_sim_calculate button").click()','.pm-simulation-result')
                    await wait('!!document.querySelector(".pm-simulation-result")')
                    assert starts(result)==0
                    await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Kembali ke daftar")).click()');await wait('!document.querySelector("[role=dialog]")');await idle()
            report['checks']['reduced_motion_four_pages_and_detail_visible_no_motion']=True
            await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='no-preference')])
            await nav('home','.ps-kpis','summary-rerun')
            unchanged=await sample('summary-source-expander','document.querySelector(".st-key-summary_source_detail summary").click()','.ps-kpis')
            assert starts(unchanged)==0
            # Test-only failed-controller simulation. Data must stay readable.
            await c.evaluate('window.BMTMotion.dispose();delete window.BMTMotion')
            assert await c.evaluate('[...document.querySelectorAll(".ps-kpi")].every(e=>getComputedStyle(e).opacity==="1"&&e.getBoundingClientRect().height>0)&&[...document.querySelectorAll("[data-bmt-count]")].every(e=>e.querySelector("[aria-hidden=true]").textContent===e.dataset.bmtFinal)')
            report['checks']['failed_controller_keeps_static_data_and_accessible_final_text']=True
            await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Keluar")).click()')
            await wait('!!document.querySelector("input[type=password]")');await idle()
            assert await c.evaluate('!window.BMTMotion && document.querySelector(".st-key-bmt_login").getBoundingClientRect().x===0')
            report['checks']['logout_cleanup_and_login_isolation']=True
            (output/'review.json').write_text(json.dumps(report,indent=2));await photo('login-after')
            print('Remaining four-page browser review passed; observations use RAF and actual WAAPI computed styles.')
        async def data_review():
            """Only the two remaining empty/reset paths and a different record."""
            evidence={}
            for key,target,selector,expected in (('home','.ps-composition','.ps-bar-row',10),('maturity','.mt-chart-grid','.mt-row',12)):
                await nav(key,target,key+'-data-entry')
                before=await c.evaluate('[...document.querySelectorAll('+json.dumps(selector)+')].map(e=>e.dataset.value??e.dataset.amount??null)')
                await choose('Marketing','Synthetic marketing · #'+str(cfg['marketing'][0]))
                await choose('Sektor','Synthetic sector · #'+str(cfg['sectors'][1]))
                await wait('document.body.textContent.includes('+json.dumps('Tidak ada kontrak pada kombinasi' if key=='home' else 'Tidak ada record pada kombinasi')+')');await idle()
                reset=await sample(key+'-empty-reset','[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset")).click()',target)
                await wait('window.BMTMotion.inspect().active===0');await idle()
                count=sum(e['phase']=='start' and e['kind']=='horizontal' for e in reset['events'])
                assert count==expected,(key,count)
                after=await c.evaluate('[...document.querySelectorAll('+json.dumps(selector)+')].map(e=>e.dataset.value??e.dataset.amount??null)')
                assert before==after,(key,'Final data changed across empty/reset')
                evidence[key]=dict(reset_horizontal_starts=count,final_data_equal=True)
            await choose('Kelompok jatuh tempo','Lewat 91–180 hari · 2 kontrak')
            await click('.st-key-maturity_open_monitoring button');await wait('!!document.querySelector(".pm-table")');await idle()
            assert await c.evaluate('document.querySelector(".pm-scope-summary").textContent.includes("2 kontrak")')
            first=await c.evaluate('document.querySelectorAll(".pm-table [data-detail]")[0].dataset.detail')
            second=await c.evaluate('document.querySelectorAll(".pm-table [data-detail]")[1].dataset.detail')
            assert first!=second
            for index,code in ((0,first),(1,second)):
                await c.evaluate('document.querySelectorAll(".pm-table [data-detail]")['+str(index)+'].click()');await wait('document.querySelector(".pm-detail-heading code")?.textContent==='+json.dumps(code));await idle()
                await c.evaluate('(()=>{let e=document.querySelector(".st-key-monitor_sim_expander summary");if(!e.parentElement.open)e.click()})()');await wait('!!document.querySelector(".st-key-monitor_sim_calculate button")')
                assert await c.evaluate('!document.querySelector(".pm-simulation-result")')
                await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Kembali ke daftar")).click()');await wait('!document.querySelector("[role=dialog]")');await idle()
            evidence['maturity_drilldown_and_record_change_without_old_scenario']=True
            (output/'data-review.json').write_text(json.dumps(evidence,indent=2))
            print('Summary/maturity empty-reset and different-record regression passed.')
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url+'/pimpinan')
        await wait('!!document.querySelector("input[type=password]")');await idle()
        await fill('input[aria-label=Username]',private['username']);await fill('input[type=password]',private['password'])
        await sample('summary-login-resume' if os.getenv('BMT_MOTION_SIM_ONLY') else 'summary-login','document.querySelector("[data-testid=stFormSubmitButton] button").click()','.ps-kpis',2200)
        await wait('!!document.querySelector(".ps-kpis") && !!window.BMTMotion');await idle()
        expected=hashlib.sha256((ROOT/'assets/js/motion.js').read_text(encoding='utf8').encode()).hexdigest()[:12]
        assert await c.evaluate('window.BMTMotion.version==='+json.dumps(expected)),'Test server has not loaded the current controller; restart only its owned fixture process'
        if os.getenv('BMT_MOTION_DATA_REVIEW'):
            await data_review();return
        if os.getenv('BMT_MOTION_REVIEW_ONLY'):
            await review();return
        if not os.getenv('BMT_MOTION_SIM_ONLY'):
            await nav('maturity','.mt-kpis','maturity-entry')
            await nav('concentration','.ca-charts','concentration-entry')
        await nav('monitoring','.pm-table','monitor-entry')
        await wait('!!document.querySelector(".pm-table [data-detail]")')
        await sample('detail-open','document.querySelector(".pm-table [data-detail]").click()','.pm-detail-heading')
        await wait('!!document.querySelector(".pm-detail-heading")');await idle()
        await run_action('document.querySelector(".st-key-monitor_sim_expander summary").click()');await wait('!!document.querySelector(".st-key-monitor_sim_calculate button")');await idle()
        # Date fields are native segmented inputs; leave the control to commit.
        await choose('Periode skenario','Bulanan — asumsi skenario')
        if os.getenv('BMT_MOTION_DROPDOWN_PROBE'):
            print('Native dropdown focus/rerun/frame probe saved; no application change.');return
        for part,value in (('day','31'),('month','01'),('year','2024')):
            sel='.st-key-monitor_sim_start [role=spinbutton][data-type='+part+']'
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()')
            for digit in value:
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),**({'text':digit} if kind=='keyDown' else {}))
        await scroll('.st-key-monitor_sim_expander [data-testid=stCaptionContainer]')
        point=await c.evaluate('(()=>{let r=document.querySelector(".st-key-monitor_sim_expander [data-testid=stCaptionContainer]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
        for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
        await wait('document.querySelector(".st-key-monitor_sim_start input[type=date]")?.value==="2024-01-31"');await idle()
        await sample('simulation-result','document.querySelector(".st-key-monitor_sim_calculate button").click()','.pm-simulation-result')
        await wait('!!document.querySelector(".pm-simulation-result")');await idle()
        await photo('simulation')
        if not os.getenv('BMT_MOTION_BEFORE'):
            async def settled():await wait('window.BMTMotion && window.BMTMotion.inspect().active===0')
            def starts(r,kind):return sum(e['phase']=='start' and e['kind']==kind for e in r['events'])
            def moving(r):return any(a['transform'] not in (None,'none','matrix(1, 0, 0, 1, 0, 0)') or float(a['opacity'])<.99 for frame in r['frames'] for a in frame['animations'])
            for name,kind in (('maturity-entry','horizontal'),('concentration-entry','horizontal'),('detail-open','detail'),('simulation-result','result')):
                obs=report['observations'][name]
                assert starts(obs,kind)>0 and moving(obs),(name,'No actual computed motion')
            report['checks']['new_targets_have_actual_browser_motion']=True
            await settled()
            await fill('.st-key-monitor_sim_months input','7',True)
            await wait('!document.querySelector(".pm-simulation-result")');await idle()
            changed=await sample('simulation-recalculate','document.querySelector(".st-key-monitor_sim_calculate button").click()','.pm-simulation-result')
            await wait('document.querySelectorAll(".sm-schedule tbody tr").length===7');await settled()
            assert starts(changed,'result')==1 and moving(changed)
            schedule=await c.evaluate('[...document.querySelectorAll(".sm-schedule tbody tr")].map(e=>[...e.cells].map(c=>c.textContent))')
            from decimal import Decimal
            money=lambda s:Decimal(s.replace('Rp','').replace('.','').replace(',','.'))
            assert sum(money(r[2]) for r in schedule)==Decimal('100') and money(schedule[-1][3])==0 and schedule[1][1]=='29-02-2024'
            unchanged=await sample('simulation-same-input','document.querySelector(".st-key-monitor_sim_calculate button").click()','.pm-simulation-result')
            assert starts(unchanged,'result')==0
            await c.evaluate('[...document.querySelectorAll("summary")].find(e=>e.textContent.includes("Alternatif skenario bulanan")).click()');await idle()
            assert await c.evaluate('[...document.querySelectorAll("[role=dialog] [data-bmt-page]")].every(e=>e.dataset.bmtPage==="Pemantauan Pembiayaan")')
            await click('.st-key-monitor_sim_reset button');await wait('!document.querySelector(".pm-simulation-result")')
            await c.evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent.includes("Kembali ke daftar")).click()');await wait('!document.querySelector("[role=dialog]")');await idle()
            report['checks']['scenario_invalidation_same_input_no_replay_leap_rounding_and_native_close']=True
            paged=await sample('monitor-all','[...document.querySelectorAll(".st-key-monitor_tabs button")].find(e=>e.textContent.includes("Semua Pembiayaan")).click()','.pm-table')
            await wait('document.querySelector(".pm-scope-summary")?.textContent.includes("22 kontrak")')
            assert starts(paged,'panel')==0
            paged=await sample('monitor-pagination','[...document.querySelectorAll("button")].find(e=>e.textContent==="Berikutnya").click()','.pm-table')
            await wait('document.querySelector(".st-key-monitor_pagination")?.textContent.includes("Halaman 2")')
            assert starts(paged,'panel')==0
            report['checks']['no_table_cascade_on_scope_or_pagination']=True
            await nav('concentration','.ca-charts','concentration-return')
            old=await c.evaluate('document.querySelector(".ca-summary").dataset.concentrationScope')
            await choose('Marketing','Synthetic marketing · #'+str(cfg['marketing'][0]))
            await wait('document.querySelector(".ca-summary").dataset.concentrationScope!=='+json.dumps(old));await settled()
            await choose('Sektor','Synthetic sector · #'+str(cfg['sectors'][1]))
            await wait('document.body.textContent.includes("Tidak ada pembiayaan pada cakupan filter ini")');await idle()
            returned=await sample('concentration-empty-reset','[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset")).click()','.ca-charts')
            await wait('document.querySelector(".ca-summary")?.textContent.includes("22 kontrak")');await settled()
            assert starts(returned,'horizontal')==4,('Reset from wholly empty scope did not reveal every returning group',starts(returned,'horizontal'))
            report['checks']['empty_scope_reset_reveals_returning_bars']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Motion browser baseline captured; RAF/WAAPI observed, not inferred from static screenshots.')


if __name__=='__main__':
    from scripts import check_login_visual as driver
    cfg=json.loads((f.OUT/'browser/fixture.json').read_text());driver.check=check
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(f.OUT/('before' if os.getenv('BMT_MOTION_BEFORE') else 'final'))]
    driver.main()
