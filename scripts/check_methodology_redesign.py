"""Real app.py methodology tabs/details/download, normal test-account login."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
from websockets.asyncio.client import connect
from check_marketing_redesign import CDP
import check_login_visual as driver
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


async def check(ws_url,url,output,check_feedback=False):
    try:await run(ws_url,url,output)
    finally:
        async with connect(ws_url) as ws:await driver.CDP(ws).call('Browser.close')


async def run(ws_url,url,output):
    from src.services.methodology import filter_definitions,public_documentation
    from check_workspace_polish import rgba,blend,luminance
    secret=json.loads((ROOT/'tests/.methodology-redesign-secret.json').read_text())
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            await photo('failure');raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(sel):await c.evaluate('document.querySelector('+json.dumps(sel)+').click()')
        async def pointer(expression):
            await c.evaluate(expression+'.scrollIntoView({block:"center"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            point=await c.evaluate('(()=>{let r=('+expression+').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False);await asyncio.sleep(.15)
        async def full(name,w,h,dpr):
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            height=await c.evaluate("Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight+65)")
            await size(w,max(h,height),dpr);await asyncio.sleep(.3);await photo(name);await size(w,h,dpr)
        async def nav(key,title):
            await wait('!!document.querySelector('+json.dumps('.st-key-executive_'+key+'_link a')+')')
            await click('.st-key-executive_'+key+'_link a');await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await asyncio.sleep(.4)
        async def tab(label,selector):
            await pointer('[...document.querySelectorAll("[role=tab]")].find(e=>e.textContent.includes('+json.dumps(label)+'))')
            await wait('!!document.querySelector('+json.dumps(selector)+')');await idle();await asyncio.sleep(.3)
        async def expand(label,opened=True):
            expr='[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes('+json.dumps(label)+'))'
            if await c.evaluate(expr+'.parentElement.open')!=opened:await c.evaluate(expr+'.click()')
            await asyncio.sleep(.1)
        async def fill(text):
            await c.evaluate("(()=>{let e=document.querySelector('.st-key-methodology_indicator_search input');e.focus();e.select()})()")
            await c.call('Input.insertText',text=text)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13,**({'text':'\r'} if kind=='keyDown' else {}))
        async def login(admin=False):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for sel,key in [('input[aria-label=Username]','username' if admin else 'executive_username'),('input[type=password]','password' if admin else 'executive_password')]:
                await c.evaluate('document.querySelector('+json.dumps(sel)+').focus()');await c.call('Input.insertText',text=secret[key])
            await click('[data-testid=stFormSubmitButton] button')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps('Unggah & Validasi Data' if admin else 'Beranda'));await idle()
        await size(1440,900);await c.call('Page.navigate',url=url);await login()
        await c.evaluate("window.__mmEvents=[];window.__mmListener=e=>window.__mmEvents.push(e.detail);window.addEventListener('bmt:motion',window.__mmListener)")
        await nav('methodology','Model & Metodologi')
        await wait("!!document.querySelector('.mm-guide-table')")
        if os.getenv('BMT_METHODOLOGY_PHASE')=='final-shots':
            for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await size(w,h,dpr)
                if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
                await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
                await full(f'final-guide-{w}-full',w,h,dpr)
                assert await c.evaluate("document.querySelector('[data-testid=stMain]').scrollWidth===document.querySelector('[data-testid=stMain]').clientWidth")
                button=await c.evaluate("(()=>{let p=document.querySelector('[data-testid=stDownloadButton] button p');return {font:getComputedStyle(p).fontSize,clipped:p.scrollWidth>p.clientWidth}})()")
                assert not button['clipped'],button
            await size(1440,900)
            await expand('Fitur, preprocessing dan sumber bukti');await wait("!!document.querySelector('.mm-features')");await idle();await asyncio.sleep(.25)
            await full('final-model-detail-1440-full',1440,900,1)
            await tab('Evaluasi Model','.mm-evaluation-table');await full('final-evaluation-1440-full',1440,900,1)
            await expand('Konfigurasi per algoritma');await wait("!!document.querySelector('.mm-configuration')");await idle()
            await full('final-evaluation-detail-1440-full',1440,900,1)
            await tab('Data & Definisi','.mm-definition-table');await full('final-definitions-1440-full',1440,900,1)
            await expand('Memahami tanggal laporan');await wait("!!document.querySelector('.mm-dates')");await idle()
            await full('final-data-detail-1440-full',1440,900,1)
            (output/'final-shots.json').write_text(json.dumps(dict(viewports=3,header_label_unclipped=True,rendered_from_original_app=True)))
            print('Final current-code guide/details captured; download label is fully visible.');return
        if os.getenv('BMT_METHODOLOGY_PHASE')=='links-diagnostic':
            links=await c.evaluate("[...document.querySelectorAll('.st-key-methodology_links a')].map(e=>({text:e.textContent,href:e.getAttribute('href')}))")
            (output/'links-diagnostic.json').write_text(json.dumps(links,indent=2));print('Native contextual link destinations inspected.');return
        if os.getenv('BMT_METHODOLOGY_PHASE')=='focus':
            await c.evaluate("document.querySelector('[role=tab]').focus()")
            result=await c.evaluate("(()=>{let s=getComputedStyle(document.activeElement);return {shadow:s.boxShadow,outline:s.outline}})()")
            (output/'focus-styles.json').write_text(json.dumps(result));print('Tab focus style measured.');return
        resuming=os.getenv('BMT_METHODOLOGY_PHASE')=='remaining'
        report=json.loads((output/'browser-progress.json').read_text()) if resuming else {'viewports':[]}
        ratios=[]
        sizes=[] if resuming else [(1366,768,1),(1440,900,1),(982,776,1.25)]
        for w,h,dpr in sizes:
            await size(w,h,dpr)
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):await click('button[aria-label="Expand sidebar"]')
            await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            await tab('Penggunaan Skor','.mm-guide-table')
            assert not await c.evaluate("!!document.querySelector('.mm-evaluation-table,.mm-definition-table,[aria-label=\"Status bukti model\"]')")
            await full(f'guide-{w}-full',w,h,dpr)
            await expand('Fitur, preprocessing dan sumber bukti');await wait("!!document.querySelector('[aria-label=\"Status bukti model\"]')");await idle()
            assert not await c.evaluate("document.querySelector('.st-key-methodology_features').textContent.includes('models/')")
            await full(f'model-details-{w}-full',w,h,dpr)
            await expand('Fitur, preprocessing dan sumber bukti',False);await wait("!document.querySelector('[aria-label=\"Status bukti model\"]')")
            await tab('Evaluasi Model','.mm-evaluation-table')
            assert await c.evaluate("document.querySelectorAll('.mm-evaluation-table .mm-missing').length===25")
            assert not await c.evaluate("!!document.querySelector('[aria-label=\"Konfigurasi belum terverifikasi\"]')")
            await full(f'evaluation-{w}-full',w,h,dpr)
            await expand('Konfigurasi per algoritma');await wait("!!document.querySelector('[aria-label=\"Konfigurasi belum terverifikasi\"]')");await idle()
            await full(f'configuration-{w}-full',w,h,dpr)
            await expand('Konfigurasi per algoritma',False);await wait("!document.querySelector('[aria-label=\"Konfigurasi belum terverifikasi\"]')")
            for label in ('Cara membaca metrik','Prosedur dan keterbatasan'):
                await expand(label);await idle();await asyncio.sleep(.2);await expand(label,False)
            for mode in ('Data Uji','Uji Temporal','OOF Training'):
                await pointer('[...document.querySelectorAll(".st-key-methodology_evaluation_choice button")].find(e=>e.textContent.includes('+json.dumps(mode)+'))')
                await wait('[...document.querySelectorAll(".st-key-methodology_evaluation_choice button")].some(e=>e.textContent.includes('+json.dumps(mode)+')&&e.getAttribute("aria-checked")==="true")');await idle();await asyncio.sleep(.1)
                assert await c.evaluate("document.querySelectorAll('.mm-evaluation-table .mm-missing').length===25")
            await tab('Data & Definisi','.mm-definition-table')
            assert not await c.evaluate("!!document.querySelector('.mm-guide-table,.mm-evaluation-table,.mm-dates')")
            await full(f'definitions-{w}-full',w,h,dpr)
            for label,key in [('Memahami tanggal laporan','dates'),('Bagaimana data diolah?','pipeline'),('Ketentuan membaca hasil','limits')]:
                await expand(label);await idle();await asyncio.sleep(.25)
                if key=='dates':await wait("!!document.querySelector('.mm-dates')");await full(f'dates-{w}-full',w,h,dpr)
                await expand(label,False)
            # Actual keyboard interaction, including tab navigation and scrollable table.
            await c.evaluate("document.querySelector('[role=tab][aria-selected=true]').focus()")
            for key,vk in [('ArrowLeft',37),('Enter',13)]:
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key=key,code=key,windowsVirtualKeyCode=vk)
            await wait("!!document.querySelector('.mm-evaluation-table')");await idle()
            await c.evaluate("document.querySelector('.mm-table-scroll').focus()")
            assert await c.evaluate("getComputedStyle(document.activeElement).outlineStyle==='solid'")
            colors=await c.evaluate("[...document.querySelectorAll('.st-key-methodology_redesign *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!e.closest('[data-testid=stIconMaterial]')&&getComputedStyle(e).display!=='none').map(e=>({color:getComputedStyle(e).color,bgs:[...function*(n){for(;n;n=n.parentElement)yield getComputedStyle(n).backgroundColor}(e)]}))")
            for sample in colors:
                bg=[255,255,255,1]
                for raw in reversed(sample['bgs']):bg=blend(rgba(raw),bg)
                light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
                ratio=(light+.05)/(dark+.05);assert ratio>=4.5,sample;ratios.append(ratio)
            await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            visible=await c.evaluate("(()=>{let l=document.querySelector('.bmt-brand img'),r=l.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===l})()")
            geometry=await c.evaluate("({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.querySelector('[data-testid=stMain]').scrollWidth-document.querySelector('[data-testid=stMain]').clientWidth,font:getComputedStyle(document.querySelector('.mm-summary')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter')})")
            assert visible and geometry['fontLoaded'] and geometry['overflow']<=1;report['viewports'].append(geometry)
            report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
            (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
        if not (resuming and report.get('public_download')):
            await size(982,776,1.25)
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
            await c.evaluate("document.querySelector('[role=tab][aria-selected=true]').focus()")
            focus=await c.evaluate("(()=>{let s=getComputedStyle(document.activeElement);return {shadow:s.boxShadow,outline:s.outlineStyle,color:s.outlineColor}})()")
            assert focus==dict(shadow='none',outline='solid',color='rgb(22, 119, 107)'),focus
            report['keyboard_teal_focus']=focus
            await full('final-guide-982-full',982,776,1.25)
            await tab('Data & Definisi','.mm-definition-table')
            await fill('TINGKAT KETERLAMBATAN HISTORIS');await wait("document.querySelectorAll('.mm-definition-table tbody tr').length===1")
            await fill('NO_MATCH_123');await wait("!document.querySelector('.mm-definition-table')")
            await fill('NPF');expected=len(filter_definitions('NPF'));await wait('document.querySelectorAll(".mm-definition-table tbody tr").length==='+str(expected))
            await fill('');await wait('document.querySelectorAll(".mm-definition-table tbody tr").length==='+str(len(filter_definitions())))
            report['definition_search']=True
            (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
            await tab('Penggunaan Skor','.mm-guide-table')
            count=len(await c.evaluate('window.__mmEvents'))
            await expand('Fitur, preprocessing dan sumber bukti');await wait("!!document.querySelector('.mm-features')");await idle();await asyncio.sleep(.3)
            starts=[e for e in (await c.evaluate('window.__mmEvents'))[count:] if e['phase']=='start']
            assert not any(e['kind']=='panel' for e in starts)
            assert all(e['kind']=='detail' for e in starts)
            assert not await c.evaluate("[...document.querySelectorAll('.mm-evaluation-table [data-bmt-count],.mm-guide-table tr')].some(e=>e.getAnimations().length>0)")
            await expand('Fitur, preprocessing dan sumber bukti',False)
            downloads=output/'downloads';downloads.mkdir(exist_ok=True)
            artifact=downloads/'model-metodologi.md'
            if artifact.exists():artifact.unlink() # This harness's prior public download only.
            await c.call('Browser.setDownloadBehavior',behavior='allow',downloadPath=str(downloads.resolve()))
            await click('[data-testid=stDownloadButton] button')
            for _ in range(100):
                if (downloads/'model-metodologi.md').exists():break
                await asyncio.sleep(.05)
            assert (downloads/'model-metodologi.md').read_text(encoding='utf-8')==public_documentation()
            report['public_download']=True
            (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
        for key,title in [('quality','Kualitas Portofolio'),('monitoring','Pemantauan & Prioritas'),('simulation','Simulasi Jadwal')]:
            await click('.st-key-methodology_links a[href="'+{'quality':'kualitas-portofolio','monitoring':'pemantauan','simulation':'simulasi-jadwal'}[key]+'"]')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps(title));await idle();await nav('methodology','Model & Metodologi');await tab('Penggunaan Skor','.mm-guide-table')
        report['contextual_links']=True
        (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
        await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
        await nav('home','Beranda');await c.evaluate('window.__mmEvents=[]');await nav('methodology','Model & Metodologi')
        await expand('Fitur, preprocessing dan sumber bukti');await wait("!!document.querySelector('.mm-features')");await idle()
        assert not any(e['phase']=='start' for e in await c.evaluate('window.__mmEvents'));report['reduced_motion']=True
        await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='no-preference')])
        report['regression']={}
        for key,title,kind in [('home','Beranda','vertical'),('quality','Kualitas Portofolio','donut'),('history_trends','Riwayat & Tren','panel')]:
            await c.evaluate('window.__mmEvents=[]');await nav(key,title)
            assert any(e['phase']=='start' and e['kind']==kind for e in await c.evaluate('window.__mmEvents'))
            assert not await c.evaluate("!!document.querySelector('.st-key-methodology_redesign')")
            report['regression'][key]=True
        await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
        assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-methodology_redesign')")
        await photo('login-isolation');await login(admin=True)
        assert not await c.evaluate("!!document.querySelector('.st-key-executive_methodology_link')")
        await c.call('Page.navigate',url=url+'/model-metodologi');await asyncio.sleep(.7);await idle()
        assert not await c.evaluate("!!document.querySelector('.mm-summary,.mm-guide-table')")
        if ratios:report['contrast']=dict(samples=len(ratios),minimum=min(ratios))
        report.update(lazy_details=True,admin_direct_denied=True,ordinary_rerun_no_replay=True)
        (output/'browser.json').write_text(json.dumps(report,indent=2));print('Methodology tabs, lazy details, search/download, links, three viewports and role checks passed.')


if __name__=='__main__':driver.check=check;driver.main()
