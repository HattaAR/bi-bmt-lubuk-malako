"""Riwayat & Tren through app.py and real login; synthetic test database only."""
import asyncio
import base64
import json
import os
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url, url, output, check_feedback=False):
    cfg = json.loads(Path('tests/executive_visual_config.json').read_text())
    assert cfg['database'].startswith('bi_bmt_test_')
    secret = json.loads(Path('tests/.login-browser-secret.json').read_text())
    report = {'reference': [], 'app': [], 'checks': {}}
    function_only = os.getenv('BI_BMT_TRENDS_FUNCTION_ONLY') == '1'
    sizes = ((1366, 768, 1), (1440, 900, 1), (982, 776, 1.25))
    async with connect(ws_url, max_size=10000000) as ws:
        c = driver.CDP(ws)
        target = await c.call('Target.createTarget', url='about:blank')
        attached = await c.call('Target.attachToTarget', targetId=target['targetId'], flatten=True)
        c.session = attached['sessionId']
        await c.call('Page.enable')
        await c.call('DOM.enable')
        await c.call('CSS.enable')

        async def photo(name):
            shot = await c.call('Page.captureScreenshot', format='png', captureBeyondViewport=False)
            (output / (name + '.png')).write_bytes(base64.b64decode(shot['data']))

        async def wait(expression):
            for _ in range(200):
                if await c.evaluate(expression):
                    return
                await asyncio.sleep(.1)
            await photo('failed-state')
            state = await c.evaluate("({url:location.pathname,ready:document.readyState,sidebar:!!document.querySelector('[data-testid=stSidebar]'),login:!!document.querySelector('input[type=password]'),alerts:[...document.querySelectorAll('[data-testid=stAlert]')].map(e=>e.textContent),exceptions:document.querySelectorAll('[data-testid=stException]').length})")
            (output/'failure-diagnostic.json').write_text(json.dumps(state,indent=2))
            print('Failure diagnostic: '+json.dumps(state),flush=True)
            raise AssertionError('Expected browser state: ' + expression)

        async def click(expression):
            await c.evaluate(expression + '.click()')
            await asyncio.sleep(.5)

        async def size(w, h, dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=dpr, mobile=False)
            await asyncio.sleep(.6)

        async def opened(value):
            collapsed = await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
            if collapsed == value:
                label = 'Expand sidebar' if value else 'Collapse sidebar'
                await click('document.querySelector(' + json.dumps('button[aria-label="' + label + '"]') + ')')

        async def login():
            await wait("!!document.querySelector('input[type=password]')")
            await wait("document.querySelector('[data-testid=stApp]')?.getAttribute('data-test-script-state')==='notRunning'")
            focus_before = await c.evaluate('document.hasFocus()')
            report.setdefault('window_focus_before_login', []).append(focus_before)
            print('Browser document focus before login: '+str(focus_before),flush=True)
            await c.call('Page.bringToFront')
            for selector, value in (('input[aria-label=Username]', secret['username']), ('input[type=password]', secret['password'])):
                point = await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center"});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
                await c.call('Input.dispatchMouseEvent',type='mousePressed',button='left',clickCount=1,**point)
                await c.call('Input.dispatchMouseEvent',type='mouseReleased',button='left',clickCount=1,**point)
                await c.evaluate('document.querySelector('+json.dumps(selector)+').select()')
                await c.call('Input.insertText', text=value)
                entry = await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');return {input_count:document.querySelectorAll('+json.dumps(selector)+').length,focused:e===document.activeElement,match:e.value==='+json.dumps(value)+',label:e.getAttribute("aria-label"),disabled:e.disabled,script_state:document.querySelector("[data-testid=stApp]").getAttribute("data-test-script-state")}})()')
                print('Input state without values: '+json.dumps(entry),flush=True)
            correct = await c.evaluate('document.querySelector("input[aria-label=Username]").value==='+json.dumps(secret['username'])+' && document.querySelector("input[type=password]").value==='+json.dumps(secret['password']))
            assert correct, 'Login field entry did not match synthetic fixture'
            await click('document.querySelector("[data-testid=stFormSubmitButton] button")')
            await wait("!!document.querySelector('.st-key-executive_history_trends_link a')")

        async def trends():
            await click('document.querySelector(".st-key-executive_history_trends_link a")')
            await wait("!!document.querySelector('.rt-table-scroll tbody tr') && !!document.querySelector('.st-key-trend_empty a')")

        # Same local HTML, viewport, DPR and scale; no copied portfolio figures.
        await c.call('Page.navigate', url='http://127.0.0.1:8523/trends')
        await wait("document.querySelector('h1')?.textContent.includes('Riwayat')")
        await c.evaluate('document.fonts.ready')
        for w, h, dpr in (() if function_only else sizes):
            await size(w, h, dpr)
            report['reference'].append(await c.evaluate("""(()=>{let panel=document.querySelector('main section'),empty=[...document.querySelectorAll('main div')].find(e=>e.classList.contains('h-[280px]'));return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},title:getComputedStyle(document.querySelector('h1')).fontSize,font:getComputedStyle(document.querySelector('h1')).fontFamily,padding:getComputedStyle(panel).padding,radius:getComputedStyle(panel).borderRadius,empty_height:empty?.getBoundingClientRect().height}})()"""))
            await photo(f'target-html-{w}')
        await size(1440, 1600)
        if not function_only:await photo('target-html-full-1440')

        await c.call('Page.navigate', url=url)
        await login()
        await trends()
        await wait("!!document.querySelector('.rt-footer')")
        diagnostic = await c.evaluate("""(()=>{let copy=document.querySelector('.rt-empty-copy'),box=document.querySelector('.st-key-trend_empty');return {copy_width:copy.getBoundingClientRect().width,copy_x:copy.getBoundingClientRect().x,box_x:box.getBoundingClientRect().x,box_width:box.getBoundingClientRect().width,copy_margin:getComputedStyle(copy).margin,svg_present:!!copy.querySelector('svg'),img_present:!!copy.querySelector('img'),footer_present:!!document.querySelector('.rt-footer')}})()""")
        (output/'diagnostic.json').write_text(json.dumps(diagnostic,indent=2))
        print('Empty state geometry: '+json.dumps(diagnostic),flush=True)
        if os.getenv('BI_BMT_TRENDS_DIAGNOSTIC_ONLY')=='1':
            return
        assert await c.evaluate("document.querySelector('.rt-availability h2').textContent.startsWith('1 ')")
        assert await c.evaluate("document.querySelectorAll('.rt-table-scroll tbody tr').length===1 && document.querySelector('.rt-table-scroll').textContent.includes('aktif-sintetis.xls')")
        assert not await c.evaluate("document.querySelector('.rt-table-scroll').textContent.includes('ready')")
        assert not await c.evaluate("!!document.querySelector('[data-testid=stPlotlyChart], [data-testid=stVegaLiteChart]')")
        assert await c.evaluate("[...document.querySelectorAll('.st-key-trend_periods [role=combobox]')].length===2 && [...document.querySelectorAll('.st-key-trend_periods [role=combobox]')].every(e=>e.hasAttribute('disabled')||e.getAttribute('aria-disabled')==='true')")
        report['checks']['honest_empty_state'] = True

        for w, h, dpr in (() if function_only else sizes):
            await size(w, h, dpr)
            for is_open in (True, False):
                await opened(is_open)
                await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=0")
                m = await c.evaluate("""(()=>{let rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}},seen=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&r.right<=innerWidth&&!!hit&&(e.contains(hit)||hit.contains(e))};return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth,sidebar:rect(document.querySelector('[data-testid=stSidebar]')),main:rect(document.querySelector('[data-testid=stMain]')),logo_visible:seen(document.querySelector('.bmt-brand img')),menu_visible:seen(document.querySelector('.st-key-executive_history_trends_link a')),title:getComputedStyle(document.querySelector('h1')).fontSize,padding:getComputedStyle(document.querySelector('.st-key-trend_panel')).padding,radius:getComputedStyle(document.querySelector('.st-key-trend_panel')).borderRadius,empty:rect(document.querySelector('.st-key-trend_empty')),table:rect(document.querySelector('.rt-table-scroll'))}})()""")
                doc = await c.call('DOM.getDocument')
                node = await c.call('DOM.querySelector', nodeId=doc['root']['nodeId'], selector='h1')
                m['fonts'] = (await c.call('CSS.getPlatformFontsForNode', nodeId=node['nodeId']))['fonts']
                m['empty_copy'] = await c.evaluate("(()=>{let box=document.querySelector('.st-key-trend_empty').getBoundingClientRect(),copy=document.querySelector('.rt-empty-copy').getBoundingClientRect(),img=document.querySelector('.rt-empty-icon img');return {center_offset:Math.abs(copy.x+copy.width/2-box.x-box.width/2),icon_loaded:!!img&&img.complete&&img.naturalWidth>0}})()")
                assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in m['fonts'])
                assert m['empty_copy']['center_offset']<1 and m['empty_copy']['icon_loaded']
                assert not m['overflow'] and m['title'] == '28px' and m['padding'] == '24px' and m['radius'] == '12px'
                if is_open:
                    assert m['sidebar']['x'] == 0 and m['logo_visible'] and m['menu_visible']
                else:
                    assert m['main']['x'] == 0 and m['sidebar']['width'] == 0
                report['app'].append(m)
                await photo(f'trends-{w}-' + ('open' if is_open else 'closed'))
                if is_open:
                    full = await c.evaluate("Math.ceil(Math.max(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom,document.querySelector('.rt-footer').getBoundingClientRect().bottom)+document.querySelector('[data-testid=stMain]').scrollTop+64)")
                    await size(w, max(h, full), dpr)
                    await photo(f'trends-full-{w}')
                    await size(w, h, dpr)
                print(f'Riwayat {w} ' + ('open' if is_open else 'closed') + ': passed', flush=True)

        if not function_only:
            # Preserve completed layout evidence even if a later interaction fails.
            (output/'layout-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

        await size(1440, 1600)
        await opened(True)
        await photo('trends-comparison-1440')
        # Keyboard activation of the real native page link, no bypass/session injection.
        await c.evaluate("document.querySelector('.st-key-trend_empty a').focus()")
        await c.call('Input.dispatchKeyEvent', type='keyDown', key='Enter', code='Enter', windowsVirtualKeyCode=13)
        await c.call('Input.dispatchKeyEvent', type='keyUp', key='Enter', code='Enter', windowsVirtualKeyCode=13)
        await wait("!!document.querySelector('.qp-root')")
        report['checks']['keyboard_cta_quality'] = True
        await photo('quality-regression')
        await trends()
        await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes("Riwayat pencatatan"))')
        await wait("!!document.querySelector('[data-testid=stDataFrame]')")
        await photo('publication-events')
        await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes("Riwayat pencatatan"))')
        await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes("Kapan tren"))')
        await wait("document.body.textContent.includes('mesin perbandingan/garis tren belum diaktifkan')")
        await click('[...document.querySelectorAll("[data-testid=stExpander] summary")].find(e=>e.textContent.includes("Kapan tren"))')
        report['checks']['events_and_methodology'] = True
        await c.call('Page.reload', ignoreCache=True)
        # Streamlit session is per WebSocket. A full refresh requires real login.
        await wait("!!document.querySelector('input[type=password]')")
        await login()
        await trends()
        await opened(True)
        report['checks']['refresh_requires_login'] = True
        for selector, target, name in (('.st-key-executive_home_link a', '.bmt-kpi', 'home-regression'), ('.st-key-executive_simulation_link a', '.st-key-sim_code', 'simulation-regression')):
            await click('document.querySelector(' + json.dumps(selector) + ')')
            await wait('!!document.querySelector(' + json.dumps(target) + ')')
            await photo(name)
        await click('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar"))')
        await wait("!!document.querySelector('input[type=password]')")
        await size(1440, 900)
        await photo('login-regression')
        assert not await c.evaluate("!!document.querySelector('.st-key-executive_history_trends_page')")
        await login()
        await trends()
        await opened(True)
        assert await c.evaluate("document.querySelector('.bmt-brand img').getBoundingClientRect().x>=0")
        report['checks']['logout_login_and_regressions'] = True
        report['mode']='function_only' if function_only else 'full'
        (output / ('function-checks.json' if function_only else 'measurements.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
        print('Riwayat browser checks passed', flush=True)


if __name__ == '__main__':
    driver.check = check
    driver.main()
