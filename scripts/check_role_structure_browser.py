"""Actual app.py before/after structural refactor, normal synthetic login."""
import asyncio
import base64
import json
import os
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/screenshots/role-structure'
SECRET=ROOT/'tests/.role-refactor-secret.json'
CAPTURE_AUDIT=None

async def check(ws_url,url,output,check_feedback=False):
    phase=os.getenv('BI_BMT_STRUCTURE_PHASE','before')
    secret=json.loads(SECRET.read_text())
    report={'phase':phase,'pages':[],'checks':{}}
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        a=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=a['sessionId']
        await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.04)
            await photo('failure');raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(r))')
            await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def button(key):
            await click('.st-key-'+key+' button');await asyncio.sleep(.12);await idle()
        async def size(w,h,dpr):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def login(executive=False):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for selector,key in [('input[aria-label=Username]','executive_username' if executive else 'username'),('input[type=password]','executive_password' if executive else 'password')]:
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=secret[key])
            await click('[data-testid=stFormSubmitButton] button')
            await wait("!!document.querySelector('.st-key-executive_sidebar')" if executive else "!!document.querySelector('.st-key-admin_validate button')")
            await idle();await c.evaluate('document.fonts.ready')
        async def capture(name,expected=None):
            await idle();await wait("!!document.querySelector('h1')")
            if expected:await wait('!!document.querySelector('+json.dumps(expected)+')')
            assert await c.evaluate("document.querySelectorAll('[data-testid=stException]').length===0")
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                    await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0")
                await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0);document.activeElement.blur()")
                await c.evaluate("Promise.all([...document.images].map(e=>e.decode().catch(()=>{})))")
                geometry=await c.evaluate("""(()=>{let h=document.querySelector('h1'),s=document.querySelector('[data-testid=stSidebar]'),m=document.querySelector('[data-testid=stMain]'),logo=document.querySelector('.adm-brand img,.bmt-brand img');return {url:location.pathname,width:innerWidth,height:innerHeight,dpr:devicePixelRatio,title:h.textContent,font:getComputedStyle(h).fontFamily,size:getComputedStyle(h).fontSize,sidebarX:s.getBoundingClientRect().x,sidebarWidth:s.getBoundingClientRect().width,mainX:m.getBoundingClientRect().x,logoWidth:logo.getBoundingClientRect().width,overflow:m.scrollWidth>m.clientWidth+1,links:[...s.querySelectorAll('a[href]')].map(e=>new URL(e.href).pathname)}})()""")
                assert not geometry['overflow'] and geometry['sidebarX']==0 and geometry['logoWidth']==40
                report['pages'].append(dict(page=name,**geometry));await photo(f'{name}-{w}')
                if CAPTURE_AUDIT is not None:await CAPTURE_AUDIT(c,name,report,output)
        await size(1440,900,1);await c.call('Page.navigate',url=url);await login()
        if os.getenv('BI_BMT_STRUCTURE_ACTIONS_ONLY')=='1':
            checks=[]
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr);await click('.st-key-admin_nav_admin_history a')
                await wait("!!document.querySelector('.ah-table button[data-detail]')")
                await click('.ah-table button[data-detail]');await wait("!!document.querySelector('.st-key-ah_detail') && document.querySelector('.st-key-ah_detail').textContent.includes('Rekonsiliasi tersimpan')")
                await photo(f'admin-history-detail-{w}')
                await button('ah_close');await wait("!document.querySelector('.st-key-ah_detail')")
                await wait("!!document.querySelector('.st-key-ah_search input')")
                await c.evaluate("(()=>{let e=document.querySelector('.st-key-ah_search input');e.focus();e.select()})()")
                await c.call('Input.insertText',text='no-match-structural-test')
                for t in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=t,key='Enter',code='Enter',windowsVirtualKeyCode=13)
                await wait("!!document.querySelector('.ah-empty')")
                await button('ah_reset');await wait("!!document.querySelector('.ah-table button[data-detail]')")
                await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
                await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.adm-brand img').getBoundingClientRect().x>=0")
                checks.append(dict(width=w,dpr=dpr,detail=True,empty_search_reset=True,sidebar=True))
            (output/'actions.json').write_text(json.dumps(checks,indent=2))
            print('History detail/search/reset and sidebar verified at all three viewports.')
            return
        await capture('admin-upload-1','.st-key-admin_validate')
        await click('.st-key-admin_nav_admin_history a');await wait("!!document.querySelector('.ah-table')");await capture('admin-history','.ah-table')
        await button('admin_logout');await wait("!!document.querySelector('input[type=password]')")
        assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await photo('login-after-admin');await login(True)
        routes=[('home','.bmt-kpi'),('quality','.qp-npf-value'),('monitoring','.st-key-monitor_search'),('concentration','.cn-root'),('marketing','.mk-root'),('historical','.st-key-executive_historical'),('simulation','.st-key-executive_simulation'),('history_trends','.st-key-executive_history_trends'),('methodology','.st-key-methodology_tabs')]
        for key,selector in routes:
            await click('.st-key-executive_'+key+'_link a')
            # Header identifies the destination, while native script state alone can be stale.
            expected={'home':'Beranda','quality':'Kualitas Portofolio','monitoring':'Pemantauan & Prioritas','concentration':'Konsentrasi Portofolio','marketing':'Portofolio Marketing','historical':'Analisis Historis','simulation':'Simulasi Jadwal','history_trends':'Riwayat & Tren','methodology':'Model & Metodologi'}[key]
            await wait('document.querySelector("h1")?.textContent==='+json.dumps(expected))
            await capture(key)
        await click('.st-key-executive_home_link a');await wait("!!document.querySelector('.bmt-kpi')")
        stable="(()=>{let e=document.querySelector('.bmt-kpi-grid').cloneNode(true);e.querySelectorAll('[data-bmt-count] [aria-hidden=true]').forEach(n=>n.remove());return e.textContent})()"
        before=await c.evaluate(stable)
        await click('.st-key-executive_filters .react-aria-ComboBox button[aria-label=Open]');await wait("!!document.querySelector('[role=option]')")
        await c.evaluate("[...document.querySelectorAll('[role=option]')].find(e=>e.textContent.includes('Synthetic marketing')).click()")
        await asyncio.sleep(.2);await idle();await wait(stable+'!=='+json.dumps(before))
        await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.textContent.includes('Reset filter')).click()")
        await wait(stable+'==='+json.dumps(before));report['checks']['executive_filter_reset']=True
        await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await login()
        await click('.st-key-admin_nav_admin_upload a');await wait("!!document.querySelector('.st-key-admin_validate button')")
        for key,value in [('admin_report_name','Refactor struktur — sintetis'),('admin_scope','Cakupan sintetis untuk regresi struktur.')]:
            await c.evaluate('document.querySelector('+json.dumps('.st-key-'+key+' input, .st-key-'+key+' textarea')+').focus()');await c.call('Input.insertText',text=value)
            for t in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=t,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='input[type=file]')
        await c.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(BASE/'fixtures/Pembiayaan_Aktif_Sintetis.xlsx')])
        await wait("!document.querySelector('.st-key-admin_validate button').disabled")
        await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_warning_ack input')")
        await capture('admin-upload-2','.st-key-admin_checks')
        await click('.st-key-admin_warning_ack input');await asyncio.sleep(.15);await idle()
        await button('admin_load');await wait("!!document.querySelector('.st-key-admin_preview button')")
        await button('admin_preview');await wait("!!document.querySelector('.st-key-admin_publish button')")
        await capture('admin-upload-3','.st-key-admin_publish_impact')
        if phase=='after':
            await click('.st-key-admin_publish_ack input');await asyncio.sleep(.15);await idle();await button('admin_publish')
            await wait("[...document.querySelectorAll('[data-testid=stAlert]')].some(e=>e.textContent.includes('Menjadi sumber aktif dashboard'))")
            report['checks']['synthetic_publication_success']=True
        report['checks']['normal_login_logout_and_all_routes']=True
        if phase=='after':
            original=json.loads((BASE/'before/browser.json').read_text())
            comparable=('page','url','width','height','dpr','title','font','size','sidebarX','sidebarWidth','mainX','logoWidth','overflow','links')
            assert [{k:p[k] for k in comparable} for p in report['pages']]==[{k:p[k] for k in comparable} for p in original['pages']],'Geometry/URL regression'
            report['checks']['before_after_geometry_and_urls_identical']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Role-structure '+phase+' actual-app routes, views and workflow verified.')

if __name__=='__main__':driver.check=check;driver.main()
