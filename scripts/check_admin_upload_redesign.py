"""Actual app.py, normal synthetic login and native upload; no production writes."""
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from websockets.asyncio.client import connect
import check_login_visual as driver
from check_marketing_redesign import CDP
from check_workspace_polish import rgba,blend,luminance

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/admin-upload-redesign'


async def check(ws_url,url,output,check_feedback=False):
    try:await run(ws_url,url,output)
    finally:
        async with connect(ws_url) as ws:await driver.CDP(ws).call('Browser.close')


async def run(ws_url,url,output):
    private=json.loads((ROOT/'tests/.admin-upload-redesign-secret.json').read_text())
    cfg=json.loads((OUTPUT/'fixture.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
    report={'checks':{},'viewports':[],'synthetic_only':True}
    reuse_geometry=os.getenv('BMT_ADMIN_REUSE_GEOMETRY')=='1'
    if reuse_geometry:
        report=json.loads((output/'browser-progress.json').read_text())
        assert len(report['viewports'])==9
    ratios=[]
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront');await c.call('DOM.enable');await c.call('CSS.enable')
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.04)
            await photo('failure');raise AssertionError('Expected synthetic UI state missing: '+expr)
        async def idle():
            await asyncio.sleep(.15)
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await asyncio.sleep(.15)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def click(selector):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            rect=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');if(e.type==="checkbox")e=e.closest("label");e.scrollIntoView({block:"center"});return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>{let b=e.getBoundingClientRect();r({x:b.x+b.width/2,y:b.y+b.height/2})})))})()')
            await c.call('Input.dispatchMouseEvent',type='mouseMoved',**rect)
            await asyncio.sleep(.12)
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**rect)
            await idle()
        async def button(key):
            await wait('!!document.querySelector('+json.dumps('.st-key-'+key+' button')+') && !document.querySelector('+json.dumps('.st-key-'+key+' button')+').disabled')
            await click('.st-key-'+key+' button')
        async def fill(selector,value):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.focus();e.select()})()')
            await c.call('Input.insertText',text=value)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
            await idle()
        async def upload(filename):
            await wait("!!document.querySelector('input[type=file]')");await idle()
            doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='input[type=file]')
            await c.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(OUTPUT/'fixtures'/filename)])
            await wait('document.querySelector(".st-key-admin_files").textContent.includes('+json.dumps(filename)+')');await idle()
        async def login(executive=False):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for selector,key in [('input[aria-label=Username]','executive_username' if executive else 'username'),('input[type=password]','executive_password' if executive else 'password')]:
                await fill(selector,private[key])
            await click('[data-testid=stFormSubmitButton] button')
            await wait("!!document.querySelector('.st-key-"+('home_redesign' if executive else 'admin_upload_redesign')+"')")
            await idle()
            if not executive:await wait("!!document.querySelector('.st-key-admin_validate button')")
        async def all_sizes(stage):
            if reuse_geometry:return
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                    await click('button[aria-label="Expand sidebar"]');await asyncio.sleep(.25)
                await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
                geometry=await c.evaluate("""(()=>{let main=document.querySelector('[data-testid=stMain]'),logo=document.querySelector('.adm-brand img'),nav=document.querySelector('.st-key-admin_current_nav a'),heading=document.querySelector('.bmt-page-header h1'),s=document.querySelector('[data-testid=stSidebar]');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,mainX:main.getBoundingClientRect().x,sidebarX:s.getBoundingClientRect().x,sidebarWidth:s.getBoundingClientRect().width,logo:logo.getBoundingClientRect().toJSON(),menu:nav.getBoundingClientRect().toJSON(),font:getComputedStyle(heading).fontFamily,overflow:main.scrollWidth>main.clientWidth+1,exceptions:document.querySelectorAll('[data-testid=stException]').length}})()""")
                assert not geometry['overflow'] and not geometry['exceptions']
                assert geometry['logo']['x']>=0 and geometry['menu']['x']>=0 and geometry['logo']['width']==34
                doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='.bmt-page-header h1')
                fonts=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
                assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in fonts)
                colors=await c.evaluate("""[...document.querySelectorAll('.st-key-admin_upload_redesign *, .st-key-admin_shell *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!['STYLE','SCRIPT','OPTION'].includes(e.tagName)&&!e.closest('[data-testid=stIconMaterial],[data-testid=stIconEmoji],button:disabled,[aria-disabled=true]')&&!e.closest('[data-testid=stSelectbox],[data-testid=stDateInput],[data-testid=stNumberInput]')?.querySelector('input:disabled,button:disabled,[aria-disabled=true]')&&e.getBoundingClientRect().width>0&&getComputedStyle(e).visibility==='visible').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))""")
                for sample in colors:
                    bg=[255,255,255,1]
                    for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
                    light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
                    ratio=(light+.05)/(dark+.05)
                    if ratio<4.5:
                        location=await c.evaluate('(()=>{let es=[...document.querySelectorAll(".st-key-admin_upload_redesign *, .st-key-admin_shell *")].filter(e=>getComputedStyle(e).color==='+json.dumps(sample['color'])+');return es.slice(0,6).map(e=>({tag:e.tagName,cls:e.className,ancestors:[...function*(n){for(;n;n=n.parentElement)yield n.dataset.testid}(e)].filter(Boolean)}))})()')
                        raise AssertionError(dict(stage=stage,color=sample['color'],ratio=ratio,location=location))
                    ratios.append(ratio)
                report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
                geometry.update(stage=stage,platformFonts=fonts);report['viewports'].append(geometry)
                await photo(f'stage-{stage}-{w}-viewport')
                full=await c.evaluate("Math.ceil(document.querySelector('.adm-footer').getBoundingClientRect().bottom+40)")
                await size(w,max(h,full),dpr);await photo(f'stage-{stage}-{w}-full')
                await size(w,h,dpr)
            (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
        await size(1440,900);await c.call('Page.navigate',url=url);await login()
        if os.getenv('BMT_ADMIN_PHASE')=='sidebar':
            await size(982,776,1.25)
            state=await c.evaluate("""(()=>{let e=document.querySelector('button[aria-label="Collapse sidebar"]'),r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {rect:r.toJSON(),hit:hit?.tagName,buttonHit:!!hit&&e.contains(hit),header:document.querySelector('[data-testid=stSidebarHeader]').getBoundingClientRect().toJSON(),collapsed:document.querySelector('[data-testid=stSidebar]').dataset.collapsed}})()""")
            await click('button[aria-label="Collapse sidebar"]');await asyncio.sleep(.4)
            state['after_pointer']=await c.evaluate("({collapsed:document.querySelector('[data-testid=stSidebar]').dataset.collapsed,mainX:document.querySelector('[data-testid=stMain]').getBoundingClientRect().x})")
            if state['after_pointer']['collapsed']=='false':
                await c.evaluate("document.querySelector('button[aria-label=\"Collapse sidebar\"]')?.click()")
            await asyncio.sleep(.4)
            state['after_dom']=await c.evaluate("({collapsed:document.querySelector('[data-testid=stSidebar]').dataset.collapsed,mainX:document.querySelector('[data-testid=stMain]').getBoundingClientRect().x})")
            (output/'sidebar-diagnosis.json').write_text(json.dumps(state,indent=2));print(json.dumps(state));return
        if os.getenv('BMT_ADMIN_PHASE')=='finish':
            await fill('.st-key-admin_report_name input','Pemeriksaan akhir tampilan sintetis')
            await fill('.st-key-admin_scope textarea','Cakupan sintetis; pemeriksaan presentasi saja.')
            await upload('Pembiayaan_Aktif_Sintetis.xlsx');await button('admin_validate')
            await wait("!!document.querySelector('.adm-report-grid')");await idle()
            final={'metadata':[],'source_hashes':{}}
            for width,height,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(width,height,dpr)
                geometry=await c.evaluate("(()=>{let g=document.querySelector('.adm-report-grid'),m=document.querySelector('[data-testid=stMain]');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,columns:getComputedStyle(g).gridTemplateColumns.split(' ').length,overflow:m.scrollWidth>m.clientWidth+1}})()")
                assert geometry['columns']==(2 if width==982 else 4) and not geometry['overflow']
                final['metadata'].append(geometry)
            assert not await c.evaluate("!!document.querySelector('.st-key-admin_mapping [data-testid=stCode]')")
            await click('.st-key-admin_mapping summary');await wait("!!document.querySelector('.st-key-admin_mapping [data-testid=stCode]')")
            await click('.st-key-admin_mapping summary');await wait("!document.querySelector('.st-key-admin_mapping [data-testid=stCode]')")
            final['mapping_lazy']=True
            await click('.st-key-admin_nav_admin_history a')
            await wait("!!document.querySelector('.st-key-ah_filters') && !document.querySelector('.st-key-admin_upload_redesign')");await idle()
            final['history']=await c.evaluate("({sidebarWidth:document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().width,mainBackground:getComputedStyle(document.querySelector('[data-testid=stMain]')).backgroundColor,uploadMarkerPresent:!!document.querySelector('.st-key-admin_upload_redesign'),exceptions:document.querySelectorAll('[data-testid=stException]').length})")
            assert final['history']['sidebarWidth']==240 and not final['history']['uploadMarkerPresent'] and not final['history']['exceptions']
            await photo('history-css-isolation-982')
            await button('admin_logout');await wait("!!document.querySelector('input[type=password]')");await idle()
            final['login_isolated']=await c.evaluate("!document.querySelector('.st-key-admin_shell') && !document.querySelector('.st-key-admin_upload_redesign') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            assert final['login_isolated']
            for relative in ('src/ui/admin/upload.py','assets/css/admin_upload_redesign.css'):
                final['source_hashes'][relative]=hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()
            (output/'finish.json').write_text(json.dumps(final,indent=2))
            print('Remaining checks passed: 4/4/2 metadata columns, lazy mapping, history CSS isolation and clean logout. No candidate loaded or publication executed.')
            return
        assert await c.evaluate("[...document.querySelectorAll('[data-testid=stDateInput] input')].every(e=>!e.value)")
        assert await c.evaluate("document.querySelector('.st-key-admin_validate button').disabled")
        report['checks']['no_automatic_date_or_upload_action']=True
        await fill('.st-key-admin_report_name input','Laporan pembiayaan — Pengujian sintetis')
        await fill('.st-key-admin_scope textarea','Seluruh kontrak sintetis untuk pemeriksaan alur admin.')
        await upload('Pembiayaan_Aktif_Sintetis.xlsx');await all_sizes(1)
        await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_checks')")
        assert await c.evaluate("document.querySelector('.st-key-admin_load button').disabled")
        await all_sizes(2)
        # Preview is real, lazy, and contains no account identifiers.
        await click('[role=tab]:nth-of-type(2)');await wait("document.querySelector('.adm-table th')?.textContent==='Lineage'")
        assert await c.evaluate("document.querySelector('.adm-table tbody').children.length===5 && !document.querySelector('.adm-table').textContent.includes('0000123')")
        await click('[role=tab]:first-of-type');await wait("!!document.querySelector('.adm-status.warning')")
        report['checks']['xlsx_warning_and_safe_lazy_preview']=True
        await click('.st-key-admin_warning_ack input');await button('admin_load')
        await wait("!!document.querySelector('.st-key-admin_preview button')")
        await button('admin_preview');await wait("!!document.querySelector('.st-key-admin_publish button')")
        assert await c.evaluate("document.querySelector('.st-key-admin_publish button').disabled")
        assert await c.evaluate("document.querySelector('.st-key-admin_publish_checks').textContent.includes('Rekonsiliasi sumber–database lulus')")
        await all_sizes(3)
        await click('.st-key-admin_publish_warnings summary');await wait("!!document.querySelector('.st-key-admin_publish_warnings .adm-table')")
        await photo('publish-warning-detail');await click('.st-key-admin_publish_warnings summary')
        # Native keyboard focus; no CSS may leak across role/logout.
        await c.evaluate("document.querySelector('.st-key-admin_publish_ack input').focus()")
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        focus=await c.evaluate("({outline:getComputedStyle(document.activeElement).outlineColor,width:getComputedStyle(document.activeElement).outlineWidth})")
        report['keyboard_focus']=focus;assert focus['outline']=='rgb(22, 119, 107)' and focus['width']=='2px'
        # Back/edit invalidates previous candidate and warning acknowledgement.
        await button('admin_change_report');await fill('.st-key-admin_report_name input','Laporan sintetis direvisi')
        await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_load button')")
        assert await c.evaluate("document.querySelector('.st-key-admin_load button').disabled && !document.querySelector('.st-key-admin_preview button')")
        report['checks']['metadata_invalidates_candidate_preview_and_ack']=True
        await button('admin_edit');await upload('duplikat.xlsx');await button('admin_validate')
        await wait("!!document.querySelector('.adm-status.blocking')")
        await size(982,776,1.25)
        assert await c.evaluate("document.querySelector('.st-key-admin_load button').disabled")
        await photo('blocking-982');report['checks']['changed_file_and_duplicate_blocks_load']=True
        await button('admin_edit');await upload('aktif.xls');await button('admin_validate')
        await wait("!!document.querySelector('.adm-status.warning') && !document.querySelector('.adm-status.blocking')")
        report['checks']['native_xls_upload_validated']=True
        await photo('xls-warning-982')
        # Record actual flow at normal wall-clock speed (sampled, not 60 fps).
        await button('admin_edit');await upload('Pembiayaan_Aktif_Sintetis.xlsx');await size(1440,900)
        frames=[];record=True;start=time.perf_counter()
        async def capture():
            while record:
                shot=await c.call('Page.captureScreenshot',format='jpeg',quality=75,captureBeyondViewport=False)
                frames.append((time.perf_counter()-start,base64.b64decode(shot['data'])))
                await asyncio.sleep(.13)
        task=asyncio.create_task(capture())
        try:
            await button('admin_validate');await wait("!!document.querySelector('.st-key-admin_checks')")
            await click('.st-key-admin_warning_ack input');await button('admin_load');await wait("!!document.querySelector('.st-key-admin_preview button')")
            await button('admin_preview');await wait("!!document.querySelector('.st-key-admin_publish_ack input')")
            await click('.st-key-admin_publish_ack input');await button('admin_publish')
            await wait("!document.querySelector('.st-key-admin_publish button') && !!document.querySelector('.st-key-admin_report')")
            await asyncio.sleep(.35)
        finally:
            record=False;await task
        from PIL import Image
        from io import BytesIO
        images=[Image.open(BytesIO(b)).convert('RGB') for _,b in frames]
        durations=[max(20,round((frames[i+1][0]-frames[i][0])*1000)) for i in range(len(frames)-1)]+[500]
        images[0].save(output/'admin-upload-flow.gif',save_all=True,append_images=images[1:],duration=durations,loop=0)
        (output/'recording.json').write_text(json.dumps(dict(sampled=True,frames=len(frames),seconds=frames[-1][0],timestamps=[t for t,_ in frames]),indent=2))
        report['checks']['explicit_synthetic_publication']=await c.evaluate("[...document.querySelectorAll('[data-testid=stAlert]')].some(e=>e.textContent.includes('Menjadi sumber aktif dashboard'))")
        assert report['checks']['explicit_synthetic_publication'];await photo('published-result')
        # Official sidebar open/close on the narrow laptop viewport.
        await size(982,776,1.25);await click('button[aria-label="Collapse sidebar"]');await asyncio.sleep(.25)
        await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]');await asyncio.sleep(.25)
        assert await c.evaluate("document.querySelector('.adm-brand img').getBoundingClientRect().x>=0")
        report['checks']['responsive_sidebar']=True
        await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        assert await c.evaluate("getComputedStyle(document.querySelector('.st-key-admin_report')).animationName==='none'")
        report['checks']['reduced_motion']=True
        await button('admin_logout');await wait("!!document.querySelector('input[type=password]')")
        assert await c.evaluate("!document.querySelector('.st-key-admin_shell') && !document.querySelector('.st-key-admin_upload_redesign') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await photo('login-regression');report['checks']['logout_clean_login']=True
        await login(executive=True)
        assert await c.evaluate("!document.querySelector('.st-key-admin_shell') && !document.querySelector('.st-key-admin_upload_redesign') && !document.querySelector('a[href$=admin-validasi]')")
        await photo('executive-regression');report['checks']['executive_isolation']=True
        assert all(report['checks'].values())
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Actual app admin workflow, three stages/three viewports, XLS/XLSX, invalidation, blocking, synthetic publication and isolation passed.')


if __name__=='__main__':driver.check=check;driver.main()
