"""Real launcher/login checks. Writes only the explicitly prepared synthetic DB."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import portfolio_summary_fixture as fixture
OUT=fixture.OUT


async def browser(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    from src.database.active_kpis import get_active_kpis
    cfg=json.loads((OUT/'fixture.json').read_text())
    secret=json.loads(fixture.SECRET.read_text())
    report={'views':[],'checks':{}}
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(js):
            for _ in range(800):
                if await c.evaluate(js):return
                await asyncio.sleep(.035)
            await photo('failure');raise AssertionError('Unmet condition: '+js[:200])
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center",behavior:"instant"})')
            await c.evaluate('new Promise(resolve=>requestAnimationFrame(resolve))')
            rect=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(selector)+').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for event in ('mousePressed','mouseReleased'):
                await c.call('Input.dispatchMouseEvent',type=event,button='left',clickCount=1,**rect)
        async def fill(selector,value):
            await click(selector)
            for event in ('keyDown','keyUp'):
                await c.call('Input.dispatchKeyEvent',type=event,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            await c.call('Input.insertText',text=value)
        async def login(admin=False):
            await wait('!!document.querySelector("input[type=password]")');await idle()
            for selector,key in (('input[aria-label=Username]','admin_username' if admin else 'username'),('input[type=password]','admin_password' if admin else 'password')):
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                for event in ('keyDown','keyUp'):
                    await c.call('Input.dispatchKeyEvent',type=event,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
                await c.call('Input.insertText',text=secret[key])
                assert await c.evaluate('document.querySelector('+json.dumps(selector)+').value==='+json.dumps(secret[key])),'Synthetic form fill did not match'
            await c.evaluate('document.querySelector("[data-testid=stFormSubmitButton] button").click()')
            await wait('!document.querySelector("input[type=password]")');await idle()
        async def home():
            await wait('document.querySelector("h1")?.innerText==="Ringkasan Portofolio"');await idle()
            await wait('!!document.querySelector(".ps-kpis")')
        async def final_numbers():
            await wait("[...document.querySelectorAll('.ps-kpis [data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]')?.textContent===e.dataset.bmtFinal)")
        async def top():await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo({top:0,behavior:"instant"})')
        async def select(label,value):
            selector='input[role=combobox][aria-label='+json.dumps(label)+']'
            await c.evaluate('document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").click()')
            await wait('!!document.querySelector("[role=option]")')
            await c.evaluate('(()=>{let e=[...document.querySelectorAll("[role=option]")].find(e=>e.innerText==='+json.dumps(value)+');if(!e)throw Error("option");e.click()})()')
            await idle()
        async def verify_values(marketing=None,sector=None):
            expected=get_active_kpis(connection_factory=fixture.factory(),include_context=True,marketing_id=marketing,sector_id=sector)
            await wait('document.querySelectorAll(".ps-chart").length===2')
            await wait('document.querySelector(".ps-chart .ps-bar-row")?.dataset.value==='+json.dumps(str(expected['composition'][0]['contracts'])))
            await idle();await final_numbers()
            actual=await c.evaluate("[...document.querySelectorAll('.ps-chart')].map(e=>[...e.querySelectorAll('.ps-bar-row')].map(r=>({code:r.dataset.category,value:r.dataset.value,title:r.title,width:parseFloat(r.querySelector('.bmt-track>div')?.style.width||0)})))")
            rows=[r for r in expected['composition'] if r['code']!='UNKNOWN' or r['contracts']]
            for i,(field,share) in enumerate((('contracts','contract_share_percent'),('outstanding_principal','outstanding_share_percent'))):
                assert [(r['code'],r['value']) for r in actual[i]]==[(r['code'],str(r[field])) for r in rows]
                for rendered,row in zip(actual[i],rows):
                    assert abs(rendered['width']-float(row[share] or 0))<.0001, (rendered['code'],rendered['width'],str(row[share]))
                    assert 'dalam filter yang sama' in rendered['title']
            return expected
        await c.call('Emulation.setDeviceMetricsOverride',width=1366,height=768,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url+'/kualitas-portofolio')
        await login();await home();await verify_values()
        assert await c.evaluate("!document.body.innerText.includes('Page not found')")
        if os.getenv('BI_BMT_SUMMARY_FINISH_ONLY')=='1':
            # Resume the state/alias checks without repeating completed scenarios.
            report={'views':[],'checks':{},'date':'2026-11-14','official_launcher':True}
            await select('Marketing','Marketing Sintetis A')
            await select('Sektor','Sektor Sintetis A')
            selected=await verify_values(cfg['marketing'][0],cfg['sectors'][0])
            assert selected['kpis']['active_contracts']==2
            assert str(selected['kpis']['outstanding_principal'])=='140000000.00'
            # Real native page links exercise widget cleanup across pages.
            await c.evaluate('document.querySelector(".st-key-executive_methodology_link a").click()')
            await wait('!!document.querySelector(".st-key-methodology_links")');await idle()
            assert await c.evaluate('!document.querySelector(".st-key-portfolio_summary")')
            await c.evaluate('document.querySelector(".st-key-methodology_links a").click()')
            await home();await verify_values(cfg['marketing'][0],cfg['sectors'][0])
            report['checks']['native_return_preserves_dimensions']=True
            for kind in ('arrears','npf','review'):
                await click('.st-key-summary_monitor_'+kind+' button')
                await wait('!!document.querySelector(".pm-table")');await idle()
                values=await c.evaluate("Object.fromEntries([...document.querySelectorAll('input[role=combobox]')].map(e=>[e.getAttribute('aria-label'),e.value||e.placeholder]))")
                assert values['Marketing']=='Marketing Sintetis A' and values['Sektor']=='Sektor Sintetis A'
                assert values['Kolektibilitas']=={'arrears':'Lancar','npf':'Kolektibilitas KL/D/M','review':'Semua Kolektibilitas'}[kind],(kind,values)
                assert values['Tunggakan Pokok']==('Memiliki tunggakan pokok' if kind=='arrears' else 'Semua'),(kind,values)
                expected_count=0 if kind=='arrears' else 1
                assert await c.evaluate(f"document.querySelector('.pm-scope-summary strong').innerText==='{expected_count} kontrak'")
                await c.evaluate('document.querySelector(".st-key-executive_home_link a").click()')
                await home()
            await click('.st-key-executive_filters button[kind=secondary]');await verify_values()
            report['checks']['reset_and_no_hidden_drilldown_filters']=True
            # An old rendered scope must not quietly read a newly published version.
            fixture.scenario('normal')
            await click('.st-key-summary_monitor_review button')
            await wait('document.body.innerText.includes("Publikasi telah berubah")');await idle()
            assert await c.evaluate('!document.querySelector(".pm-table")')
            await c.evaluate("[...document.querySelectorAll('[data-testid=stPageLink] a')].find(e=>e.innerText.includes('Kembali ke Ringkasan Portofolio')).click()")
            await home();await verify_values()
            report['checks']['changed_publication_rejects_old_drilldown']=True
            for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
                await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
                await top();await final_numbers()
                view=await c.evaluate("""(()=>{let r=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,w:b.width,h:b.height}},q=s=>document.querySelector(s),logo=q('.bmt-brand img'),b=logo.getBoundingClientRect();return {
                    width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:q('[data-testid=stMain]').scrollWidth>q('[data-testid=stMain]').clientWidth+1,
                    charts:[...document.querySelectorAll('.ps-chart')].map(r),fontLoaded:document.fonts.check('12px BmtExecutiveInter'),
                    logoVisible:document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===logo,
                    menus:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length}})()""")
                assert not view['overflow'] and view['logoVisible'] and view['fontLoaded'] and view['menus']==8,view
                assert (abs(view['charts'][0]['y']-view['charts'][1]['y'])<1)==(w>1000),view
                await c.evaluate('document.querySelector(".ps-bar-row").focus()')
                for event in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=event,key='Tab',windowsVirtualKeyCode=9)
                assert await c.evaluate("getComputedStyle(document.activeElement).outlineColor==='rgb(15, 118, 110)'")
                await top();await photo('finish-summary-'+str(w));report['views'].append(view)
            await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
            await c.evaluate('document.querySelector(\'button[aria-label="Collapse sidebar"]\').click()')
            await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await c.evaluate('document.querySelector(\'button[aria-label="Expand sidebar"]\').click()')
            await wait('document.querySelector(".bmt-brand img").getBoundingClientRect().x>=0')
            height=int(await c.evaluate('document.querySelector("[data-testid=stMain]").scrollHeight'))+20
            await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=height,deviceScaleFactor=1,mobile=False)
            await top();await photo('finish-summary-full-1440')
            await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
            await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
            await wait('window.BMTMotion?.inspect().reduced===true')
            await c.call('Page.navigate',url=url+'/kualitas-portofolio');await home();await verify_values()
            report['checks']['sidebar_refresh_alias_reduced_motion']=True
            await c.evaluate('document.querySelector(".st-key-executive_account button").click()')
            await wait('!!document.querySelector("input[type=password]")');await idle()
            assert await c.evaluate("!document.querySelector('.st-key-portfolio_summary') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await photo('finish-logout')
            await login(admin=True)
            await c.call('Page.navigate',url=url+'/kualitas-portofolio')
            await wait('document.body.innerText.includes("Anda tidak memiliki akses")');await idle()
            assert await c.evaluate('!document.querySelector(".ps-kpis")')
            await c.evaluate('document.querySelector(".st-key-admin_account button").click()')
            await wait('!!document.querySelector("input[type=password]")');await idle()
            await login();await home()
            assert await c.evaluate('!document.querySelector(".st-key-admin_sidebar")')
            report['checks']['executive_admin_executive_logout_isolated']=True
            (output/'finish-browser.json').write_text(json.dumps(report,indent=2))
            print('Remaining real-browser state/alias/logout and final viewport checks passed.')
            return
        if os.getenv('BI_BMT_SUMMARY_ACCESS_ONLY')=='1':
            report=json.loads((output/'browser-progress.json').read_text())
            await c.evaluate('document.querySelector(".st-key-executive_account button").click()')
            await wait('!!document.querySelector("input[type=password]")');await idle()
            await login(admin=True)
            await c.call('Page.navigate',url=url+'/kualitas-portofolio')
            await wait('document.body.innerText.includes("Anda tidak memiliki akses")');await idle()
            assert await c.evaluate('!document.querySelector(".ps-kpis")')
            report['checks']['admin_denied_and_logout_isolation']=True
            (output/'browser.json').write_text(json.dumps(report,indent=2))
            print('Remaining cross-role browser check passed with native form submission.')
            return
        report['checks']['anonymous_legacy_url_login']=True
        for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await top();await final_numbers()
            geometry=await c.evaluate("""(()=>{let r=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,w:b.width,h:b.height,right:b.right}},sb=document.querySelector('[data-testid=stSidebar]');return {
                viewport:{w:innerWidth,h:innerHeight,dpr:devicePixelRatio},overflow:document.documentElement.scrollWidth>innerWidth,
                charts:[...document.querySelectorAll('.ps-chart')].map(r),kpis:[...document.querySelectorAll('.ps-kpi')].map(r),
                font:getComputedStyle(document.querySelector('h1')).fontFamily,sidebar:r(sb),collapsed:sb.dataset.collapsed,
                logo:r(document.querySelector('.bmt-brand img')),menus:[...document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink] a')].map(e=>e.innerText),
                noTable:!document.querySelector('.st-key-portfolio_summary table'),noDonut:!document.querySelector('.ps-composition svg')}})()""")
            (output/'geometry-progress.json').write_text(json.dumps(geometry,indent=2))
            await photo('geometry-'+str(w))
            assert not geometry['overflow'] and geometry['noTable'] and geometry['noDonut'],geometry
            assert len(geometry['menus'])==8 and not any('Kualitas Portofolio' in e for e in geometry['menus'])
            if w>1000:
                assert abs(geometry['charts'][0]['y']-geometry['charts'][1]['y'])<1
                assert geometry['logo']['x']>=0
            else:assert geometry['charts'][1]['y']>geometry['charts'][0]['y']
            # Focusable data labels expose exact values and denominators on keyboard focus.
            await c.evaluate('document.querySelector(".ps-bar-row").focus()')
            for event in ('keyDown','keyUp'):
                await c.call('Input.dispatchKeyEvent',type=event,key='Tab',windowsVirtualKeyCode=9)
            geometry['focus']=await c.evaluate('getComputedStyle(document.activeElement).outlineColor')
            assert geometry['focus']=='rgb(15, 118, 110)'
            await top();await photo('summary-'+str(w))
            await c.evaluate('document.querySelector(".st-key-summary_focus").scrollIntoView({block:"center",behavior:"instant"})')
            await photo('focus-'+str(w))
            report['views'].append(geometry)
            if w==982:
                collapsed=geometry['collapsed']=='true'
                control='button[aria-label="Expand sidebar"]' if collapsed else 'button[aria-label="Collapse sidebar"]'
                await c.evaluate('document.querySelector('+json.dumps(control)+').click()')
                await wait('document.querySelector("[data-testid=stSidebar]").dataset.collapsed==='+json.dumps('false' if collapsed else 'true'))
                if collapsed:
                    await wait('document.querySelector(".bmt-brand img").getBoundingClientRect().x>=0')
                    await photo('sidebar-982-open')
                    await c.evaluate('document.querySelector(\'button[aria-label="Collapse sidebar"]\').click()')
                await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await c.call('Page.navigate',url=url+'/kualitas-portofolio');await home()
            assert await c.evaluate("!location.pathname.includes('kualitas-portofolio')")
        report['checks']['legacy_alias_and_refresh']=True
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
            await c.evaluate('document.querySelector(\'button[aria-label="Expand sidebar"]\').click()')
            await wait('document.querySelector(".bmt-brand img").getBoundingClientRect().x>=0')
        await verify_values()
        assert await c.evaluate("document.querySelector('.st-key-summary_focus').innerText.includes('5 kontrak unik Perlu Ditinjau')")
        await select('Marketing','Marketing Sintetis A');await verify_values(cfg['marketing'][0])
        await select('Sektor','Sektor Sintetis A');await verify_values(cfg['marketing'][0],cfg['sectors'][0])
        for kind,contracts in (('arrears',0),('npf',1),('review',1)):
            await click('.st-key-summary_monitor_'+kind+' button')
            await wait('document.querySelector("h1")?.innerText==="Pemantauan Pembiayaan"');await idle()
            await wait('!!document.querySelector(".pm-table")')
            assert await c.evaluate('document.querySelector(".pm-scope-summary strong").innerText==='+json.dumps(str(contracts)+' kontrak'))
            values=await c.evaluate("Object.fromEntries([...document.querySelectorAll('input[role=combobox]')].map(e=>[e.getAttribute('aria-label'),e.value]))")
            assert values['Marketing']=='Marketing Sintetis A' and values['Sektor']=='Sektor Sintetis A'
            if kind=='arrears':assert values['Tunggakan Pokok']=='Memiliki tunggakan pokok' and values['Kolektibilitas']=='Lancar'
            if kind=='npf':assert values['Kolektibilitas']=='Kolektibilitas KL/D/M'
            await click('.st-key-executive_home_link a');await home()
        await click('.st-key-executive_filters button[kind=secondary]')
        await verify_values();report['checks']['filters_reset_and_three_scoped_drilldowns']=True
        full_height=int(await c.evaluate('document.querySelector("[data-testid=stMain]").scrollHeight'))+20
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=full_height,deviceScaleFactor=1,mobile=False)
        await top();await photo('summary-full-1440')
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        await click('.st-key-summary_source_detail summary');await wait('!!document.querySelector("[data-testid=stJson]")')
        await photo('source-detail');await click('.st-key-summary_source_detail summary')
        report['checks']['lazy_source_detail']=True
        for scenario,phrase in (('zero','total outstanding nol'),('unknown','NPF belum lengkap'),('empty','Tidak ada kontrak'),('no_publication','Belum ada publikasi aktif')):
            fixture.scenario(scenario)
            await c.call('Page.navigate',url=url+'/pimpinan');await home()
            await wait('document.querySelector("[data-testid=stMain]").innerText.includes('+json.dumps(phrase)+')')
            await idle();await final_numbers()
            if scenario!='no_publication':await verify_values()
            await top();await photo(scenario)
        fixture.scenario('normal')
        await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        await c.call('Page.navigate',url=url+'/pimpinan');await home();await verify_values()
        report['checks']['empty_zero_unknown_no_publication_reduced_motion']=True
        (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
        await c.evaluate('document.querySelector(".st-key-executive_account button").click()');await wait('!!document.querySelector("input[type=password]")');await idle()
        assert await c.evaluate("!document.querySelector('.st-key-portfolio_summary') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await photo('logout-login')
        await login(admin=True)
        await c.call('Page.navigate',url=url+'/kualitas-portofolio')
        await wait('document.body.innerText.includes("Anda tidak memiliki akses")');await idle()
        assert await c.evaluate('!document.querySelector(".ps-kpis")')
        report['checks']['admin_denied_and_logout_isolation']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Summary real-browser verification passed; synthetic accounts only.')


if __name__=='__main__':
    from scripts import check_login_visual as driver
    cfg=json.loads((OUT/'fixture.json').read_text())
    driver.check=browser
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(OUT/'final')]
    driver.main()
