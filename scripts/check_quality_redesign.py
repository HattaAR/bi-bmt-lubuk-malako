"""Quality redesign evidence through app.py and real synthetic authentication."""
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
    private=json.loads((ROOT/'tests'/('.'+output.name+'-secret.json')).read_text())
    phase=os.getenv('BI_BMT_QUALITY_PHASE','before')
    async with connect(ws_url,max_size=24000000) as ws:
        c=driver.CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True)
        c.session=attached['sessionId'];await c.call('Page.enable');await c.call('Page.bringToFront')
        async def wait(expr):
            for _ in range(500):
                if await c.evaluate(expr):return
                await asyncio.sleep(.03)
            raise AssertionError(expr)
        async def idle():
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def shot(name):
            image=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(image['data']))
        async def size(w,h,dpr):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
        async def choose(index,identifier=None):
            await c.evaluate(f'document.querySelectorAll(".st-key-executive_filters [role=combobox]")[{index}].focus()')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
            await wait('document.querySelectorAll("[role=option]").length>0')
            if identifier is None:await click('[role=option]')
            else:
                await c.evaluate('([...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes('+json.dumps('#'+str(identifier))+'))).click()')
        async def reset():
            await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(e=>e.textContent.includes('Reset filter')).click()")
        async def metric(index):await click(f'.st-key-quality_composition_basis button:nth-child({index+1})')
        async def nav(key,title):
            await click('.st-key-executive_'+key+'_link a')
            await wait('document.querySelector("h1")?.textContent==='+json.dumps(title))
            await idle();await asyncio.sleep(1.2)
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url)
        await wait("!!document.querySelector('input[type=password]')");await idle()
        for selector,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            await c.call('Input.insertText',text=private[key])
        await click('[data-testid=stFormSubmitButton] button')
        await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(1.3)
        report={'phase':phase,'home':await c.evaluate("(()=>{let e=document.querySelector('.home-plot'),s=document.querySelector('[data-testid=stSidebar]');return {plot:{width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height},sidebar:s.getBoundingClientRect().width,font:getComputedStyle(e).fontFamily}})()")}
        await shot(phase+'-home-1440')
        await nav('quality','Kualitas Portofolio')
        await shot(phase+'-quality-1440')
        (output/(phase+'.json')).write_text(json.dumps(report,indent=2))
        if phase=='before':print('Baseline actual-app Home and Quality captured.');return
        baseline=output/'before.json' if (output/'before.json').exists() else output.parent/'before.json'
        assert report['home']==json.loads(baseline.read_text())['home'],'Home geometry/font changed'
        cfg=json.loads((output/'fixture.json').read_text())
        from tests.mysql_support import get_test_connection
        from src.database.active_kpis import get_active_kpis
        from src.ui.shared.formatters import rupiah,number,percent
        factory=lambda:get_test_connection(database=cfg['database'])
        report['checks']={};report['views']=[];report['traces']=[]
        async def consistent(marketing=None,sector=None):
            expected=get_active_kpis(connection_factory=factory,marketing_id=marketing,sector_id=sector)
            await idle();await asyncio.sleep(1.05)
            actual=await c.evaluate("({npf:document.querySelector('.qp-npf-value').textContent,center:document.querySelector('.qp-donut-total').title,table:document.querySelector('.qp-detail-table').textContent,circles:[...document.querySelectorAll('.qp-donut circle')].map(e=>({code:e.dataset.category,value:e.dataset.value,share:e.dataset.share,title:e.querySelector('title')?.textContent})),metric:document.querySelector('.qp-composition p').textContent})")
            assert percent(expected['kpis']['npf_percent']) in actual['npf'],actual
            count=actual['metric'].startswith('Jumlah Kontrak')
            total=expected['kpis']['active_contracts'] if count else expected['kpis']['outstanding_principal']
            assert actual['center']==(number(total)+' kontrak' if count else rupiah(total)),actual
            assert sum(float(x['value']) for x in actual['circles'])==float(total),actual
            for row in expected['composition']:
                if row['code']=='UNKNOWN' and not row['contracts']:continue
                assert rupiah(row['overdue_principal']) in actual['table'] and rupiah(row['outstanding_principal']) in actual['table']
                assert all(float(x['value'])>0 and x['title'] for x in actual['circles'])
            return actual
        await consistent()
        if os.getenv('BI_BMT_QUALITY_FINAL_ONLY')=='post':
            await c.evaluate("window.__qm=[];addEventListener('bmt:motion',e=>__qm.push(e.detail))")
            await metric(1);await consistent()
            assert await c.evaluate("document.querySelectorAll('.st-key-quality_metric button[aria-checked=true]').length===1&&document.querySelector('.st-key-quality_metric button[aria-checked=true]').textContent==='Outstanding'")
            assert not await c.evaluate("__qm.some(e=>e.phase==='start')")
            await c.evaluate("document.querySelector('.qp-donut circle[data-category=KL]').focus()")
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
            assert await c.evaluate("document.querySelector('.qp-detail-row[data-category=KL]').dataset.highlight==='true'")
            from check_workspace_polish import rgba,blend,luminance
            labels=await c.evaluate("[...document.querySelectorAll('.qp-legend-row,.qp-arrears-label,.qp-arrears-row>strong')].map(e=>{let n=e,b=[];while(n){b.unshift(getComputedStyle(n).backgroundColor);n=n.parentElement}return {opacity:getComputedStyle(e).opacity,color:getComputedStyle(e).color,backgrounds:b}})")
            ratios=[]
            for label in labels:
                assert label['opacity']=='1'
                background=[255,255,255,1]
                for color in label['backgrounds']:background=blend(rgba(color),background)
                light,dark=sorted((luminance(background),luminance(blend(rgba(label['color']),background))),reverse=True)
                ratios.append((light+.05)/(dark+.05))
            assert min(ratios)>=4.5
            await shot('highlight-final')
            await click('.qp-clear')
            old=await c.evaluate("document.querySelector('.qp-root').dataset.bmtSnapshot")
            await choose(0,cfg['marketing'][0])
            await wait("document.querySelector('.qp-root')?.dataset.bmtSnapshot!=="+json.dumps(old))
            assert await c.evaluate('BMTMotion.inspect().active>0')
            await choose(0,cfg['marketing'][1]);await consistent(cfg['marketing'][1])
            await reset();await consistent()
            report['post']={'single_metric_required':True,'no_animation_when_same_metric':True,'svg_keyboard_highlight':True,'rapid_filter_last_wins':True,'highlight_contrast_minimum':min(ratios)}
            (output/'post-final.json').write_text(json.dumps(report,indent=2))
            import check_home_recording as recording
            recording.RECORDING=output/'quality-motion.gif' if (output/'quality-motion.gif').exists() else output.parent/'quality-motion.gif'
            await recording.check(ws_url,url,output,False)
            print('Final selection callback, SVG keyboard, rapid filter and GIF playback verified.')
            return
        if os.getenv('BI_BMT_QUALITY_FINAL_ONLY')=='visual':
            await finish_visual(c,wait,idle,click,shot,nav,size,metric,consistent,report,cfg,factory,output)
            return
        await c.evaluate("window.__qm=[];addEventListener('bmt:motion',e=>__qm.push(e.detail));window.__samples=[]")
        frame_index=0;times=[]
        async def trace(label,action,record=False):
            nonlocal frame_index
            await c.evaluate('window.__qm=[];window.__t=performance.now()')
            old=await c.evaluate("document.querySelector('.qp-composition')?.dataset.bmtSnapshot")
            await action()
            samples=[];start=asyncio.get_running_loop().time()
            while asyncio.get_running_loop().time()-start<1.45:
                sample=await c.evaluate("(()=>{let r=document.querySelector('.qp-composition'),d=document.querySelector('[data-bmt-quality-donut]');return {at:performance.now()-__t,token:r?.dataset.bmtSnapshot,old:!!r?.closest('[data-stale=true]'),state:document.querySelector('[data-testid=stApp]').dataset.testScriptState,angle:d?getComputedStyle(d).getPropertyValue('--bmt-donut-progress'):null,numbers:[...document.querySelectorAll('.qp-root [data-bmt-count]')].map(e=>({value:e.querySelector('[aria-hidden=true]')?.textContent,final:e.dataset.bmtFinal})),active:window.BMTMotion?.inspect().active}})()")
                samples.append(sample)
                if record:
                    image=await c.call('Page.captureScreenshot',format='jpeg',quality=78,captureBeyondViewport=False)
                    (output/f'flow-{frame_index:03d}.jpg').write_bytes(base64.b64decode(image['data']))
                    times.append(await c.evaluate('performance.now()'));frame_index+=1
                await asyncio.sleep(.045)
            events=await c.evaluate('window.__qm')
            fresh=[s for s in samples if s.get('token') and s['token']!=old and not s['old']]
            ready=next((s['at'] for s in fresh if s['state']=='notRunning'),None)
            item=dict(label=label,events=events,samples=samples,content_ready_sample_ms=ready)
            report['traces'].append(item)
            (output/'browser-progress.json').write_text(json.dumps(report,indent=2))
            return item
        await nav('home','Beranda')
        async def enter():
            await click('.st-key-executive_quality_link a')
        entry=await trace('entry',enter,True);await consistent()
        assert any(e['phase']=='start' and e['kind']=='donut' for e in entry['events'])
        assert any(s['angle'] and 0<float(s['angle'].strip().removesuffix('deg'))<360 for s in entry['samples'])
        change=await trace('metric-contracts',lambda:metric(0),True);await consistent()
        assert {e['kind'] for e in change['events'] if e['phase']=='start'}=={'donut','number'},change['events']
        change=await trace('filter-marketing',lambda:choose(0,cfg['marketing'][0]),True)
        await consistent(cfg['marketing'][0])
        await choose(1,cfg['sectors'][1]);await consistent(cfg['marketing'][0],cfg['sectors'][1])
        await trace('reset',reset,True);await consistent()
        (output/'flow-times.json').write_text(json.dumps(times))
        if os.getenv('BI_BMT_QUALITY_FINAL_ONLY')=='record':
            (output/'recording-flow.json').write_text(json.dumps(report,indent=2))
            print('Final entry/metric/filter/reset frames recorded at actual capture intervals.')
            return
        if os.getenv('BI_BMT_QUALITY_FINAL_ONLY')=='1':
            await finish_visual(c,wait,idle,click,shot,nav,size,metric,consistent,report,cfg,factory,output)
            return
        # Local category actions must not rerun or alter authoritative totals.
        before=await c.evaluate("({npf:document.querySelector('.qp-npf-value').textContent,token:document.querySelector('.qp-root').dataset.bmtSnapshot,started:BMTMotion.inspect().started})")
        await click('.qp-legend-row[data-pick=KL]');await asyncio.sleep(.2)
        await c.evaluate("document.querySelector('.qp-legend-row[data-pick=KL]').focus()")
        focus=await c.evaluate("getComputedStyle(document.querySelector('.qp-legend-row[data-pick=KL]')).outlineStyle")
        assert focus=='solid',focus
        assert await c.evaluate("document.querySelector('.qp-detail-row[data-category=KL]').dataset.highlight==='true'")
        after=await c.evaluate("({npf:document.querySelector('.qp-npf-value').textContent,token:document.querySelector('.qp-root').dataset.bmtSnapshot,started:BMTMotion.inspect().started})")
        assert before==after
        await shot('highlight-keyboard');await click('.qp-clear')
        # Rapid real metric changes while the current reveal is still active.
        async def rapid():
            await metric(1)
            await wait("document.querySelector('.qp-composition p')?.textContent.startsWith('Outstanding')")
            assert await c.evaluate('BMTMotion.inspect().active>0')
            await metric(0)
        await trace('rapid-metric-last-wins',rapid);await consistent()
        for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await size(w,h,dpr);await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
                await click('button[aria-label="Expand sidebar"]')
            await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            await asyncio.sleep(.35)
            view=await c.evaluate("(()=>{let r=e=>{let a=e.getBoundingClientRect();return {x:a.x,y:a.y,width:a.width,height:a.height,right:a.right}},q=s=>document.querySelector(s),main=q('[data-testid=stMain]'),logo=q('.bmt-brand img'),l=logo.getBoundingClientRect();return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:main.scrollWidth-main.clientWidth,font:getComputedStyle(q('.qp-root')).fontFamily,fontLoaded:document.fonts.check('12px BmtExecutiveInter'),npf:r(q('.qp-npf')),composition:r(q('.qp-composition')),logoVisible:document.elementFromPoint(l.x+l.width/2,l.y+l.height/2)===logo,menuCount:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink]').length,tableInnerScroll:q('.qp-table-scroll').scrollWidth>q('.qp-table-scroll').clientWidth}})()")
            assert view['overflow']<=1 and view['logoVisible'] and view['menuCount']==9 and view['fontLoaded'],view
            if w==982:assert view['composition']['y']>view['npf']['y']+view['npf']['height']-1,view
            report['views'].append(view);await shot(f'quality-{w}-top')
            await c.evaluate("document.querySelector('.qp-details').scrollIntoView({block:'center'})")
            await shot(f'quality-{w}-table')
            await click('button[aria-label="Collapse sidebar"]')
            await wait("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
            await click('button[aria-label="Expand sidebar"]')
            await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
            await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
            # Full-page artifact keeps width/DPR; extend height only after target checks.
            height=await c.evaluate("document.querySelector('[data-testid=stMain]').scrollHeight")
            await size(w,max(h,height+20),dpr);await asyncio.sleep(.2);await shot(f'quality-{w}-full')
        await size(1440,900,1)
        # All-zero and empty intersections remain honest; no fake donut.
        async def zero():
            await c.evaluate('document.querySelectorAll(".st-key-executive_filters [role=combobox]")[0].focus()')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
            await wait('!![...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes("Tanpa outstanding"))')
            await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.includes("Tanpa outstanding")).click()')
        await zero();await idle();await metric(1);await consistent(cfg['zero_marketing'])
        assert not await c.evaluate("!!document.querySelector('.qp-donut circle')")
        await shot('quality-zero');await choose(1,cfg['sectors'][0]);await consistent(cfg['zero_marketing'],cfg['sectors'][0])
        await shot('quality-empty');await reset();await consistent()
        await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        reduced=await trace('reduced-motion',lambda:metric(0));await consistent()
        assert not any(e['phase']=='start' for e in reduced['events'])
        await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'no-preference'}])
        # The modified shared controller still animates legacy Marketing and Beranda.
        legacy=[]
        for key,title,selector in [('marketing','Portofolio Marketing','.mk-point'),('home','Beranda','.home-plot')]:
            await c.evaluate('window.__qm=[]')
            await nav(key,title);await wait('!!document.querySelector('+json.dumps(selector)+')')
            state=await c.evaluate("({events:__qm,finals:[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal),qualityCSS:!!document.querySelector('.st-key-quality_redesign')})")
            assert state['finals'] and not state['qualityCSS'] and any(e['phase']=='start' for e in state['events']),state
            legacy.append(dict(page=key,**state))
        report['legacy']=legacy
        await click('.st-key-executive_account button')
        await wait("!!document.querySelector('input[type=password]')");await idle()
        assert await c.evaluate("document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0&&!document.querySelector('.st-key-quality_redesign')")
        await shot('login-isolation')
        report['checks'].update(service_totals=True,filters_reset=True,metric_only_motion=True,highlight_no_rerun=True,
              rapid_last_result=True,zero_empty=True,reduced_motion=True,sidebar_viewports=True,keyboard_focus=True,home_legacy_regression=True,logout_login_isolation=True)
        (output/'browser-final.json').write_text(json.dumps(report,indent=2))
        print('Quality actual-app data/interactions/motion/viewports and targeted regressions verified.')


