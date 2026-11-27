"""Actual app.py, native login/tabs, synthetic DB; no model or auth bypass."""
import asyncio,base64,json,os
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads(Path('tests/executive_visual_config.json').read_text())
    assert cfg['database'].startswith('bi_bmt_test_')
    secret=json.loads(Path('tests/.login-browser-secret.json').read_text())
    visual_only=os.getenv('BI_BMT_METHODOLOGY_VISUAL_ONLY')=='1'
    diagnostic_only=os.getenv('BI_BMT_METHODOLOGY_DIAGNOSTIC_ONLY')=='1'
    report={'reference':[],'app':[],'checks':{},'mode':'visual_only' if visual_only else 'full'}
    sizes=((1366,768,1),(1440,900,1),(982,776,1.25))
    tabs=(('Penggunaan Skor','usage','.st-key-methodology_usage'),('Evaluasi Model','evaluation','.st-key-methodology_evaluation'),('Data & Definisi','data','.st-key-methodology_sources'))
    async with connect(ws_url,max_size=12000000) as ws:
        c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
        a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
        await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(expression):
            for _ in range(200):
                if await c.evaluate(expression):return
                await asyncio.sleep(.1)
            await photo('failed-state');raise AssertionError('Expected browser state: '+expression)
        async def click(expression):
            await c.evaluate(expression+'.click()');await asyncio.sleep(.4)
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await asyncio.sleep(.5)
            await c.evaluate("(()=>{document.activeElement?.blur();document.querySelector('[data-testid=stMain]')?.scrollTo(0,0);window.scrollTo(0,0)})()")
            await asyncio.sleep(.1)
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]')?.getAttribute('data-test-script-state')==='notRunning'")
        async def mouse(selector):
            point=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center"});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            await c.call('Input.dispatchMouseEvent',type='mousePressed',button='left',clickCount=1,**point)
            await c.call('Input.dispatchMouseEvent',type='mouseReleased',button='left',clickCount=1,**point)
        async def login():
            await wait("!!document.querySelector('input[type=password]')");await idle();await c.call('Page.bringToFront')
            for selector,value in (('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])):
                await mouse(selector);await c.evaluate('document.querySelector('+json.dumps(selector)+').select()')
                await c.call('Input.insertText',text=value)
            await click('document.querySelector("[data-testid=stFormSubmitButton] button")')
            await wait("!!document.querySelector('.st-key-executive_methodology_link a')");await idle()
        async def open_page():
            await click('document.querySelector(".st-key-executive_methodology_link a")')
            await wait("!!document.querySelector('[role=tab]') && !!document.querySelector('.mm-footer')");await idle()
        async def select(label,target):
            await click('[...document.querySelectorAll("[role=tab]")].find(e=>e.textContent.includes('+json.dumps(label)+'))')
            await wait('!!document.querySelector('+json.dumps(target)+')');await idle()
        async def opened(value):
            collapsed=await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
            if collapsed==value:
                label='Expand sidebar' if value else 'Collapse sidebar'
                await click('document.querySelector('+json.dumps('button[aria-label="'+label+'"]')+')')
        async def fill(selector,value):
            await mouse(selector);await c.evaluate('document.querySelector('+json.dumps(selector)+').select()')
            await c.call('Input.dispatchKeyEvent',type='keyDown',key='Backspace',code='Backspace',windowsVirtualKeyCode=8)
            await c.call('Input.dispatchKeyEvent',type='keyUp',key='Backspace',code='Backspace',windowsVirtualKeyCode=8)
            if value:await c.call('Input.insertText',text=value)
            await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r')
            await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13)
            await asyncio.sleep(.5);await idle()

        for _,name,_ in (() if diagnostic_only or visual_only else tabs):
            await c.call('Page.navigate',url='http://127.0.0.1:8523/methodology-'+name)
            await wait("!!document.querySelector('h1')");await c.evaluate('document.fonts.ready')
            for w,h,dpr in sizes:
                await size(w,h,dpr)
                report['reference'].append(await c.evaluate("(()=>{let s=document.querySelector('main section');return {tab:"+json.dumps(name)+",viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},title:getComputedStyle(document.querySelector('h1')).fontSize,font:getComputedStyle(document.querySelector('h1')).fontFamily,padding:getComputedStyle(s).padding,radius:getComputedStyle(s).borderRadius}})()"))
                await photo(f'target-{name}-{w}')
            await size(1440,2100);await photo(f'target-{name}-comparison-1440')

        await size(1440,900)
        await c.call('Page.navigate',url=url.rstrip('/')+'/model-metodologi')
        await wait("!!document.querySelector('input[type=password]')")
        assert not await c.evaluate("!!document.querySelector('.st-key-executive_methodology_page')")
        report['checks']['anonymous_direct_guard']=True
        await login();await open_page()
        if diagnostic_only:
            geometry=await c.evaluate("""(()=>{let tab=document.querySelector('[role=tab][aria-selected=true]'),style=getComputedStyle(tab),after=getComputedStyle(tab,'::after');return {testids:[...new Set([...document.querySelectorAll('[data-testid=stTabs] [data-testid]')].map(e=>e.dataset.testid))],tab_border:style.borderBottom,tab_after:{content:after.content,border:after.borderBottom,background:after.backgroundColor},tabs_markup:document.querySelector('[role=tablist]').outerHTML,steps_padding:getComputedStyle(document.querySelector('.mm-steps')).paddingLeft}})()""")
            (output/'tab-diagnostic.json').write_text(json.dumps(geometry,indent=2));print(json.dumps(geometry),flush=True)
            return
        if not visual_only:
            await select(tabs[0][0],tabs[0][2])
            assert await c.evaluate("[...document.querySelectorAll('.mm-metadata strong')].length===3 && [...document.querySelectorAll('.mm-metadata strong')].every(e=>e.textContent==='—')")
            await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes("Fitur, preprocessing"))')
            await wait("document.body.textContent.includes('Nama fitur pada referensi desain UI tidak dianggap fitur eksperimen')")
            await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes("Fitur, preprocessing"))')
            await select(tabs[1][0],tabs[1][2])
            for mode,needle in (('Data Uji','Data uji dipisahkan'),('Uji Temporal','Uji temporal memisahkan'),('OOF Training','OOF: setiap prediksi')):
                await click('[...document.querySelectorAll(".st-key-methodology_evaluation_mode button")].find(e=>e.textContent.trim()==='+json.dumps(mode)+')')
                await wait('document.querySelector(".mm-mode-help")?.textContent.includes('+json.dumps(needle)+')')
                assert await c.evaluate("document.querySelectorAll('.mm-evaluation-table tbody tr').length===5 && [...document.querySelectorAll('.mm-evaluation-table tbody td:not(:first-child)')].every(e=>e.textContent==='—')")
            for label,needle in (('Konfigurasi per algoritma','Konfigurasi, preprocessing'),('Cara membaca metrik','ROC-AUC memakai skor kontinu'),('Prosedur dan keterbatasan','Ketentuan proyek: preprocessing')):
                await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes('+json.dumps(label)+'))')
                await wait('document.body.textContent.includes('+json.dumps(needle)+')')
                await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes('+json.dumps(label)+'))')
            await select(tabs[2][0],tabs[2][2])
            source=await c.evaluate("document.querySelector('.mm-source-table').textContent")
            assert 'aktif-sintetis.xls' in source and 'Kamus marketing/sektor' in source and 'Belum dikonfirmasi' in await c.evaluate("document.querySelector('.mm-date-grid').textContent")
            await fill('.st-key-methodology_indicator_search input','TINGKAT KETERLAMBATAN HISTORIS')
            await wait("document.querySelectorAll('.mm-definition-table tbody tr').length===1")
            await fill('.st-key-methodology_indicator_search input','no matching <script>')
            await wait("document.body.textContent.includes('Tidak ada indikator yang cocok')")
            await fill('.st-key-methodology_indicator_search input','')
            await wait("document.querySelectorAll('.mm-definition-table tbody tr').length===7")
            for label,needle in (('Bagaimana data diolah?','Dashboard membaca current_publications'),('Ketentuan membaca hasil','Reguler tidak dipakai')):
                await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes('+json.dumps(label)+'))')
                if label.startswith('Ketentuan'):await wait("document.body.textContent.includes('Pembayaran reguler dibulatkan turun')")
                else:await wait('document.body.textContent.includes('+json.dumps(needle)+')')
                await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes('+json.dumps(label)+'))')
            downloads=output/'downloads';downloads.mkdir(exist_ok=True)
            # This is the harness-owned prior download, not a project document.
            artifact=downloads/'model-metodologi.md'
            if artifact.exists():artifact.unlink()
            await c.call('Browser.setDownloadBehavior',behavior='allow',downloadPath=str(downloads.resolve()))
            await click('document.querySelector(".st-key-methodology_header [data-testid=stDownloadButton] button")')
            for _ in range(100):
                if (downloads/'model-metodologi.md').exists():break
                await asyncio.sleep(.1)
            assert (downloads/'model-metodologi.md').exists()
            assert 'Audit sumber hasil model' in (downloads/'model-metodologi.md').read_text(encoding='utf-8')
            report['checks'].update(tabs=True,metadata_missing=True,evaluation_modes=True,definition_search=True,expanders=True,download=True)
            print('Methodology interactions: passed',flush=True)

        for w,h,dpr in sizes:
            await size(w,h,dpr);await opened(True)
            for label,name,target in tabs:
                await select(label,target)
                await c.evaluate('document.activeElement?.blur()')
                await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=0")
                m=await c.evaluate("""(()=>{let rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right}},seen=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&r.right<=innerWidth&&!!hit&&(e.contains(hit)||hit.contains(e))},panel=document.querySelector('"""+target+"""');return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth||document.querySelector('[data-testid=stMain]').scrollWidth>document.querySelector('[data-testid=stMain]').clientWidth,sidebar:rect(document.querySelector('[data-testid=stSidebar]')),logo_visible:seen(document.querySelector('.bmt-brand img')),menu_visible:seen(document.querySelector('.st-key-executive_methodology_link a')),title:getComputedStyle(document.querySelector('h1')).fontSize,padding:getComputedStyle(panel).padding,radius:getComputedStyle(panel).borderRadius,panel:rect(panel),tabs:rect(document.querySelector('[role=tablist]')),tab_height:document.querySelector('[role=tab]').getBoundingClientRect().height,active_color:getComputedStyle(document.querySelector('[role=tab][aria-selected=true]')).backgroundColor}})()""")
                m['tab']=name
                doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1')
                m['fonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
                assert not m['overflow'] and m['logo_visible'] and m['menu_visible'] and m['sidebar']['x']==0
                assert m['padding']=='24px' and m['radius']=='12px' and m['title']=='28px' and m['active_color']=='rgb(31, 78, 36)'
                assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
                m['selection_indicator_hidden']=await c.evaluate("[...document.querySelectorAll('.react-aria-SelectionIndicator')].every(e=>getComputedStyle(e).display==='none')")
                m['tab_icon_size']=await c.evaluate("getComputedStyle(document.querySelector('[role=tab] span[role=img]')).fontSize")
                assert m['selection_indicator_hidden'] and m['tab_icon_size']=='18px'
                if name=='usage':assert await c.evaluate("getComputedStyle(document.querySelector('.mm-steps')).paddingLeft==='0px'")
                report['app'].append(m);await photo(f'{name}-{w}')
                full=await c.evaluate("Math.ceil(document.querySelector('.mm-footer').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+48)")
                await size(w,max(h,full),dpr);await photo(f'{name}-full-{w}');await size(w,h,dpr)
                if w==1440:await size(w,2100,dpr);await photo(f'{name}-comparison-1440');await size(w,h,dpr)
                print(f'Methodology {name} {w}: passed',flush=True)
            await opened(False)
            closed=await c.evaluate("({main_x:document.querySelector('[data-testid=stMain]').getBoundingClientRect().x,sidebar_width:document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().width})")
            assert closed['main_x']==0 and closed['sidebar_width']==0
            report.setdefault('closed_sidebar',[]).append({'viewport_width':w,**closed})
            await photo(f'data-{w}-sidebar-closed');await opened(True)
        (output/'layout-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        await size(1440,900)
        for selector,target,name in (('.st-key-executive_home_link a','.bmt-kpi','home-regression'),('.st-key-executive_history_trends_link a','.st-key-trend_empty','trends-regression')):
            await click('document.querySelector('+json.dumps(selector)+')');await wait('!!document.querySelector('+json.dumps(target)+')');await idle();await photo(name)
        await open_page()
        # Real keyboard tab activation; native focus remains visible.
        await c.evaluate("document.querySelector('[role=tab]').focus()")
        await c.call('Input.dispatchKeyEvent',type='keyDown',key='ArrowRight',code='ArrowRight',windowsVirtualKeyCode=39)
        await c.call('Input.dispatchKeyEvent',type='keyUp',key='ArrowRight',code='ArrowRight',windowsVirtualKeyCode=39)
        await wait("!!document.querySelector('.st-key-methodology_evaluation')")
        report['checks']['keyboard_tabs']=True
        await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))')
        await wait("!!document.querySelector('input[type=password]')");await idle();await photo('login-regression')
        assert not await c.evaluate("!!document.querySelector('.st-key-executive_methodology_page')")
        report['checks']['logout_and_regressions']=True
        (output/('visual-final.json' if visual_only else 'measurements.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('Methodology browser checks passed',flush=True)


if __name__=='__main__':driver.check=check;driver.main()
