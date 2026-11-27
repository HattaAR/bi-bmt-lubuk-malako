"""Comparable browser timings and transition samples through real app.py login."""
import asyncio,base64,json,os,statistics,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads(Path('tests/.interaction-browser-config.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
    secret=json.loads(Path('tests/.interaction-browser-secret.json').read_text())
    phase=os.getenv('BI_BMT_PROFILE_PHASE','before');report={'phase':phase,'contracts':cfg['contracts'],'timings':[],'layouts':[],'transitions':[]}
    resume=os.getenv('BI_BMT_BENCH_RESUME')=='1'
    layout_only=os.getenv('BI_BMT_BENCH_LAYOUT_ONLY')=='1'
    if resume or layout_only:report=json.loads((output/('timings.json' if layout_only else 'timings-progress.json')).read_text())
    async with connect(ws_url,max_size=12000000) as ws:
        c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        a=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=a['sessionId']
        await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
        report['browser']=(await c.call('Browser.getVersion'))['product']
        async def photo(name):
            r=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(r['data']))
        async def wait(expr):
            for _ in range(400):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            await photo('failed-state');raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.getAttribute('data-test-script-state')==='notRunning'")
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.25)
        async def click(expr):await c.evaluate(expr+'.click()')
        async def mouse(selector):
            p=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center"});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            await c.call('Input.dispatchMouseEvent',type='mousePressed',button='left',clickCount=1,**p)
            await c.call('Input.dispatchMouseEvent',type='mouseReleased',button='left',clickCount=1,**p)
        async def login():
            await wait("!!document.querySelector('input[type=password]')");await idle();await c.call('Page.bringToFront')
            for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
                await mouse(selector);await c.evaluate('document.querySelector('+json.dumps(selector)+').select()');await c.call('Input.insertText',text=value)
            await click('document.querySelector("[data-testid=stFormSubmitButton] button")')
            await wait("!!document.querySelector('.bmt-kpi') && !!document.querySelector('.st-key-executive_quality_link a')");await idle()
        async def measured(name,action,ready,local=False):
            # Browser clock; polling/IPC does not enter the measured interval.
            result=await c.evaluate('''(()=>new Promise((resolve,reject)=>{let start=performance.now(),ran=false,frames=[];
              let sample=()=>{let app=document.querySelector('[data-testid=stApp]'),logo=document.querySelector('.bmt-brand img');
               let state=app?.getAttribute('data-test-script-state');if(state==='running')ran=true;
               if(frames.length<1200)frames.push({ms:performance.now()-start,state,logo_width:logo?.getBoundingClientRect().width||0,main_x:document.querySelector('[data-testid=stMain]')?.getBoundingClientRect().x||0});};
              let observer=new MutationObserver(sample);observer.observe(document.body,{attributes:true,subtree:true,childList:true});
              ('''+action+''').click();
              let tick=()=>{sample();if(('''+ready+''')&&document.querySelector('[data-testid=stApp]')?.getAttribute('data-test-script-state')==='notRunning'&&(ran||'''+str(local).lower()+''')){let elapsed=performance.now()-start;observer.disconnect();resolve({elapsed_ms:elapsed,ran,logo_max:Math.max(...frames.map(x=>x.logo_width)),main_x_min:Math.min(...frames.map(x=>x.main_x)),main_x_max:Math.max(...frames.map(x=>x.main_x)),samples:frames});return;}if(performance.now()-start>8000){observer.disconnect();resolve({failed:true,ran,alerts:[...document.querySelectorAll('[data-testid=stAlert]')].map(e=>e.textContent),date:document.querySelector('.st-key-sim_start input[type=date]')?.value,months:document.querySelector('.st-key-sim_months input')?.value});return;}requestAnimationFrame(tick);};requestAnimationFrame(tick);
            }))()''')
            if result.get('failed'):
                await photo('failed-state');raise AssertionError(json.dumps(result))
            samples=result.pop('samples');report['timings'].append({'operation':name,**result})
            (output/'timings-progress.json').write_text(json.dumps(report,indent=2))
            return samples
        async def nav(key,target,timed=False):
            action='document.querySelector(".st-key-executive_'+key+'_link a")'
            ready='!!document.querySelector('+json.dumps(target)+')'
            await wait('!!'+action)
            if timed:return await measured('navigasi_beranda_kualitas',action,ready)
            await click(action);await wait(ready);await idle()
        async def choose(label,text,name,ready):
            select='[role=combobox][aria-label='+json.dumps(label)+']'
            await click('document.querySelector('+json.dumps(select)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
            await wait("!!document.querySelector('[role=option]')")
            return await measured(name,'[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(text)+')',ready)
        async def layout():
            return await c.evaluate("""(()=>{let rect=e=>{if(!e)return null;let r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom}},side=document.querySelector('[data-testid=stSidebar]'),labels=[...document.querySelectorAll('.st-key-executive_sidebar p')];return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},sidebar:rect(side),main:rect(document.querySelector('[data-testid=stMain]')),overflow:document.documentElement.scrollWidth>innerWidth,logo:rect(document.querySelector('.bmt-brand img')),groups:labels.filter(e=>['NAVIGASI UTAMA','ANALISIS & PROYEKSI'].includes(e.textContent.trim())).map(e=>({text:e.textContent,rect:rect(e),display:getComputedStyle(e).display,visibility:getComputedStyle(e).visibility})),first:rect(document.querySelector('.st-key-executive_home_link a')),historical:rect(document.querySelector('.st-key-executive_historical_link a'))}})()""")
        await size(1440,900);await c.call('Page.navigate',url=url);await login()
        report['initial_dom']=await c.evaluate("({path:location.pathname,links:[...document.querySelectorAll('[data-testid=stSidebar] a')].map(e=>({label:e.textContent,html:e.outerHTML.slice(0,500)})),sidebar:!!document.querySelector('.st-key-executive_sidebar')})")
        (output/'initial-dom.json').write_text(json.dumps(report['initial_dom'],indent=2))
        # Warm both routes once. First import/login is excluded from warm medians.
        await nav('quality','.qp-root');await nav('home','.bmt-kpi')
        for i in range(0 if resume or layout_only else 5):
            await nav('quality','.qp-root',True);await nav('home','.bmt-kpi')
            await choose('Marketing','Marketing Uji A','filter_marketing',"document.querySelector('.bmt-kpi').textContent.includes('214 kontrak')")
            await measured('reset_filter','[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset filter"))',"document.querySelector('.bmt-kpi').textContent.includes('427 kontrak')")
            basis='Jumlah Kontrak' if i%2==0 else 'Outstanding'
            await measured('ganti_grafik','[...document.querySelectorAll(".st-key-executive_composition button")].find(e=>e.textContent.trim()==='+json.dumps(basis)+')',"!!document.querySelector('.bmt-composition')")
        await nav('monitoring','.pm-table')
        for i in range(0 if resume or layout_only else 5):
            await measured('detail_kontrak','document.querySelector("button[data-detail]")',"!!document.querySelector('[role=dialog] .pm-detail-heading')")
            await click('[...document.querySelectorAll("[role=dialog] button")].find(e=>e.textContent.includes("Kembali ke daftar"))');await wait("!document.querySelector('[role=dialog]')");await idle()
        if not layout_only:
            await nav('simulation','.st-key-sim_code')
            await wait("!!document.querySelector('[role=combobox][aria-label=\"Kontrak pembiayaan\"]')")
            contract_select='[role=combobox][aria-label="Kontrak pembiayaan"]'
            await click('document.querySelector('+json.dumps(contract_select)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
            await wait("[...document.querySelectorAll('[role=option]')].some(e=>e.textContent.trim().startsWith('PB-'))")
            await measured('pilih_kontrak','[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim().startsWith("PB-"))',"!!document.querySelector('.st-key-sim_start input[type=date]')")
            for part,value in (('day','31'),('month','01'),('year','2026')):
                await mouse('.st-key-sim_start [role=spinbutton][data-type='+part+']')
                for digit in value:
                    await c.call('Input.dispatchKeyEvent',type='keyDown',key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit),text=digit)
                    await c.call('Input.dispatchKeyEvent',type='keyUp',key=digit,code='Digit'+digit,windowsVirtualKeyCode=48+int(digit))
            await c.call('Input.dispatchKeyEvent',type='keyDown',key='Tab',windowsVirtualKeyCode=9)
            await c.call('Input.dispatchKeyEvent',type='keyUp',key='Tab',windowsVirtualKeyCode=9)
            await mouse('.st-key-simulation_assumptions h2');await idle()
            await wait("document.querySelector('.st-key-sim_start [data-testid=stDateInputCalendarButton]')?.getAttribute('aria-expanded')==='false'")
            await wait("document.querySelector('.st-key-sim_start input[type=date]')?.value==='2026-01-31'")
            for i in range(5):await measured('hitung_simulasi','[...document.querySelectorAll(".st-key-simulation_assumptions button")].find(e=>e.textContent.includes("Hitung Simulasi"))',"document.querySelectorAll('.sm-schedule tbody tr').length===12")
        # Save timing evidence before slower transition captures and layout checks.
        report['summary']={op:{'n':len(v:=[r['elapsed_ms'] for r in report['timings'] if r['operation']==op]),'median_ms':round(statistics.median(v),2),'min_ms':round(min(v),2),'max_ms':round(max(v),2)} for op in sorted({r['operation'] for r in report['timings']})}
        (output/'timings.json').write_text(json.dumps(report,indent=2));print(json.dumps(report['summary']),flush=True)
        for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
            await size(w,h,dpr)
            for key,target in (('home','.bmt-kpi'),('quality','.qp-root'),('monitoring','.pm-table'),('concentration','.cn-root'),('marketing','.mk-root'),('historical','.st-key-executive_historical_page'),('simulation','.st-key-sim_code'),('history_trends','.st-key-trend_empty'),('methodology','[role=tab]')):
                await nav(key,target);entry=await layout();entry['page']=key;report['layouts'].append(entry)
                if phase=='after':
                    assert not entry['overflow'] and len(entry['groups'])==2
                    for g,next_key in zip(entry['groups'],('first','historical')):
                        assert g['rect']['height']>0 and g['display']!='none' and entry[next_key]['y']-g['rect']['bottom']>=6
                if key in ('home','historical','quality'):await photo(f'{key}-{w}')
            # Native collapse must retain a visible expansion control.
            await click('document.querySelector('+json.dumps('button[aria-label="Collapse sidebar"]')+')');await wait("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
            await asyncio.sleep(.35)  # Observe the native collapse animation after it settles.
            closed=await layout();report.setdefault('closed_sidebar',[]).append(closed)
            if phase=='after':assert closed['main']['x']==0
            await click('document.querySelector('+json.dumps('button[aria-label="Expand sidebar"]')+')');await wait("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='false'");await asyncio.sleep(.35)
        await size(1440,900);await nav('home','.bmt-kpi')
        # Sequential frames, separate from timing rounds, never covering slowness with UI delays.
        for label,action,target in (('quality','document.querySelector(".st-key-executive_quality_link a")','.qp-root'),('logout','[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))','input[type=password]')):
            await click(action)
            for i in range(8):
                await photo(f'transition-{label}-{i:02d}');m=await layout();m['frame']=i;m['transition']=label;report['transitions'].append(m)
                await asyncio.sleep(.04)
            await wait('!!document.querySelector('+json.dumps(target)+')');await idle()
        login_layout=await layout();report['login_after_logout']=login_layout
        await photo('login-after-logout')
        if phase=='after':
            assert login_layout['main']['x']==0 and login_layout['main']['width']==1440
            assert not await c.evaluate("(()=>{let e=document.querySelector('button[aria-label=\"Collapse sidebar\"]');return !!e&&e.getBoundingClientRect().width>0})()")
        await login();await nav('home','.bmt-kpi');report['login_again']=True
        (output/'layout-checks.json').write_text(json.dumps(report,indent=2))
        if phase=='after':
            # All fixture writes remain in the explicitly named synthetic DB.
            from tests.mysql_support import get_test_connection
            from tests import test_active_kpis as fixtures
            fixture=fixtures.ActiveKPIMySQLTests()
            fixture.factory=lambda:get_test_connection(database=cfg['database'])
            with fixture.factory() as connection:
                with connection.cursor() as cur:
                    cur.execute('SELECT published_by FROM dataset_publications WHERE publication_id=%s',(cfg['publication_id'],))
                    fixture.actor=cur.fetchone()['published_by']
            new=fixture.portfolio([('L','100','77','0',0,0)])
            await nav('quality','.qp-root');await nav('home','.bmt-kpi')
            await wait("document.querySelector('.bmt-kpi').textContent.includes('1 kontrak aktif')")
            assert await c.evaluate("document.querySelector('.bmt-kpi-value').textContent.includes('77,00')")
            await photo('publication-changed');report['publication_changed_fresh']=True
            with fixture.factory() as connection:
                with connection.cursor() as cur:cur.execute('DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s',(cfg['user_id'],'executive'))
                connection.commit()
            await click('document.querySelector(".st-key-executive_quality_link a")')
            await wait("!!document.querySelector('input[type=password]')");await idle()
            assert not await c.evaluate("!!document.querySelector('.bmt-kpi')")
            report['role_revocation']=True
            with fixture.factory() as connection:
                with connection.cursor() as cur:cur.execute('INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)',(cfg['user_id'],'executive'))
                connection.commit()
        (output/'browser-checks.json').write_text(json.dumps(report,indent=2));print('Interaction browser checks finished: '+phase,flush=True)


if __name__=='__main__':driver.check=check;driver.main()
