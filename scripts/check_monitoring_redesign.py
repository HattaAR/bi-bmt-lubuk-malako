"""Actual app.py monitoring redesign checks; synthetic login only, no auth bypass."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


async def check(ws_url,url,output,check_feedback=False):
    private=json.loads((ROOT/'tests/.monitoring-redesign-secret.json').read_text())
    phase=os.getenv('BI_BMT_MONITOR_PHASE','before')
    async with connect(ws_url,max_size=24000000) as ws:
        c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True)
        c.session=attached['sessionId'];await c.call('Page.enable');await c.call('Page.bringToFront')
        async def wait(expression):
            for _ in range(500):
                if await c.evaluate(expression):return
                await asyncio.sleep(.025)
            raise AssertionError(expression)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps(title))
            await idle();await asyncio.sleep(.85)
        async def size(w,h,dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await asyncio.sleep(.25)
        async def close():
            await c.evaluate("[...document.querySelectorAll('[role=dialog] button')].find(e=>e.textContent.includes('Kembali ke daftar')).click()")
            await wait("!document.querySelector('[role=dialog]')");await idle()
        await size(1440,900)
        await c.call('Page.navigate',url=url);await wait("!!document.querySelector('input[type=password]')");await idle()
        for selector,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            await c.call('Input.insertText',text=private[key])
        await click('[data-testid=stFormSubmitButton] button');await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(1.05)
        async def geometry(selector):
            return await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+'),r=e.getBoundingClientRect(),s=getComputedStyle(e);return {width:r.width,height:r.height,font:s.fontFamily,fontSize:s.fontSize,background:s.backgroundColor}})()')
        report={'phase':phase,'home':await geometry('.st-key-executive_composition')}
        await photo(phase+'-home')
        await nav('quality','Kualitas Portofolio');report['quality']=await geometry('.qp-composition');await photo(phase+'-quality')
        await nav('monitoring','Pemantauan & Prioritas');await wait('document.querySelectorAll(".pm-table button[data-detail]").length===10')
        await photo(phase+'-list')
        await click('.pm-table button[data-detail]');await wait("!!document.querySelector('.pm-detail-summary')");await idle()
        report['dialog']=await c.evaluate("(()=>{let d=document.querySelector('[role=dialog]');return {html:d.outerHTML.slice(0,950),parents:[...function*(e){for(let n=0;e&&n<4;n++,e=e.parentElement)yield {tag:e.tagName,cls:e.className,attrs:[...e.attributes].map(a=>[a.name,a.value]),animation:getComputedStyle(e).animation,transition:getComputedStyle(e).transition}}(d)]}})()")
        await asyncio.sleep(.3);await photo(phase+'-detail');await close()
        (output/(phase+'.json')).write_text(json.dumps(report,indent=2))
        if phase=='before':print('Actual-app baseline list/detail and Home/Quality captured.');return
        try:await exercise(c,wait,idle,click,photo,nav,size,close,report,output,private)
        finally:(output/'latest-progress.json').write_text(json.dumps(report,indent=2))


async def exercise(c,wait,idle,click,photo,nav,size,close,report,output,private):
    cfg=json.loads((output/'fixture.json').read_text())
    from tests.mysql_support import get_test_connection
    from src.database.monitoring import get_monitoring
    from src.ui.shared.formatters import number,rupiah
    factory=lambda:get_test_connection(database=cfg['database'])
    baseline=json.loads((output/'before.json').read_text())
    assert report['home']==baseline['home'] and report['quality']==baseline['quality'],'Shared page geometry/style changed'
    async def settle(**args):
        expected=get_monitoring(connection_factory=factory,**args)
        codes=[r['financing_code'] for r in expected['rows']]
        await wait('JSON.stringify([...document.querySelectorAll(".pm-table button[data-detail]")].map(e=>e.dataset.detail))==='+json.dumps(json.dumps(codes,separators=(',',':'))))
        await idle()
        actual=await c.evaluate("({summary:document.querySelector('.pm-scope-summary').textContent,table:document.querySelector('.pm-table').textContent,titles:[...document.querySelectorAll('.pm-scope-summary b')].map(e=>e.title)})")
        assert number(expected['summary']['contracts'])+' kontrak' in actual['summary'],actual
        assert [rupiah(expected['summary'][k]) for k in ('outstanding_principal','overdue_principal')]==actual['titles']
        assert str(expected['summary']['contracts_with_arrears'])+' menunggak' in actual['summary']
        assert str(expected['summary']['npf_contracts'])+' KL/D/M' in actual['summary']
        for row in expected['rows']:
            assert rupiah(row['outstanding_principal']) in actual['table'] and rupiah(row['overdue_principal']) in actual['table']
        return expected
    async def choose(label,text):
        selector='[role=combobox][aria-label='+json.dumps(label)+']'
        await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center"})')
        # Let the scroll event settle before opening: React Aria dismisses open
        # popovers on ancestor scroll. A real user scroll and click are separate.
        await c.evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
        point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(selector)+').closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
        for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
        if label=='Baris per halaman':
            await asyncio.sleep(.2);await photo('pagination-diagnostic')
            diag=await c.evaluate("(()=>{let e=document.querySelector('[role=combobox][aria-label=\"Baris per halaman\"]');let r=e.getBoundingClientRect();return {html:e.closest('.st-key-monitor_pagination').outerHTML,position:{x:r.x,y:r.y,width:r.width,height:r.height},expanded:e.getAttribute('aria-expanded'),options:document.querySelectorAll('[role=option]').length,lists:document.querySelectorAll('[role=listbox]').length,active:document.activeElement?.outerHTML}})()")
            (output/'pagination-diagnostic.json').write_text(json.dumps(diag,indent=2))
        await wait('document.querySelectorAll("[role=option]").length>0')
        await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps(text)+')).click()')
    async def search(text):
        await c.evaluate("(()=>{let e=document.querySelector('input[aria-label=\"Cari kode pembiayaan\"]');e.focus();e.select()})()")
        await c.call('Input.insertText',text=text)
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
    async def reset():
        await c.evaluate("[...document.querySelectorAll('.st-key-monitor_filters button')].find(e=>e.textContent.includes('Reset filter')).click()")
        return await settle()
    async def scope(all_data):
        await c.evaluate('[...document.querySelectorAll(".st-key-monitor_tabs [role=radio]")].find(e=>e.textContent==='+json.dumps('Semua Pembiayaan' if all_data else 'Perlu Ditinjau')+').click()')
    async def page_next():
        await c.evaluate("[...document.querySelectorAll('.st-key-monitor_pagination button')].find(e=>e.textContent.includes('Berikutnya')).click()")
    report['checks']={};report['views']=[]
    if os.getenv('BI_BMT_MONITOR_RESUME')=='final':
        await settle()
        await c.evaluate("window.__pmEvents=[];addEventListener('bmt:motion',e=>__pmEvents.push(e.detail))")
        await choose('Marketing','#'+str(cfg['marketing'][0]))
        await choose('Marketing','#'+str(cfg['marketing'][1]));await settle(marketing_id=cfg['marketing'][1])
        await choose('Baris per halaman','5');await settle(marketing_id=cfg['marketing'][1],page_size=5)
        await choose('Urutkan','Outstanding terbesar');await settle(marketing_id=cfg['marketing'][1],page_size=5,sort='outstanding_desc')
        await reset()
        assert not any(e['phase']=='start' for e in await c.evaluate('__pmEvents'))
        report['rapid_controls_final']=True
        for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                await click('button[aria-label="Expand sidebar"]')
            await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            assert await c.evaluate("document.querySelector('[data-testid=stMain]').scrollWidth<=document.querySelector('[data-testid=stMain]').clientWidth+1")
            await photo('list-'+str(w))
            await c.evaluate("document.querySelector('.st-key-monitor_pagination').scrollIntoView({block:'end'})")
            await photo('list-bottom-'+str(w))
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            await click('.pm-table button[data-detail]');await wait("!!document.querySelector('.pm-detail-summary')");await idle();await asyncio.sleep(.3)
            await photo('detail-'+str(w))
            await c.evaluate("document.querySelector('[role=dialog]').scrollTo(0,9999)")
            await photo('detail-bottom-'+str(w))
            await close()
            height=await c.evaluate("document.querySelector('[data-testid=stMain]').scrollHeight")
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            await size(w,max(h,height+20),dpr);await photo('list-full-'+str(w))
        (output/'controls-browser-final.json').write_text(json.dumps(report,indent=2))
        print('Final rapid filter/default controls and list/detail screenshots verified.')
        return
    if os.getenv('BI_BMT_MONITOR_RESUME')=='remaining':
        report.update(json.loads((output/'functional-progress.json').read_text()))
        await c.evaluate("window.__pmEvents=[];addEventListener('bmt:motion',e=>__pmEvents.push(e.detail))")
        # Recover unsaved measurement fields after the leaf-font probe failed;
        # retain the completed interaction checks/screenshots rather than repeat.
        for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await size(w,h,dpr)
            view=await c.evaluate("(()=>{let q=s=>document.querySelector(s),m=q('[data-testid=stMain]'),r=q('.pm-table-scroll').getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth-m.clientWidth,tableRight:r.right,columns:document.querySelectorAll('.pm-table th').length,font:getComputedStyle(q('.pm-table')).fontFamily}})()")
            assert view['overflow']<=1 and view['tableRight']<=w+1 and view['columns']==8,view
            report['views'].append(view)
        await size(1440,900)
        await remaining_checks(c,wait,idle,click,photo,nav,settle,report,output,cfg,factory,private)
        return
    await settle()
    await c.evaluate("window.__pmEvents=[];addEventListener('bmt:motion',e=>__pmEvents.push(e.detail))")
    if not os.getenv('BI_BMT_MONITOR_RESUME'):
        await nav('home','Beranda');await c.evaluate('window.__pmEvents=[]')
        await click('.st-key-executive_monitoring_link a');await settle();await asyncio.sleep(.35)
        assert any(e['kind']=='panel' and e['phase']=='start' for e in await c.evaluate('__pmEvents'))
        await choose('Marketing','#'+str(cfg['marketing'][0]));await settle(marketing_id=cfg['marketing'][0])
        await choose('Sektor','#'+str(cfg['sectors'][1]));await settle(marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][1])
        await choose('Kolektibilitas','Kolektibilitas KL/D/M')
        await settle(marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][1],collectibility='NPF')
        await choose('Tunggakan Pokok','Memiliki tunggakan pokok')
        await settle(marketing_id=cfg['marketing'][0],sector_id=cfg['sectors'][1],collectibility='NPF',condition='arrears')
        await reset();await scope(True);all_result=await settle(scope='all')
        code=all_result['rows'][0]['financing_code']
        await search(code.lower());await settle(scope='all',search=code.lower())
        await search('TIDAK-ADA');await settle(scope='all',search='TIDAK-ADA')
        assert await c.evaluate("!![...document.querySelectorAll('[data-testid=stAlert]')].find(e=>e.textContent.includes('Tidak ada'))")
        await photo('empty');await reset();await scope(True);await settle(scope='all')
        await choose('Urutkan','Outstanding terbesar');await settle(scope='all',sort='outstanding_desc')
        report['ordering']=[]
        for sort,text in [('maturity_asc','Tanggal jatuh tempo paling awal'),('maturity_desc','Tanggal jatuh tempo paling akhir')]:
            await choose('Urutkan',text)
            combined=[]
            for page in (1,2,3):
                part=await settle(scope='all',sort=sort,page=page)
                combined.extend(r['financing_code'] for r in part['rows'])
                if page<3:await page_next()
            expected=get_monitoring(scope='all',sort=sort,page_size=50,connection_factory=factory)
            assert combined==[r['financing_code'] for r in expected['rows']]
            valid=[r['maturity_date'] for r in expected['rows'] if r['maturity_date'] is not None]
            assert valid==sorted(valid,reverse=sort=='maturity_desc')
            assert all(r['maturity_date'] is None for r in expected['rows'][len(valid):])
            report['ordering'].append(dict(sort=sort,rows=len(combined),valid_dates=len(valid)))
        (output/'ordering-progress.json').write_text(json.dumps(report,indent=2))
    else:
        report['ordering']=json.loads((output/'ordering-progress.json').read_text())['ordering']
        report['reused_ordering_evidence']='ordering-progress.json'
        await scope(True);await settle(scope='all')
        await choose('Urutkan','Tanggal jatuh tempo paling akhir');await settle(scope='all',sort='maturity_desc')
    # Non-default filter/search/sort/page state must survive closing the modal.
    await choose('Marketing','#'+str(cfg['marketing'][0]));await settle(scope='all',sort='maturity_desc',marketing_id=cfg['marketing'][0])
    await search('PB-');await settle(scope='all',sort='maturity_desc',marketing_id=cfg['marketing'][0],search='PB-')
    await choose('Baris per halaman','5');await settle(scope='all',sort='maturity_desc',marketing_id=cfg['marketing'][0],search='PB-',page_size=5)
    await page_next();part=await settle(scope='all',sort='maturity_desc',marketing_id=cfg['marketing'][0],search='PB-',page_size=5,page=2)
    await c.evaluate("window.__pmTable=document.querySelector('.pm-table');window.__pmBefore={summary:document.querySelector('.pm-scope-summary').textContent,codes:[...document.querySelectorAll('.pm-table button[data-detail]')].map(e=>e.dataset.detail),inputs:[...document.querySelectorAll('.st-key-monitor_filters input')].map(e=>e.value)};window.__pmEvents=[]")
    await click('.pm-table button[data-detail]');await wait("!!document.querySelector('.pm-detail-summary')");await idle();await asyncio.sleep(.3)
    assert await c.evaluate('window.__pmEvents.some(e=>e.kind==="detail"&&e.phase==="start")')
    shown=await c.evaluate("document.querySelector('.pm-detail-heading code').textContent")
    assert shown==part['rows'][0]['financing_code']
    await close()
    assert await c.evaluate("window.__pmTable===document.querySelector('.pm-table')&&JSON.stringify(__pmBefore)===JSON.stringify({summary:document.querySelector('.pm-scope-summary').textContent,codes:[...document.querySelectorAll('.pm-table button[data-detail]')].map(e=>e.dataset.detail),inputs:[...document.querySelectorAll('.st-key-monitor_filters input')].map(e=>e.value)})")
    await settle(scope='all',sort='maturity_desc',marketing_id=cfg['marketing'][0],search='PB-',page_size=5,page=2)
    # Filters/pagination must not replay entry animation or touch rows one by one.
    assert not any(e['phase']=='start' and e['kind']!='detail' for e in await c.evaluate('__pmEvents'))
    await reset()
    (output/'functional-progress.json').write_text(json.dumps(report,indent=2))
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
            await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        view=await c.evaluate("(()=>{let q=s=>document.querySelector(s),r=e=>{let a=e.getBoundingClientRect();return {x:a.x,y:a.y,width:a.width,height:a.height,right:a.right}},m=q('[data-testid=stMain]'),logo=q('.bmt-brand img'),l=logo.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:m.scrollWidth-m.clientWidth,sidebar:r(q('[data-testid=stSidebar]')),logoVisible:document.elementFromPoint(l.x+l.width/2,l.y+l.height/2)===logo,menus:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length,title:r(q('.pm-list-title')),summary:r(q('.pm-scope-summary')),table:r(q('.pm-table-scroll')),columns:document.querySelectorAll('.pm-table thead th').length,numericAlign:[...document.querySelectorAll('.pm-table tbody tr:first-child td')].slice(3,5).map(e=>getComputedStyle(e).textAlign),font:getComputedStyle(q('.pm-table')).fontFamily}})()")
        assert view['overflow']<=1 and view['logoVisible'] and view['menus']==9 and view['columns']==8 and view['numericAlign']==['right','right'],view
        assert view['summary']['y']>=view['title']['y']+view['title']['height'],view
        assert view['table']['right']<=w+1,view
        report['views'].append(view)
        await photo('list-'+str(w))
        await c.evaluate("document.querySelector('.st-key-monitor_pagination').scrollIntoView({block:'end'})")
        await photo('list-bottom-'+str(w))
        assert await c.evaluate("[...document.querySelectorAll('.st-key-monitor_pagination button p')].every(e=>e.scrollWidth<=e.clientWidth+1)")
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        await click('.pm-table button[data-detail]');await wait("!!document.querySelector('.pm-detail-summary')");await idle();await asyncio.sleep(.3)
        assert await c.evaluate("(()=>{let d=document.querySelector('[role=dialog]');return d.scrollWidth<=d.clientWidth+1&&d.getBoundingClientRect().right<=innerWidth})()")
        await photo('detail-'+str(w))
        await close()
        await click('button[aria-label="Collapse sidebar"]');await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await click('button[aria-label="Expand sidebar"]');await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        height=await c.evaluate("document.querySelector('[data-testid=stMain]').scrollHeight")
        await size(w,max(h,height+20),dpr);await photo('list-full-'+str(w))
    await size(1440,900)
    await click('.pm-table button[data-detail]');await wait("!!document.querySelector('.pm-detail-summary')");await idle();await asyncio.sleep(.25)
    code=await c.evaluate("document.querySelector('.pm-detail-heading code').textContent")
    await c.evaluate("[...document.querySelectorAll('[role=dialog] button')].find(e=>e.textContent.includes('Simulasikan Pokok')).click()")
    await wait("document.querySelector('h1')?.textContent==='Simulasi Jadwal'");await idle()
    assert await c.evaluate('document.querySelector(".sm-contract").textContent.includes('+json.dumps(code)+')')
    await nav('monitoring','Pemantauan & Prioritas');await settle()
    # Reduced-motion: no JS data/entry animation; native modal exit disabled too.
    await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
    await c.evaluate('window.__pmEvents=[]');await click('.pm-table button[data-detail]')
    await wait("!!document.querySelector('.pm-detail-summary')");await idle()
    assert not any(e['phase']=='start' for e in await c.evaluate('__pmEvents'))
    await close();await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'no-preference'}])
    await remaining_checks(c,wait,idle,click,photo,nav,settle,report,output,cfg,factory,private)


async def remaining_checks(c,wait,idle,click,photo,nav,settle,report,output,cfg,factory,private):
    from check_workspace_polish import rgba,blend,luminance
    from types import SimpleNamespace
    from tests.test_active_kpis import ActiveKPIMySQLTests
    await c.call('DOM.enable');await c.call('CSS.enable');await c.evaluate('document.fonts.ready')
    doc=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=doc['root']['nodeId'],selector='h1')
    fonts=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
    assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in fonts)
    report['font']=fonts
    icons=await c.evaluate("[...document.querySelectorAll('.st-key-monitor_tabs [data-testid=stPopover] span')].filter(e=>e.children.length===0&&['info','expand_more'].includes(e.textContent.trim())).map(e=>getComputedStyle(e).fontFamily)")
    assert icons and all('Material' in font for font in icons),icons
    colors=await c.evaluate("[...document.querySelectorAll('.pm-list-title,.pm-scope-summary,.pm-scope-summary small,.pm-table th,.pm-table td,.pm-table td strong,.pm-table .bmt-category,.pm-table button,.pm-table-footer,.st-key-monitor_filters label p,.st-key-monitor_pagination p')].map(e=>{let b=[],n=e;while(n){b.unshift(getComputedStyle(n).backgroundColor);n=n.parentElement}let s=getComputedStyle(e);return {color:s.color,backgrounds:b,size:parseFloat(s.fontSize),weight:Number(s.fontWeight)}})")
    ratios=[]
    for sample in colors:
        bg=[255,255,255,1]
        for color in sample['backgrounds']:bg=blend(rgba(color),bg)
        light,dark=sorted((luminance(bg),luminance(blend(rgba(sample['color']),bg))),reverse=True)
        ratio=(light+.05)/(dark+.05)
        assert ratio>=4.5,sample
        ratios.append(ratio)
    report['contrast']={'samples':len(ratios),'minimum':min(ratios)}
    # Keyboard open/escape with finite frame samples of the existing controller.
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
    await c.evaluate("document.querySelector('.pm-table button[data-detail]').focus();window.__pmEvents=[]")
    focus=await c.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    assert focus=='solid',focus
    await photo('keyboard-focus')
    await c.call('Input.dispatchKeyEvent',type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13,text='\r')
    await c.call('Input.dispatchKeyEvent',type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await wait("!!document.querySelector('[data-bmt-monitor-detail]')")
    frames=[]
    for index in range(7):
        state=await c.evaluate("({at:performance.now(),opacity:getComputedStyle(document.querySelector('.st-key-monitor_detail_body')).opacity,transform:getComputedStyle(document.querySelector('.st-key-monitor_detail_body')).transform})")
        frames.append(state);await photo(f'detail-motion-{index}');await asyncio.sleep(.025)
    events=await c.evaluate('__pmEvents')
    assert any(e['kind']=='detail' and e['phase']=='start' for e in events) and any(e['kind']=='detail' and e['phase']=='end' for e in events),events
    assert all(e['kind']=='detail' for e in events),events
    (output/'detail-motion.json').write_text(json.dumps(dict(events=events,frames=frames),indent=2))
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Escape',code='Escape',windowsVirtualKeyCode=27)
    await wait("!document.querySelector('[role=dialog]')");await idle();await settle()
    # Old code from the rendered list must be rejected after a test-only publication change.
    old_code=await c.evaluate("document.querySelector('.pm-table button[data-detail]').dataset.detail")
    ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),[('L','100','90','0',0,0)])
    await click('.pm-table button[data-detail]');await wait("!!document.querySelector('[role=dialog]')")
    await wait("document.querySelector('[role=dialog]').textContent.includes('Versi publikasi telah berubah')")
    assert not await c.evaluate("!!document.querySelector('.pm-detail-summary')")
    await photo('stale-detail')
    await c.evaluate("[...document.querySelectorAll('[role=dialog] button')].find(e=>e.textContent.includes('Kembali ke daftar')).click()")
    await wait("!document.querySelector('[role=dialog]')");await idle()
    await click('.st-key-executive_account button');await wait("!!document.querySelector('input[type=password]')");await idle()
    assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-monitor_redesign')")
    await photo('login-isolation')
    for selector,key in [('input[aria-label=Username]','username'),('input[type=password]','password')]:
        await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=private[key])
    await click('[data-testid=stFormSubmitButton] button');await wait("document.querySelector('h1')?.textContent==='Unggah & Validasi Data'");await idle()
    assert not await c.evaluate("!!document.querySelector('.st-key-executive_monitoring_link,.pm-table,.st-key-monitor_redesign')")
    report['checks'].update(service_totals=True,filter_search_reset=True,scope_both=True,deterministic_null_last=True,
           pagination=True,detail_state_and_dom_retained=True,simulation_handoff=True,stale_detail_denied=True,
           keyboard_and_escape=True,sidebar_viewports=True,overflow=False,reduced_motion=True,
           no_row_cascade=True,home_quality_regression=True,logout_login_css_isolation=True,admin_no_executive_access=True)
    (output/'browser-final.json').write_text(json.dumps(report,indent=2))
    print('Actual-app Monitoring data/state/detail/Simulation/access and three PC viewports verified.')


async def safe_check(ws_url,*args):
    try:await check(ws_url,*args)
    finally:
        async with connect(ws_url) as ws:await ws.send(json.dumps({'id':999,'method':'Browser.close'}))


if __name__=='__main__':driver.check=safe_check;driver.main()
