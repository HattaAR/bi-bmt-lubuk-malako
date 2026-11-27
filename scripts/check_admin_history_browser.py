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
OUTPUT=ROOT/'docs/screenshots/admin-history'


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
    secret=json.loads((ROOT/'tests/.admin-history-secret.json').read_text())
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
        async def idle():await wait("document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning'")
        async def click(selector):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(r))')
            await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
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
            await c.evaluate('(()=>{let e=[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==='+json.dumps(label)+');if(!e)throw Error("Missing option");e.click()})()')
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
            assert data['logo']['width']==40 and data['logo']['x']>=0 and data['menu']['x']>=0
            doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='.bmt-page-header h1')
            data['platformFonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
            assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in data['platformFonts'])
            report['viewports'].append(data);await photo(f'history-{w}-viewport')
            full=await c.evaluate("Math.ceil(document.querySelector('.ah-footer').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
            await size(w,max(h,full),dpr);await photo(f'history-{w}-full');await size(w,h,dpr)
        await size(1440,900,1);await c.call('Page.navigate',url=url);await login();await history()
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
        for dimensions in [(1366,768,1),(1440,900,1),(982,776,1.25)]:await capture(*dimensions)
        await click('button[aria-label="Collapse sidebar"]')
        await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.adm-brand img').getBoundingClientRect().x>=0")
        report['checks']['responsive_sidebar_close_open']=True
        await click('.st-key-admin_history_page [data-testid=stPageLink] a');await wait("!!document.querySelector('.st-key-admin_validate button')")
        assert await c.evaluate("document.querySelector('.st-key-admin_validate button').disabled")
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
