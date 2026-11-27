"""Actual app.py, normal login, metadata-only dedicated database. No auth bypass."""
import asyncio
import base64
import json
import os
from pathlib import Path
import re
import sys
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/admin-history-redesign'


async def reference(c,output,report):
    from src.ui.shared.assets import asset_uri
    target=await c.call('Target.createTarget',url='about:blank')
    attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId'];await c.call('Page.enable')
    html=(ROOT/'references/admin/riwayat_unggahan_admin/code.html').read_text(encoding='utf-8')
    html=re.sub(r'<link[^>]*>','',html)
    tailwind=(ROOT/'tests/.reference-tailwind.js').read_text()
    html=re.sub(r'<script src="https://cdn.tailwindcss.com[^>]*></script>',lambda m:'<script>'+tailwind+'</script>',html)
    html=re.sub(r'(<img[^>]*src=")[^"]*',lambda m:m[1]+asset_uri(ROOT/'assets/logo.png','image/png'),html)
    faces=''.join('@font-face{font-family:'+family+';src:url('+asset_uri(ROOT/'assets/fonts'/file,'font/woff2')+')}' for family,file in [('Inter','Inter-latin.woff2'),('"Plus Jakarta Sans"','PlusJakartaSans-latin.woff2')])
    material=next((ROOT/'.venv/Lib/site-packages/streamlit/static/static/media').glob('MaterialSymbols-*.woff2'))
    font='data:font/woff2;base64,'+base64.b64encode(material.read_bytes()).decode()
    faces+='@font-face{font-family:"Material Symbols Outlined";src:url('+font+')} .material-symbols-outlined{font-family:"Material Symbols Outlined";font-weight:normal;font-style:normal;display:inline-block;line-height:1;white-space:nowrap;font-feature-settings:"liga";}'
    html=html.replace('</head>','<style>'+faces+'</style></head>')
    await c.call('Page.setDocumentContent',frameId=(await c.call('Page.getFrameTree'))['frameTree']['frame']['id'],html=html)
    await c.evaluate('document.fonts.ready')
    report['reference']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
        await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        report['reference'].append(await c.evaluate("({width:innerWidth,dpr:devicePixelRatio,titleSize:getComputedStyle(document.querySelector('h1')).fontSize,sidebarWidth:document.querySelector('aside').getBoundingClientRect().width,mainPadding:getComputedStyle(document.querySelector('main')).padding})"))
        full=await c.evaluate('document.documentElement.scrollHeight')
        await c.call('Emulation.setDeviceMetricsOverride',width=w,height=max(h,full),deviceScaleFactor=dpr,mobile=False)
        shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
        (output/f'target-history-{w}-full.png').write_bytes(base64.b64decode(shot['data']))


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads((OUTPUT/'fixture.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
    secret=json.loads((ROOT/'tests/.admin-history-redesign-secret.json').read_text())
    report=dict(synthetic_only=True,checks={},viewports=[],reference=[])
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
        await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
        if os.getenv('BI_BMT_HISTORY_REFERENCE_ONLY')=='1':
            report=json.loads((output/'browser.json').read_text())
            await reference(c,output,report)
            (output/'browser.json').write_text(json.dumps(report,indent=2))
            print('Matched reference captures completed; prior functional checks retained.')
            return
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(expression):
            for _ in range(500):
                if await c.evaluate(expression):return
                await asyncio.sleep(.04)
            await photo('failure')
            raise AssertionError('History browser state not reached: '+expression)
        async def idle():
            await asyncio.sleep(.12)
            await wait("document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning'")
        async def click(selector):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(r))')
            rect=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            await c.call('Input.dispatchMouseEvent',type='mouseMoved',**rect);await asyncio.sleep(.1)
            await wait('(()=>{let e=document.querySelector('+json.dumps(selector)+');if(!e)return false;let r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !!h&&e.contains(h)})()')
            rect=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {x:r.x+r.width/2,y:r.y+r.height/2,hit:!!hit&&e.contains(hit)}})()')
            assert rect.pop('hit'), 'Native pointer target not hit-testable: '+selector
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**rect)
        async def button(key):
            await click('.st-key-'+key+' button');await asyncio.sleep(.12);await idle()
        async def fill(key,value):
            selector='.st-key-'+key+' input'
            await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.focus();e.select()})()')
            await c.call('Input.insertText',text=value)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
            await asyncio.sleep(.15);await idle()
        async def select(key,label):
            await click('.st-key-'+key+' .react-aria-ComboBox button[aria-label=Open]')
            await wait("!!document.querySelector('[role=option]')")
            index=await c.evaluate('[...document.querySelectorAll("[role=option]")].findIndex(e=>e.textContent.trim()==='+json.dumps(label)+')')
            assert index>=0
            await click('[role=listbox] [role=option]:nth-of-type('+str(index+1)+')')
            await asyncio.sleep(.12);await idle()
        async def size(w,h,dpr):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async def login(executive=False):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for selector,key in [('input[aria-label=Username]','executive_username' if executive else 'username'),('input[type=password]','executive_password' if executive else 'password')]:
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                await c.call('Input.insertText',text=secret[key])
            await click('[data-testid=stFormSubmitButton] button')
            await wait("!!document.querySelector('.st-key-executive_sidebar')" if executive else "!!document.querySelector('.st-key-admin_validate button')")
            await idle();await c.evaluate('document.fonts.ready')
        async def history():
            await click('.st-key-admin_nav_admin_history a')
            await wait("document.querySelectorAll('.ah-table tbody tr').length===10 && !!document.querySelector('.st-key-ah_next button')")
            await idle()
        async def rows():return await c.evaluate("[...document.querySelectorAll('.ah-table button[data-detail]')].map(e=>Number(e.dataset.detail))")
        async def capture(w,h,dpr):
            await size(w,h,dpr)
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                await click('[data-testid=stExpandSidebarButton] button');await asyncio.sleep(.25)
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            data=await c.evaluate("""(()=>{let main=document.querySelector('[data-testid=stMain]'),h=document.querySelector('.bmt-page-header h1'),logo=document.querySelector('.adm-brand img'),menu=document.querySelector('.st-key-admin_nav_admin_history'),panel=document.querySelector('.ah-panel');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio},main:main.getBoundingClientRect().toJSON(),logo:logo.getBoundingClientRect().toJSON(),menu:menu.getBoundingClientRect().toJSON(),sidebar:document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().toJSON(),titleSize:getComputedStyle(h).fontSize,font:getComputedStyle(h).fontFamily,panelPadding:getComputedStyle(panel).padding,panelRadius:getComputedStyle(panel).borderRadius,overflow:main.scrollWidth>main.clientWidth+1,exceptions:document.querySelectorAll('[data-testid=stException]').length}})()""")
            assert not data['overflow'] and not data['exceptions']
            assert data['logo']['width']==34 and data['logo']['x']>=0 and data['menu']['x']>=0
            doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='.bmt-page-header h1')
            data['platformFonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
            assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in data['platformFonts'])
            report['viewports'].append(data);await photo(f'history-{w}-viewport')
            full=await c.evaluate("Math.ceil(document.querySelector('.ah-footer').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
            await size(w,max(h,full),dpr);await photo(f'history-{w}-full');await size(w,h,dpr)
        await size(1440,900,1);await c.call('Page.navigate',url=url);await login();await history()
        if os.getenv('BMT_HISTORY_FINAL_EDGES')=='1':
            from check_workspace_polish import rgba,blend,luminance
            final={}
            await select('ah_size','5');await select('ah_sort','Nama laporan A–Z');await button('ah_next')
            await wait("document.querySelector('.st-key-ah_toolbar').textContent.includes('2 / 3')")
            before=await rows()
            rect=await c.evaluate("(()=>{let e=document.querySelector('.ah-table button[data-detail]');e.scrollIntoView({block:'center'});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
            await c.call('Input.dispatchMouseEvent',type='mouseMoved',**rect)
            for count in (1,2):
                for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=count,**rect)
            await wait("!!document.querySelector('.st-key-ah_detail')");await idle()
            assert await c.evaluate("document.querySelectorAll('[role=dialog]').length===1")
            await c.evaluate("Promise.all(document.getAnimations().filter(a=>a.effect?.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))")
            colors=await c.evaluate("""[...document.querySelectorAll('.st-key-ah_detail *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!['STYLE','SCRIPT','OPTION'].includes(e.tagName)&&!e.closest('[data-testid=stIconMaterial],button:disabled')&&e.getBoundingClientRect().width>0).map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))""")
            ratios=[]
            for sample in colors:
                bg=[255,255,255,1]
                for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
                light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
                ratio=(light+.05)/(dark+.05);assert ratio>=4.5,dict(color=sample['color'],ratio=ratio);ratios.append(ratio)
            final['modal_contrast']=dict(samples=len(ratios),minimum=min(ratios))
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Escape',code='Escape',windowsVirtualKeyCode=27)
            await wait("!document.querySelector('.st-key-ah_detail')");await idle()
            assert before==await rows() and await c.evaluate("document.querySelector('.st-key-ah_toolbar').textContent.includes('2 / 3')")
            final['double_click_single_dialog_escape_preserves_sort_page']=True
            if os.getenv('BMT_HISTORY_HIT_INSPECT')=='1':
                data=await c.evaluate("(()=>{let e=document.querySelector('.st-key-ah_new_upload a');e.scrollIntoView({block:'center'});let r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2),a=[];for(let n=h;n;n=n.parentElement)a.push({tag:n.tagName,testid:n.dataset.testid,cls:n.className});return {target:r.toJSON(),href:e.getAttribute('href'),hit:a}})()")
                (output/'header-hit.json').write_text(json.dumps(data,indent=2));print(json.dumps(data));return
            await click('.st-key-ah_new_upload a');await wait("!!document.querySelector('.st-key-admin_validate button')");await idle()
            final['upload_regression']=[]
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                data=await c.evaluate("({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,sidebar:document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().width,upload:!!document.querySelector('.st-key-admin_upload_redesign'),history:!!document.querySelector('.st-key-admin_history_redesign'),overflow:document.querySelector('[data-testid=stMain]').scrollWidth>document.querySelector('[data-testid=stMain]').clientWidth+1})")
                assert data['sidebar']==224 and data['upload'] and not data['history'] and not data['overflow']
                final['upload_regression'].append(data);await photo(f'upload-regression-{w}-final')
                await click('button[aria-label="Collapse sidebar"]')
                await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
                await click('button[aria-label="Expand sidebar"]')
                await wait("document.querySelector('.adm-brand img').getBoundingClientRect().x>=0")
            final['sidebar_controls_three_viewports']=True
            await button('admin_logout');await wait("!!document.querySelector('input[type=password]')");await idle()
            final['login_isolation']=await c.evaluate("!document.querySelector('.st-key-admin_shell') && !document.querySelector('.st-key-admin_history_redesign') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            assert final['login_isolation'];await photo('login-regression-982')
            await login(executive=True)
            final['executive_isolation']=await c.evaluate("!document.querySelector('.st-key-admin_shell') && !document.querySelector('.st-key-admin_history_redesign') && !document.querySelector('a[href$=admin-riwayat]')")
            assert final['executive_isolation'];await photo('executive-regression-982')
            (output/'edges-final.json').write_text(json.dumps(final,indent=2))
            print('Final edges passed: double-click single modal, Escape preserves page/sort, modal contrast, Upload isolation/geometry on three viewports.')
            return
        if os.getenv('BMT_HISTORY_DETAIL_ONLY')=='1':
            final={'viewports':[],'recorded_values':True}
            for dimensions in [(1366,768,1),(1440,900,1),(982,776,1.25)]:await capture(*dimensions)
            (output/'visual-final.json').write_text(json.dumps(report,indent=2))
            await size(1440,900,1);await fill('ah_search','Nama yang tidak tersedia');await wait("!!document.querySelector('.ah-empty')")
            await photo('empty-1440');await button('ah_reset');await wait("document.querySelectorAll('.ah-table tbody tr').length===10")
            await select('ah_status','Digunakan dashboard');await wait("document.querySelectorAll('.ah-table tbody tr').length===1")
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr);await click('.ah-table button[data-detail]');await wait("!!document.querySelector('.st-key-ah_detail')")
                await wait("document.querySelector('.st-key-ah_detail').textContent.includes('Rp960,00')")
                if os.getenv('BMT_HISTORY_DETAIL_INSPECT')=='1':
                    nodes=await c.evaluate("(()=>{let a=[],e=document.querySelector('[role=dialog]');for(;e;e=e.parentElement){let s=getComputedStyle(e);a.push({tag:e.tagName,testid:e.dataset.testid,role:e.getAttribute('role'),width:e.getBoundingClientRect().width,background:s.backgroundColor,maxWidth:s.maxWidth})}return a})()")
                    (output/'dialog-dom.json').write_text(json.dumps(nodes,indent=2));print(json.dumps(nodes));return
                assert await c.evaluate("document.querySelector('.st-key-ah_detail').textContent.includes('Rp120,00') && document.querySelector('.st-key-ah_detail').textContent.includes('aktif_kini.xlsx') && !document.querySelector('.st-key-ah_detail').textContent.includes('000099998888')")
                geo=await c.evaluate("(()=>{let e=document.querySelector('[role=dialog]'),d=document.querySelector('.st-key-ah_detail');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,dialogWidth:e.getBoundingClientRect().width,overflow:document.documentElement.scrollWidth>innerWidth+1,font:getComputedStyle(d.querySelector('h3')).fontFamily}})()")
                assert geo['dialogWidth']<=960 and not geo['overflow']
                doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='.st-key-ah_detail h3')
                geo['platformFonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
                assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in geo['platformFonts'])
                final['viewports'].append(geo)
                await c.evaluate("Promise.all(document.getAnimations().filter(a=>a.effect?.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))")
                await photo(f'detail-current-{w}-final')
                await c.evaluate("document.querySelector('.st-key-ah_close button').scrollIntoView({block:'center'})");await asyncio.sleep(.12)
                await photo(f'detail-publication-{w}-final')
                await button('ah_close');await wait("!document.querySelector('.st-key-ah_detail')")
                assert await rows()==[cfg['current_id']]
            await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
            await click('.ah-table button[data-detail]');await wait("!!document.querySelector('.st-key-ah_detail')")
            final['reduced_motion']=await c.evaluate("getComputedStyle(document.querySelector('[data-testid=stDialog] > div:has(.st-key-ah_detail)')).animationName==='none'")
            assert final['reduced_motion'];await button('ah_close');await wait("!document.querySelector('.st-key-ah_detail')")
            (output/'detail-final.json').write_text(json.dumps(final,indent=2))
            print('Final modal passed on three viewports: stored values, source identity, Inter, width/overflow, close/state and reduced-motion.')
            return
        if os.getenv('BI_BMT_HISTORY_VISUAL_ONLY')=='1':
            report=json.loads((output/'browser.json').read_text());report['viewports']=[]
            for dimensions in [(1366,768,1),(1440,900,1),(982,776,1.25)]:await capture(*dimensions)
            await reference(c,output,report)
            (output/'browser.json').write_text(json.dumps(report,indent=2))
            print('Final scoped layout checked at three viewports; prior functional evidence retained.')
            return
        first=await rows();assert len(set(first))==10
        assert await c.evaluate("document.querySelector('.ah-current').textContent.includes('Pembiayaan Aktif — Posisi Belum Dikonfirmasi')")
        await button('ah_next');await wait("document.querySelectorAll('.ah-table tbody tr').length===3")
        assert not set(first)&set(await rows());report['checks']['pagination_distinct_13_versions']=True
        await fill('ah_search','Kandidat');await wait("document.querySelectorAll('.ah-table tbody tr').length===7")
        assert await c.evaluate("document.querySelector('.st-key-ah_toolbar').textContent.includes('dari 7')")
        await select('ah_kind','Historis selesai');await wait("!!document.querySelector('.ah-empty')")
        await button('ah_reset');await wait("document.querySelectorAll('.ah-table tbody tr').length===10")
        await select('ah_status','Digunakan dashboard');await wait("document.querySelectorAll('.ah-table tbody tr').length===1")
        assert await rows()==[cfg['current_id']]
        await click('.ah-table button[data-detail]');await wait("!!document.querySelector('.st-key-ah_detail')")
        await wait("document.querySelector('.st-key-ah_detail').textContent.includes('2 warning') && document.querySelector('.st-key-ah_detail').textContent.includes('Rekonsiliasi tersimpan')")
        assert not await c.evaluate("document.querySelector('.st-key-ah_detail').textContent.includes('000099998888')")
        await photo('detail-current-1440');await button('ah_close');await wait("!document.querySelector('.st-key-ah_detail')")
        await select('ah_status','Siap diterbitkan');await wait("document.querySelectorAll('.ah-table tbody tr').length===8")
        assert await c.evaluate("document.querySelector('.ah-current').textContent.includes('Pembiayaan Aktif — Posisi Belum Dikonfirmasi')")
        await select('ah_kind','Historis selesai');await wait("document.querySelectorAll('.ah-table tbody tr').length===1")
        assert await rows()==[cfg['historical_id']]
        await click('.ah-table button[data-detail]');await wait("!!document.querySelector('.st-key-ah_detail')")
        await wait("document.querySelector('.st-key-ah_detail').textContent.includes('Rekonsiliasi tidak tercatat') && document.querySelector('.st-key-ah_detail').textContent.includes('belum pernah diterbitkan')")
        await photo('detail-unknown-1440');await button('ah_close');await wait("!document.querySelector('.st-key-ah_detail')")
        report['checks']['search_filter_reset_current_ready_unknown_and_lazy_detail']=True
        await button('ah_reset');await wait("document.querySelectorAll('.ah-table tbody tr').length===10")
        await select('ah_sort','Nama laporan A–Z');name_order=await rows()
        await select('ah_sort','Unggahan terlama');assert await rows()!=name_order
        await button('ah_reset');await select('ah_size','5');await wait("document.querySelectorAll('.ah-table tbody tr').length===5")
        assert await c.evaluate("document.querySelector('.st-key-ah_toolbar').textContent.includes('dari 13')")
        await button('ah_reset');await wait("document.querySelectorAll('.ah-table tbody tr').length===10")
        report['checks']['sort_and_size_full_filter_totals']=True
        await fill('ah_search','Nama yang tidak tersedia');await wait("!!document.querySelector('.ah-empty')")
        await photo('empty-1440')
        assert await c.evaluate("document.querySelector('.ah-result-summary').textContent.includes('0 versi')")
        report['checks']['empty_summary']=True
        await button('ah_reset');await select('ah_size','5');await button('ah_next')
        await wait("document.querySelector('.st-key-ah_toolbar').textContent.includes('2 / 3')")
        before=await rows()
        await click('.ah-table button[data-detail]');await wait("!!document.querySelector('.st-key-ah_detail')")
        await photo('detail-page-two-1440')
        assert not await c.evaluate("document.querySelector('.st-key-ah_source_details')?.textContent.includes('SHA-256')")
        await click('.st-key-ah_source_details summary')
        await wait("document.querySelector('.st-key-ah_source_details').textContent.includes('SHA-256')")
        await photo('detail-sources-1440')
        await button('ah_close');await wait("!document.querySelector('.st-key-ah_detail')")
        assert before==await rows()
        assert await c.evaluate("document.querySelector('.st-key-ah_toolbar').textContent.includes('2 / 3')")
        report['checks']['detail_close_retains_page_and_rows']=True
        await button('ah_reset');await wait("document.querySelectorAll('.ah-table tbody tr').length===10")
        for dimensions in [(1366,768,1),(1440,900,1),(982,776,1.25)]:await capture(*dimensions)
        await c.evaluate("document.querySelector('.ah-scroll').focus()")
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowRight',code='ArrowRight',windowsVirtualKeyCode=39)
        await asyncio.sleep(.15)
        report['keyboard']=await c.evaluate("({outline:getComputedStyle(document.activeElement).outlineColor,width:getComputedStyle(document.activeElement).outlineWidth,scroll:document.querySelector('.ah-scroll').scrollLeft})")
        assert report['keyboard']['outline']=='rgb(22, 119, 107)' and report['keyboard']['width']=='2px' and report['keyboard']['scroll']>0
        from check_workspace_polish import rgba,blend,luminance
        colors=await c.evaluate("""[...document.querySelectorAll('.st-key-admin_history_redesign *, .st-key-admin_shell *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!['STYLE','SCRIPT','OPTION'].includes(e.tagName)&&!e.closest('[data-testid=stIconMaterial],button:disabled,[aria-disabled=true]')&&e.getBoundingClientRect().width>0&&getComputedStyle(e).visibility==='visible').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))""")
        ratios=[]
        for sample in colors:
            bg=[255,255,255,1]
            for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
            light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
            ratio=(light+.05)/(dark+.05);assert ratio>=4.5,dict(color=sample['color'],ratio=ratio);ratios.append(ratio)
        report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
        await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
        assert await c.evaluate("getComputedStyle(document.querySelector('.ah-panel')).animationName==='none'")
        report['checks']['reduced_motion']=True
        await click('button[aria-label="Collapse sidebar"]')
        await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.adm-brand img').getBoundingClientRect().x>=0")
        report['checks']['responsive_sidebar_close_open']=True
        await click('.st-key-admin_history_page [data-testid=stPageLink] a');await wait("!!document.querySelector('.st-key-admin_validate button')")
        assert await c.evaluate("document.querySelector('.st-key-admin_validate button').disabled")
        report['checks']['upload_modern_shell_retained']=await c.evaluate("!!document.querySelector('.st-key-admin_upload_redesign') && !document.querySelector('.st-key-admin_history_redesign') && getComputedStyle(document.querySelector('[data-testid=stMain]')).backgroundColor==='rgb(255, 255, 255)'")
        await photo('upload-regression-982')
        await history();await button('admin_logout');await wait("!!document.querySelector('input[type=password]')")
        assert await c.evaluate("!document.querySelector('.st-key-admin_shell') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await photo('login-regression-982');await login(executive=True)
        assert not await c.evaluate("!!document.querySelector('.st-key-admin_shell') || !!document.querySelector('a[href$=admin-riwayat]')")
        await photo('executive-regression-982');report['checks']['upload_navigation_logout_login_executive']=True
        assert all(report['checks'].values())
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        await reference(c,output,report)
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Real-app admin history browser checks passed on three laptop viewports; synthetic database only.')


if __name__=='__main__':driver.check=check;driver.main()