async def finish_visual(c,wait,idle,click,shot,nav,size,metric,consistent,report,cfg,factory,output):
    """Only remaining visual/contrast/unknown and ordinary-rerun evidence."""
    await c.call('DOM.enable');await c.call('CSS.enable')
    document=await c.call('DOM.getDocument')
    node=await c.call('DOM.querySelector',nodeId=document['root']['nodeId'],selector='.qp-npf-value [aria-hidden=true]')
    fonts=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
    assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in fonts),fonts
    report['platform_fonts']=fonts
    debug=await c.evaluate("(()=>{let e=document.querySelector('.st-key-quality_metric button[aria-checked=true]'),rules=[];const visit=rs=>{for(let r of rs){if(r.selectorText){try{if(e.matches(r.selectorText))rules.push(r.cssText)}catch(_){}}else if(r.cssRules)visit(r.cssRules)}};for(let s of document.styleSheets){try{visit(s.cssRules)}catch(_){}}return {ancestors:[...function*(n){while(n){yield n.className;n=n.parentElement}}(e)],rules}})()")
    (output/'metric-css-diagnostic.json').write_text(json.dumps(debug,indent=2))
    from check_workspace_polish import rgba,blend,luminance
    samples=await c.evaluate("[...document.querySelectorAll('.qp-eyebrow,.qp-npf-value,.qp-formula,.qp-contracts span,.qp-panel h2,.qp-panel p,.qp-legend-row,.qp-legend-row small,.qp-arrears-label,.qp-section-total,.qp-detail-table th,.qp-detail-table td,.qp-panel footer,.st-key-quality_metric button,.bmt-nav-group')].map(e=>{let backgrounds=[],n=e;while(n){backgrounds.unshift(getComputedStyle(n).backgroundColor);n=n.parentElement}let s=getComputedStyle(e);return {color:s.color,backgrounds,size:parseFloat(s.fontSize),weight:Number(s.fontWeight)}})")
    ratios=[]
    for sample in samples:
        bg=[255,255,255,1]
        for color in sample['backgrounds']:bg=blend(rgba(color),bg)
        fg=blend(rgba(sample['color']),bg)
        light,dark=sorted((luminance(bg),luminance(fg)),reverse=True)
        ratio=(light+.05)/(dark+.05)
        assert ratio>=(3 if sample['size']>=24 or sample['size']>=18.66 and sample['weight']>=700 else 4.5),sample
        ratios.append(ratio)
    report['contrast']={'samples':len(ratios),'minimum':min(ratios)}
    selected=await c.evaluate("(()=>{let e=document.querySelector('.st-key-quality_metric button[aria-checked=true]');return {background:getComputedStyle(e).backgroundColor,color:getComputedStyle(e).color,font:getComputedStyle(e.querySelector('p')).fontSize}})()")
    assert selected['color']=='rgb(22, 119, 107)' and selected['font']=='11px',selected
    report['metric_style']=selected
    initial=await c.evaluate('BMTMotion.inspect()')
    await c.evaluate("(()=>{let e=document.querySelector('.st-key-executive_menu_search input');e.focus();e.select()})()")
    await c.call('Input.insertText',text=' ')
    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',code='Enter',windowsVirtualKeyCode=13)
    await idle();await asyncio.sleep(.4)
    current=await c.evaluate('BMTMotion.inspect()')
    assert current['instance']==initial['instance'] and current['started']==initial['started'],(initial,current)
    report['ordinary_rerun_no_animation']=True
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr)
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        if await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'"):
            await click('button[aria-label="Expand sidebar"]')
        await wait("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        await asyncio.sleep(.25)
        assert await c.evaluate("document.querySelector('[data-testid=stMain]').scrollWidth<=document.querySelector('[data-testid=stMain]').clientWidth+1")
        await shot(f'quality-{w}-top')
        await c.evaluate("document.querySelector('.qp-details').scrollIntoView({block:'center'})")
        await shot(f'quality-{w}-table')
        height=await c.evaluate("document.querySelector('[data-testid=stMain]').scrollHeight")
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        await size(w,max(h,height+20),dpr);await asyncio.sleep(.15);await shot(f'quality-{w}-full')
    # Unknown is tested on a NEW synthetic publication, never by changing facts of
    # the former fixture snapshot. No production factory is accepted here.
    from types import SimpleNamespace
    from tests.test_active_kpis import ActiveKPIMySQLTests
    ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),
       [('L','100','75','1',0,0),('OTHER','100','25','2',1,1)])
    await size(1440,900,1);await metric(1);await consistent()
    assert await c.evaluate("document.querySelector('.qp-legend-row[data-category=UNKNOWN]')?.textContent.includes('Tidak dikenali')&&document.querySelector('.qp-npf-value').textContent==='—'")
    await shot('quality-unknown')
    report['unknown_new_publication']=True
    report['home_views']=[]
    for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
        await size(w,h,dpr);await nav('home','Beranda')
        await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        view=await c.evaluate("(()=>{let p=document.querySelector('.st-key-executive_composition').getBoundingClientRect(),s=document.querySelector('.home-category-panel').getBoundingClientRect(),m=document.querySelector('[data-testid=stMain]');return {width:innerWidth,overflow:m.scrollWidth-m.clientWidth,mainWidth:p.width,supportWidth:s.width,sameRow:Math.abs(p.top-s.top)<3,qualityMarker:!!document.querySelector('.st-key-quality_redesign'),finals:[...document.querySelectorAll('.home-kpis [data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)}})()")
        assert view['overflow']<=1 and view['finals'] and not view['qualityMarker'],view
        assert view['mainWidth']>450 and view['supportWidth']>250,view
        if w>1000:assert view['sameRow'],view
        else:assert not view['sameRow'],view
        report['home_views'].append(view);await shot(f'home-regression-{w}')
    (output/'visual-final.json').write_text(json.dumps(report,indent=2))
    print('Final visual/contrast/font/ordinary-rerun and UNKNOWN publication verified.')


async def safe_check(ws_url,*args):
    try:await check(ws_url,*args)
    finally:
        async with connect(ws_url) as ws:
            await ws.send(json.dumps({'id':999,'method':'Browser.close'}))


if __name__=='__main__':
    driver.check=safe_check
    driver.main()
