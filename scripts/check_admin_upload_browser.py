"""Real login/upload/ETL/preview/publication on isolated fixture; desktop only."""
import asyncio
import base64
import json
import os
import sys
from pathlib import Path
import re
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/admin-upload'


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads((OUTPUT/'fixture.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
    secret=json.loads((ROOT/'tests/.admin-upload-secret.json').read_text())
    report={'synthetic_only':True,'viewports':[],'checks':{}}
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
        await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(expression):
            for _ in range(500):
                if await c.evaluate(expression):return
                await asyncio.sleep(.04)
            await photo('failure')
            # Only booleans / element types, never user/file/table values.
            print(await c.evaluate("({login:!!document.querySelector('input[type=password]'),stage:[...document.querySelectorAll('.adm-step')].findIndex(e=>e.classList.contains('active'))+1,errors:document.querySelectorAll('[data-testid=stException]').length})"))
            raise AssertionError('Expected admin workflow state unavailable')
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning'")
        async def size(w,h,dpr):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def click(selector):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def button(key):
            await wait('!!document.querySelector('+json.dumps('.st-key-'+key+' button')+') && !document.querySelector('+json.dumps('.st-key-'+key+' button')+').disabled')
            await click('.st-key-'+key+' button');await asyncio.sleep(.08);await idle()
        async def fill(selector,value):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.focus();e.select()})()')
            await c.call('Input.insertText',text=value)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
            await asyncio.sleep(.1);await idle()
        async def login(executive=False):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for selector,value in [('input[aria-label=Username]',secret['executive_username' if executive else 'username']),('input[type=password]',secret['executive_password' if executive else 'password'])]:
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=value)
            await click('[data-testid=stFormSubmitButton] button')
            await wait("!!document.querySelector('.st-key-executive_sidebar')" if executive else "!!document.querySelector('.st-key-admin_page')")
            await idle();await c.evaluate('document.fonts.ready')
            if not executive:
                await wait("!!document.querySelector('.st-key-admin_validate button') && !!document.querySelector('input[type=file]') && document.querySelectorAll('[data-testid=stDateInput] input').length===2")
        async def geometry(stage,w,h,dpr):
            await size(w,h,dpr)
            # Keep the official sidebar open for comparable reference captures.
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                await click('[data-testid=stExpandSidebarButton] button');await asyncio.sleep(.25)
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            data=await c.evaluate("""(()=>{let main=document.querySelector('[data-testid=stMain]');let h=document.querySelector('.bmt-page-header h1');let sidebar=document.querySelector('[data-testid=stSidebar]');let logo=document.querySelector('.adm-brand img');let nav=document.querySelector('.st-key-admin_nav_admin_upload');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio},main:main.getBoundingClientRect().toJSON(),sidebar:sidebar.getBoundingClientRect().toJSON(),logo:logo.getBoundingClientRect().toJSON(),menu:nav.getBoundingClientRect().toJSON(),font:getComputedStyle(h).fontFamily,titleSize:getComputedStyle(h).fontSize,overflow:main.scrollWidth>main.clientWidth+1,exceptions:document.querySelectorAll('[data-testid=stException]').length}})()""")
            assert not data['overflow'] and data['exceptions']==0
            assert data['logo']['x']>=0 and data['logo']['width']==40 and data['menu']['x']>=0
            document=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=document['root']['nodeId'],selector='.bmt-page-header h1')
            data['platformFonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
            assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in data['platformFonts'])
            data['stage']=stage;report['viewports'].append(data)
            await photo(f'stage-{stage}-{w}-viewport')
            full=await c.evaluate("Math.ceil(document.querySelector('.adm-footer').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+40)")
            await size(w,max(h,full),dpr)
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            await photo(f'stage-{stage}-{w}-full')
            await size(w,h,dpr)
        async def all_sizes(stage):
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:await geometry(stage,w,h,dpr)
        await size(1440,900,1);await c.call('Page.navigate',url=url);await login()
        if os.getenv('BI_BMT_ADMIN_INSPECT')=='2':
            await fill('.st-key-admin_report_name input','Pemeriksaan gaya sintetis')
            await fill('.st-key-admin_scope textarea','Cakupan uji gaya sintetis')
            doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='input[type=file]')
            await c.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(OUTPUT/'fixtures/Pembiayaan_Aktif_Sintetis.xlsx')])
            await wait("!document.querySelector('.st-key-admin_validate button').disabled")
            await button('admin_validate');await wait("!!document.querySelector('[role=tab]')")
            data=await c.evaluate("""({tabs:[...document.querySelectorAll('[role=tab]')].map(e=>({html:e.outerHTML,color:getComputedStyle(e).color,selected:e.getAttribute('aria-selected'),match:e.matches('.st-key-admin_checks button[role=tab][aria-selected=true]')})),caption:document.querySelector('[data-testid=stCaptionContainer]')?.outerHTML,highlight:[...document.querySelectorAll('[data-baseweb]')].map(e=>e.getAttribute('data-baseweb'))})""")
            (output/'tabs.json').write_text(json.dumps(data,indent=2));print(json.dumps(data));return
        if os.getenv('BI_BMT_ADMIN_INSPECT')=='1':
            await wait("!!document.querySelector('.st-key-admin_export_unknown input')")
            data=await c.evaluate("""(()=>{let e=document.querySelector('.st-key-admin_shell');let parents=[];while(e){let s=getComputedStyle(e);parents.push({tag:e.tagName,testid:e.dataset.testid,padding:s.padding,margin:s.margin,gutter:s.scrollbarGutter,width:s.width,box:s.boxSizing});e=e.parentElement}return {parents,checkbox:document.querySelector('.st-key-admin_export_unknown')?.innerHTML}})()""")
            (output/'shell.json').write_text(json.dumps(data,indent=2));print(json.dumps(data));return
        assert await c.evaluate("document.querySelector('.st-key-admin_validate button').disabled")
        assert await c.evaluate("[...document.querySelectorAll('[data-testid=stDateInput] input')].every(e=>!e.value)")
        await fill('.st-key-admin_report_name input','Pembiayaan Aktif — Pengujian Sintetis')
        await fill('.st-key-admin_scope textarea','Cakupan pengujian sintetis; bukan portofolio BMT.')
        document=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=document['root']['nodeId'],selector='input[type=file]')
        await c.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(OUTPUT/'fixtures/Pembiayaan_Aktif_Sintetis.xlsx')])
        await wait("!document.querySelector('.st-key-admin_validate button').disabled");await idle()
        if os.getenv('BI_BMT_ADMIN_EDGES_ONLY')=='1':
            await size(982,776,1.25)
            await click('button[aria-label="Collapse sidebar"]')
            await wait("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
            await asyncio.sleep(.25)
            closed=await c.evaluate("({mainX:document.querySelector('[data-testid=stMain]').getBoundingClientRect().x,openButtonVisible:(()=>{let e=document.querySelector('button[aria-label=\"Expand sidebar\"]'),r=e.getBoundingClientRect();return r.width>0&&r.x>=0&&r.right<=innerWidth})()})")
            if closed['mainX']!=0 or not closed['openButtonVisible']:
                (output/'sidebar-during-transition.json').write_text(json.dumps(closed))
                await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0 && (()=>{let e=document.querySelector('button[aria-label=\"Expand sidebar\"]'),r=e.getBoundingClientRect();return r.width>0&&r.x>=0&&r.right<=innerWidth})()")
                closed=await c.evaluate("({mainX:document.querySelector('[data-testid=stMain]').getBoundingClientRect().x,openButtonVisible:true})")
            assert closed['mainX']==0 and closed['openButtonVisible']
            await click('button[aria-label="Expand sidebar"]')
            await wait("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='false'")
            await asyncio.sleep(.25)
            opened=await c.evaluate("({logoX:document.querySelector('.adm-brand img').getBoundingClientRect().x,menuX:document.querySelector('.st-key-admin_nav_admin_upload a').getBoundingClientRect().x})")
            assert opened['logoX']>=0 and opened['menuX']>=0
            await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_load button')")
            await click('.st-key-admin_warning_ack input');await asyncio.sleep(.1);await idle()
            await button('admin_load');await wait("!!document.querySelector('.st-key-admin_preview button')")
            await button('admin_preview');await wait("!!document.querySelector('.st-key-admin_publish button')")
            await button('admin_change_report');await wait("!!document.querySelector('input[type=file]')")
            doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='input[type=file]')
            await c.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(OUTPUT/'fixtures/duplicate.xlsx')])
            await wait("document.querySelector('.st-key-admin_files').textContent.includes('duplicate.xlsx')")
            await idle()
            assert not await c.evaluate("!!document.querySelector('.st-key-admin_publish button')")
            await button('admin_validate');await wait("!!document.querySelector('.adm-status.blocking')")
            assert await c.evaluate("document.querySelector('.st-key-admin_load button').disabled")
            await photo('duplicate-blocked-982')
            result=dict(sidebar_closed=closed,sidebar_open=opened,file_change_invalidates_preview=True,duplicate_blocks_loading=True)
            (output/'edges.json').write_text(json.dumps(result,indent=2))
            print('Targeted browser edges passed: sidebar close/open, changed upload invalidates preview, duplicate source blocks loading. No publication executed.')
            return
        await all_sizes(1)
        await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_checks')")
        assert await c.evaluate("document.querySelector('.st-key-admin_load button').disabled")
        await all_sizes(2)
        report['checks']['validation_tab_green']=await c.evaluate("getComputedStyle(document.querySelector('[role=tab][aria-selected=true]')).color==='rgb(31, 78, 36)'")
        await c.evaluate("[...document.querySelectorAll('[role=tab]')].find(e=>e.textContent.includes('Pratinjau')).click()")
        await wait("!!document.querySelector('.adm-table th') && document.querySelector('.adm-table th').textContent==='Lineage'")
        report['checks']['preview_tab_real_rows_no_accounts']=await c.evaluate("document.querySelector('.adm-table tbody').children.length===5 && !document.body.innerText.includes('0000123')")
        await c.evaluate("[...document.querySelectorAll('[role=tab]')].find(e=>e.textContent.includes('Hasil')).click()")
        await idle()
        await click('.st-key-admin_warning_ack input');await asyncio.sleep(.1);await idle()
        await wait("!document.querySelector('.st-key-admin_load button').disabled")
        await button('admin_load');await wait("!!document.querySelector('.st-key-admin_preview button')")
        await button('admin_preview');await wait("!!document.querySelector('.st-key-admin_publish_impact')")
        assert await c.evaluate("document.querySelector('.st-key-admin_publish button').disabled")
        await all_sizes(3)
        report['checks']['explicit_three_stages_and_confirmation']=True
        if os.getenv('BI_BMT_ADMIN_VISUAL_ONLY')=='1':
            report['reference']=json.loads((OUTPUT/'final/browser.json').read_text())['reference']
            assert all(report['checks'].values())
            (output/'browser.json').write_text(json.dumps(report,indent=2))
            print('Final scoped styling verified on all nine stage/viewport combinations, including native green tab. Prior functional evidence retained.')
            return
        # Changing metadata must invalidate the loaded/preview state without rerunning ETL.
        await button('admin_change_report');await wait("!!document.querySelector('.st-key-admin_report_name input')")
        await fill('.st-key-admin_report_name input','Pembiayaan Aktif — Pengujian Revisi')
        assert await c.evaluate("!document.querySelector('.st-key-admin_publish button') && !document.querySelector('.st-key-admin_load button')")
        await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_load button')")
        assert await c.evaluate("document.querySelector('.st-key-admin_load button').disabled")
        report['checks']['changed_metadata_invalidates_preview_and_warning_ack']=True
        await click('.st-key-admin_warning_ack input');await asyncio.sleep(.1);await idle()
        await button('admin_load');await wait("!!document.querySelector('.st-key-admin_preview button')")
        await button('admin_preview');await wait("!!document.querySelector('.st-key-admin_publish button')")
        await click('.st-key-admin_publish_ack input');await asyncio.sleep(.1);await idle()
        await button('admin_publish');await wait("!document.querySelector('.st-key-admin_publish button')")
        report['checks']['synthetic_publication_succeeded']=await c.evaluate("[...document.querySelectorAll('[data-testid=stAlert]')].some(e=>e.textContent.includes('Menjadi sumber aktif dashboard'))")
        assert report['checks']['synthetic_publication_succeeded']
        await button('admin_logout');await wait("!!document.querySelector('input[type=password]')")
        report['checks']['logout_clean_full_width']=await c.evaluate("!document.querySelector('.st-key-admin_shell') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await size(1366,768,1);await photo('login-after-admin-1366')
        await login(executive=True)
        report['checks']['executive_no_admin_navigation']=await c.evaluate("!document.querySelector('.st-key-admin_shell') && !document.querySelector('a[href$=admin-validasi]')")
        await wait("!!document.querySelector('.bmt-kpi')")
        report['checks']['executive_regression_home']=True
        await photo('executive-home-regression-1366')
        # Matched HTML captures; no edits to references, no external font/CDN requests.
        target=await c.call('Target.createTarget',url='about:blank');attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True)
        c.session=attached['sessionId'];await c.call('Page.enable');await c.call('DOM.enable')
        from src.ui.shared.assets import asset_uri
        font=asset_uri(ROOT/'assets/fonts/Inter-latin.woff2','font/woff2')
        jakarta=asset_uri(ROOT/'assets/fonts/PlusJakartaSans-latin.woff2','font/woff2')
        tailwind=(ROOT/'tests/.reference-tailwind.js').read_text()
        report['reference']=[]
        for stage,folder in enumerate(('unggah_file','periksa_data','terbitkan'),1):
            html=(ROOT/f'references/admin/{folder}/code.html').read_text(encoding='utf-8')
            html=re.sub(r'<link[^>]*>', '', html)
            html=re.sub(r'<script src="https://cdn.tailwindcss.com[^>]*></script>',lambda m:'<script>'+tailwind+'</script>',html)
            html=re.sub(r'(<img[^>]*src=")[^"]*',lambda m:m[1]+asset_uri(ROOT/'assets/logo.png','image/png'),html)
            html=html.replace('</head>','<style>@font-face{font-family:Inter;src:url('+font+')}@font-face{font-family:"Plus Jakarta Sans";src:url('+jakarta+')}</style></head>')
            await c.call('Page.setDocumentContent',frameId=(await c.call('Page.getFrameTree'))['frameTree']['frame']['id'],html=html)
            await c.evaluate('document.fonts.ready')
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                data=await c.evaluate("({titleSize:getComputedStyle(document.querySelector('h1')).fontSize,font:getComputedStyle(document.querySelector('h1')).fontFamily,sidebarWidth:document.querySelector('aside').getBoundingClientRect().width,mainPadding:getComputedStyle(document.querySelector('main')).padding,gap:getComputedStyle(document.querySelector('main')).gap})")
                report['reference'].append(dict(stage=stage,width=w,**data))
                full=await c.evaluate('Math.ceil(document.documentElement.scrollHeight)')
                await size(w,max(h,full),dpr);await photo(f'target-stage-{stage}-{w}-full')
        assert all(report['checks'].values())
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Admin real-app checks passed; nine stage/viewport captures and matched HTML references saved. Synthetic database only.')


if __name__=='__main__':driver.check=check;driver.main()
