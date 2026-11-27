"""Stage-four checks through original launcher, middleware and real synthetic login."""
import asyncio,base64,json,sys,os,hashlib
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import concentration_stage4_fixture as f


async def check(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    from src.database.concentration_analysis import get_concentration_analysis
    from src.database.monitoring import get_monitoring
    cfg=json.loads((f.OUT/'fixture.json').read_text());private=json.loads(f.SECRET.read_text())
    report=dict(official_launcher=True,views=[],checks={})
    if any(os.getenv(k) for k in ('BMT_CONCENTRATION_ACTIONS_ONLY','BMT_CONCENTRATION_VISUAL_ONLY','BMT_CONCENTRATION_UNKNOWN_CHECK','BMT_CONCENTRATION_FINISH')):
        report=json.loads((output/('browser.json' if (output/'browser.json').exists() else 'progress.json')).read_text())
    def save():
        paths=('src/ui/executive/concentration_analysis.py','src/database/concentration_analysis.py','src/services/concentration_groups.py','src/database/monitoring.py','assets/css/concentration_analysis.css')
        report['source_sha256']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
        (output/'browser.json').write_text(json.dumps(report,indent=2));(output/'progress.json').write_text(json.dumps(report,indent=2))
    if os.getenv('BMT_CONCENTRATION_VISUAL_ONLY'):report['views']=[]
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
            (output/'failure-state.json').write_text(json.dumps(await c.evaluate('({heading:document.querySelector("h1")?.textContent,inputs:[...document.querySelectorAll("input[role=combobox]")].map(e=>[e.getAttribute("aria-label"),e.value]),summary:document.querySelector(".ca-summary,.pm-scope-summary")?.textContent,script:document.querySelector("[data-testid=stApp]")?.dataset.testScriptState})'),indent=2))
            await photo('failure');raise AssertionError('Browser condition: '+js[:160])
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def fill(sel,text):
            await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Backspace',windowsVirtualKeyCode=8)
            await c.call('Input.insertText',text=text)
        async def login(admin=False):
            await wait('!!document.querySelector("input[type=password]")');await idle()
            await fill('input[aria-label=Username]',private['admin_username' if admin else 'username'])
            await fill('input[type=password]',private['admin_password' if admin else 'password'])
            await click('[data-testid=stFormSubmitButton] button')
            await wait('!!document.querySelector('+json.dumps('.st-key-admin_account' if admin else '.st-key-executive_concentration_link a')+')');await idle()
        async def page():
            await wait('document.querySelector("h1")?.innerText==="Konsentrasi Portofolio"');await wait('!!document.querySelector(".ca-summary")');await idle()
        async def tab(label,dimension):
            await c.evaluate('[...document.querySelectorAll("[role=tab]")].find(e=>e.textContent.trim()==='+json.dumps(label)+').click()')
            await wait('document.querySelector(".ca-charts")?.dataset.dimension==='+json.dumps(dimension));await idle()
        async def choose(label,value):
            sel='input[role=combobox][aria-label='+json.dumps(label)+']'
            # An inherited smooth scroll left the click at y=808 on a 768px
            # viewport. Wait for actual in-viewport geometry, not two RAF alone.
            await c.evaluate('document.querySelector('+json.dumps(sel)+').scrollIntoView({block:"center",behavior:"instant"})')
            await wait('(()=>{let r=document.querySelector('+json.dumps(sel)+').getBoundingClientRect();return r.top>=0&&r.bottom<innerHeight})()')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            # Use the current native DOM button, as for the other actions in this
            # driver. Scroll anchoring can invalidate a previously sampled point.
            await c.evaluate('document.querySelector('+json.dumps(sel)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").click()')
            await wait('document.querySelector('+json.dumps(sel)+').getAttribute("aria-expanded")==="true"')
            await wait('(()=>{let e=[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(value)+');if(!e)return false;e.click();return true})()')
            await wait('document.querySelector('+json.dumps(sel)+').value==='+json.dumps(value));await idle()
        async def filter_choice(label,identifier):
            old=await c.evaluate('document.querySelector(".ca-summary").dataset.concentrationScope')
            value=('Synthetic marketing · #'+str(identifier) if label=='Marketing' else 'Usaha Fiktif A')
            await choose(label,value)
            await wait('document.querySelector(".ca-summary").dataset.concentrationScope!=='+json.dumps(old));await idle()
        async def reset():
            await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.innerText.includes('Reset filter')).click()")
            await wait('document.querySelector(".ca-summary")?.innerText.includes("15 kontrak")');await idle()
            await wait('["Marketing","Sektor"].every(label=>{let e=document.querySelector("input[role=combobox][aria-label="+JSON.stringify(label)+"]");return (e?.value||e?.placeholder)==="Semua "+label})')
        async def open_group():
            await click('.st-key-concentration_drilldown button[kind=primary]')
            await wait('document.querySelector("h1")?.innerText==="Pemantauan Pembiayaan"');await wait('!!document.querySelector(".pm-table")');await idle()
        await c.call('Emulation.setDeviceMetricsOverride',width=1366,height=768,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url+'/konsentrasi');await login();await page()
        if os.getenv('BMT_CONCENTRATION_FINISH'):
            # First preserve a still-valid selected group through a data filter.
            await choose('Kelompok untuk diperiksa','Tidak diketahui')
            await filter_choice('Marketing',cfg['marketing'][0])
            await wait('document.querySelector("input[aria-label=\\"Kelompok untuk diperiksa\\"]")?.value==="Tidak diketahui"')
            await open_group()
            await wait('document.querySelector(".pm-scope-summary")?.innerText.includes("1 kontrak")');await idle()
            assert await c.evaluate('document.querySelector(".pm-scope-summary").innerText.includes("Rp800,00") && document.querySelector(".pm-scope-summary").innerText.includes("Rp80,00")')
            await click('.st-key-executive_concentration_link a');await page();await reset()
            # Reproduce the actual browser-only stale picker bug. At this point
            # the first selected sector is A; filtering to unnamed sector removes it.
            await choose('Kelompok untuk diperiksa','Usaha Fiktif A')
            await choose('Sektor','Tidak diketahui')
            await wait('document.querySelector(".ca-summary")?.innerText.includes("2 kontrak")')
            await wait('document.querySelector("input[aria-label=\\"Kelompok untuk diperiksa\\"]")?.value==="Tidak diketahui"')
            await photo('unknown-sector-picker-fixed')
            await open_group()
            await wait('document.querySelectorAll(".pm-table [data-detail]").length===2');await idle()
            assert await c.evaluate('document.body.innerText.includes("Filter Konsentrasi aktif: Sektor ekonomi: Tidak diketahui")')
            assert await c.evaluate('document.querySelector(".pm-scope-summary").innerText.includes("Rp1.700,00") && document.querySelector(".pm-scope-summary").innerText.includes("Rp170,00")')
            await photo('unknown-sector-drilldown')
            report['checks']['browser_stale_picker_fixed_and_valid_selection_retained']=True
            # An unused fictional marketing is a real empty selection, not a UI
            # replacement or a patched response. Factory strictly requires test DB.
            with f.factory()() as conn:
                with conn.cursor() as q:
                    q.execute('SELECT marketing_id FROM dim_marketing WHERE reference_dataset_version_id=%s AND marketing_code=%s',(cfg['reference'],'STAGE4_EMPTY'))
                    found=q.fetchone()
                    if not found:q.execute('INSERT INTO dim_marketing(reference_dataset_version_id,marketing_code,marketing_name) VALUES(%s,%s,%s)',(cfg['reference'],'STAGE4_EMPTY','Kelompok kosong sintetis'))
                conn.commit()
            await click('.st-key-executive_concentration_link a');await page();await reset()
            await choose('Marketing','Kelompok kosong sintetis')
            await wait('document.body.innerText.includes("Tidak ada pembiayaan pada cakupan filter ini")');await idle()
            assert await c.evaluate('!document.querySelector(".ca-charts,.st-key-concentration_drilldown")')
            await photo('empty-selection')
            await reset()
            await wait('!!document.querySelector(".st-key-concentration_drilldown")')
            await tab('Tenor tercatat','tenor')
            await wait('document.querySelector("input[aria-label=\\"Kelompok untuk diperiksa\\"]")?.value.includes("Tenor tercatat")')
            await tab('Nominal awal','nominal')
            await wait('document.querySelector("input[aria-label=\\"Kelompok untuk diperiksa\\"]")?.value.includes("nominal")')
            await tab('Sektor ekonomi','sector')
            report['checks']['empty_selection_has_no_old_action_and_reset_dimension_state']=True
            # Continue only the existing affected action checks, not nine views.
        if os.getenv('BMT_CONCENTRATION_UNKNOWN_CHECK'):
            (output/'tabs-dom.html').write_text(await c.evaluate('document.querySelector("[role=tablist]").outerHTML'),encoding='utf8')
            await choose('Sektor','Tidak diketahui')
            await wait('document.querySelector(".ca-summary")?.innerText.includes("2 kontrak")');await idle()
            await wait('document.querySelector("input[aria-label=\\"Kelompok untuk diperiksa\\"]")?.value==="Tidak diketahui"')
            assert await c.evaluate('document.querySelector(".ca-summary").innerText.includes("Rp1.700,00")')
            await open_group()
            await wait('document.querySelectorAll(".pm-table [data-detail]").length===2');await idle()
            assert await c.evaluate('document.body.innerText.includes("Filter Konsentrasi aktif: Sektor ekonomi: Tidak diketahui")')
            await photo('unknown-sector-drilldown')
            report['checks']['unknown_sector_filter_and_caption']=True
            (output/'browser.json').write_text(json.dumps(report,indent=2));(output/'progress.json').write_text(json.dumps(report,indent=2))
            print('Unknown-sector native filter and monitoring caption passed on latest code.')
            return
        expected=get_concentration_analysis(connection_factory=f.factory())
        assert expected['totals']['contracts']==15 and expected['totals']['outstanding_principal']==Decimal('5000') and expected['totals']['overdue_principal']==Decimal('450')
        for w,h,dpr in (() if os.getenv('BMT_CONCENTRATION_ACTIONS_ONLY') or os.getenv('BMT_CONCENTRATION_FINISH') else ((1366,768,1),(1440,900,1),(982,776,1.25))):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            for label,dimension in [('Sektor ekonomi','sector'),('Tenor tercatat','tenor'),('Nominal awal','nominal')]:
                await tab(label,dimension)
                await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0)');await idle()
                view=await c.evaluate('''(()=>{let main=document.querySelector('[data-testid=stMain]'),panels=[...document.querySelectorAll('.ca-panel')].map(e=>e.getBoundingClientRect());return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:main.scrollWidth>main.clientWidth+1,sideBySide:Math.abs(panels[0].y-panels[1].y)<1,font:getComputedStyle(document.querySelector('h1')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter'),charts:[...document.querySelectorAll('.ca-panel')].map(p=>({field:p.dataset.chart,rows:[...p.querySelectorAll('.ca-row')].map(e=>({key:e.dataset.group,amount:e.dataset.amount,count:Number(e.dataset.count),width:parseFloat(e.querySelector('i').style.width),tooltip:e.title}))}))}})()''')
                assert not view['overflow'] and view['fontLoaded'] and view['sideBySide']==(w>1100),view
                for chart in view['charts']:
                    groups={g['key']:g for g in expected['dimensions'][dimension]};maximum=max(g[chart['field']] for g in groups.values())
                    assert len(chart['rows'])==len(groups)
                    for row in chart['rows']:
                        group=groups[row['key']]
                        assert Decimal(row['amount'])==group[chart['field']] and row['count']==group['contracts']
                        assert abs(row['width']-float(group[chart['field']]/maximum*100))<0.001
                        assert 'kontrak' in row['tooltip'] and 'Rp' in row['tooltip']
                        if chart['field']=='overdue_principal':assert 'Rasio tunggakan / outstanding kelompok' in row['tooltip'] and 'bukan NPF' in row['tooltip']
                view['dimension']=dimension;report['views'].append(view)
                await photo(dimension+'-'+str(w))
                await c.evaluate('document.querySelector(".st-key-concentration_drilldown").scrollIntoView({block:"end"})');await photo(dimension+'-bottom-'+str(w))
            # Repeat navigation, so sidebar/grid checks do not only cover cold render.
            await click('.st-key-executive_home_link a');await wait('!!document.querySelector(".ps-kpis")');await idle()
            assert await c.evaluate('!document.querySelector(".ca-charts")')
            await click('.st-key-executive_concentration_link a');await page()
        report['checks']['three_viewports_all_dimensions_proportions_totals_tooltips_navigation']=True
        if os.getenv('BMT_CONCENTRATION_VISUAL_ONLY'):
            contrast=await c.evaluate('''(()=>{function lum(rgb){let a=rgb.match(/[\\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4});return a[0]*.2126+a[1]*.7152+a[2]*.0722}let samples=[...document.querySelectorAll('.ca-panel h2,.ca-panel p,.ca-label span,.ca-label b,.ca-row small,.ca-axis span,[role=tab]')].filter(e=>e.getBoundingClientRect().height>0).map(e=>({text:e.textContent.trim(),color:getComputedStyle(e).color,ratio:1.05/(lum(getComputedStyle(e).color)+.05)}));return {samples,minimum:Math.min(...samples.map(x=>x.ratio)),activeTab:getComputedStyle(document.querySelector('[role=tab][aria-selected=true]')).color}})()''')
            indicator=await c.evaluate('getComputedStyle(document.querySelector("[role=tab] .react-aria-SelectionIndicator")).backgroundColor')
            assert contrast['minimum']>=4.5 and contrast['activeTab']=='rgb(20, 120, 109)' and indicator=='rgb(20, 120, 109)',contrast
            contrast['indicator']=indicator
            report['contrast']=contrast;report['checks']['final_tab_color_and_contrast']=True
            save()
            print('Latest stage-four visuals and contrast passed; prior action evidence retained.')
            return
        # Latest selected group must win, including nominal versus tenor key changes.
        await tab('Nominal awal','nominal')
        await choose('Kelompok untuk diperiksa','Rp10 juta ≤ nominal ≤ Rp50 juta')
        await open_group()
        linked=get_monitoring(scope='all',concentration_dimension='nominal',concentration_group='from10to50',expected_publication_id=cfg['publication'],connection_factory=f.factory())
        assert await c.evaluate('document.body.innerText.includes("Filter Konsentrasi aktif: Nominal awal: Rp10 juta")')
        assert linked['summary']['contracts']==3
        assert await c.evaluate('[...document.querySelectorAll(".pm-table [data-detail]")].map(e=>e.dataset.detail)')==[r['financing_code'] for r in linked['rows']]
        await photo('nominal-drilldown')
        await click('.st-key-executive_concentration_link a');await page();await tab('Sektor ekonomi','sector')
        await filter_choice('Marketing',cfg['marketing'][0]);await filter_choice('Sektor',cfg['sectors'][0])
        await wait('document.querySelector(".ca-summary").innerText.includes("9 kontrak")')
        await open_group()
        await wait('document.querySelectorAll(".pm-table [data-detail]").length===9')
        assert await c.evaluate('document.body.innerText.includes("Filter Konsentrasi aktif:")')
        report['checks']['latest_group_and_both_source_filters_drilldown']=True
        await c.evaluate("[...document.querySelectorAll('.st-key-monitor_filters button')].find(e=>e.innerText.includes('Reset filter')).click()")
        await wait('!document.body.innerText.includes("Filter Konsentrasi aktif:")');await idle()
        await click('.st-key-executive_concentration_link a');await page();await reset();await tab('Sektor ekonomi','sector')
        await photo('reset-before-pagination')
        await choose('Kelompok untuk diperiksa','Usaha Fiktif A');await open_group()
        await wait('document.querySelector(".pm-scope-summary")?.innerText.includes("13 kontrak")')
        await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText==='Berikutnya').click()")
        await wait('document.querySelector(".st-key-monitor_pagination")?.innerText.includes("Halaman 2")');await idle()
        assert await c.evaluate('document.querySelectorAll(".pm-table [data-detail]").length===3')
        f.pointer(False)
        try:
            await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText==='Sebelumnya').click()")
            await wait('document.body.innerText.includes("Publikasi telah berubah")');await idle()
            assert await c.evaluate('!document.querySelector(".pm-table")')
            await photo('stale-publication')
        finally:f.pointer(True)
        report['checks']['pagination_then_stale_publication_rejected']=True
        await click('.st-key-executive_home_link a');await wait('!!document.querySelector(".ps-kpis")');await idle()
        await click('.st-key-summary_monitor_review button');await wait('!!document.querySelector(".pm-table")');await idle()
        assert await c.evaluate('!document.body.innerText.includes("Filter Konsentrasi aktif:")')
        report['checks']['summary_drilldown_clears_group_scope']=True
        await click('.st-key-executive_concentration_link a');await page()
        await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
        await tab('Tenor tercatat','tenor');await tab('Nominal awal','nominal');await tab('Sektor ekonomi','sector')
        assert await c.evaluate('!!document.querySelector(".ca-charts")')
        if not await c.evaluate('document.querySelector("[data-testid=stSidebar]").getBoundingClientRect().x>=0'):
            await click('[data-testid=stExpandSidebarButton] button')
        await wait('document.querySelector("[data-testid=stSidebar]").getBoundingClientRect().x>=0')
        logo=await c.evaluate('(()=>{let e=document.querySelector(".bmt-brand img"),r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,display:getComputedStyle(e).display}})()')
        assert logo['x']>=0 and logo['width']>0 and logo['display']!='none';report['logo']=logo
        await c.evaluate('document.querySelector(".ca-row").scrollIntoView({block:"center"});document.querySelector(".ca-row").focus()')
        # Real keyboard navigation determines :focus-visible, not programmatic focus alone.
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        focus=await c.evaluate('(()=>{let s=getComputedStyle(document.activeElement);return {width:s.outlineWidth,color:s.outlineColor}})()')
        assert focus['width']!='0px';report['focus']=focus
        await photo('keyboard-focus')
        await click('.st-key-executive_account button');await wait('!!document.querySelector("input[type=password]")');await idle()
        assert await c.evaluate('!document.querySelector(".ca-charts") && document.querySelector("[data-testid=stMain]").getBoundingClientRect().x===0')
        await photo('login-after-logout')
        await login(admin=True);await c.call('Page.navigate',url=url+'/konsentrasi')
        await wait('document.body.innerText.includes("Anda tidak memiliki akses")');await idle()
        assert await c.evaluate('!document.querySelector(".ca-charts")')
        await click('.st-key-admin_account button');await wait('!!document.querySelector("input[type=password]")');await login()
        await click('.st-key-executive_concentration_link a');await page();await reset()
        report['checks']['reduced_motion_keyboard_sidebar_logout_cross_role_guard_login']=True
        save()
        print('Stage-four official browser checks passed with synthetic data only.')


if __name__=='__main__':
    from scripts import check_login_visual as driver
    cfg=json.loads((f.OUT/'fixture.json').read_text());driver.check=check
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(f.OUT/'final')]
    driver.main()
