"""Actual app.py login/navigation, matched-reference and responsive browser checks."""
import asyncio
import base64
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver


async def check(ws_url, url, output, check_feedback=False):
    async with connect(ws_url, max_size=10_000_000) as ws:
        c = driver.CDP(ws)
        target = await c.call('Target.createTarget', url='about:blank')
        attached = await c.call('Target.attachToTarget', targetId=target['targetId'], flatten=True)
        c.session = attached['sessionId']
        await c.call('Page.enable')
        await c.call('DOM.enable')
        await c.call('CSS.enable')
        report = []
        secret = json.loads(Path('tests/.login-browser-secret.json').read_text())

        async def wait(selector):
            for _ in range(200):
                if await c.evaluate('!!document.querySelector(' + json.dumps(selector) + ')'):
                    return
                await asyncio.sleep(.1)
            await photo('failed-view')
            print(await c.evaluate("({path:location.pathname,login:!!document.querySelector('input[type=password]'),alerts:[...document.querySelectorAll('[data-testid=stAlert]')].map(e=>e.textContent)})"), flush=True)
            raise AssertionError('Expected view did not render: ' + selector)

        async def size(w, h, dpr=1):
            await c.call('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=dpr, mobile=False)
            await asyncio.sleep(.6)

        async def photo(name):
            result = await c.call('Page.captureScreenshot', format='png', captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(result['data']))

        async def fonts(selector):
            doc = await c.call('DOM.getDocument')
            node = await c.call('DOM.querySelector', nodeId=doc['root']['nodeId'], selector=selector)
            return (await c.call('CSS.getPlatformFontsForNode', nodeId=node['nodeId']))['fonts']

        async def login():
            await asyncio.sleep(.7)
            await wait('input[type=password]')
            # A hard refresh on an unregistered anonymous protected URL can show
            # Streamlit's "Page not found" dialog while returning to login.
            if await c.evaluate("!!document.querySelector('[role=dialog]')"):
                await c.call('Input.dispatchKeyEvent', type='keyDown', key='Escape', windowsVirtualKeyCode=27)
                await c.call('Input.dispatchKeyEvent', type='keyUp', key='Escape', windowsVirtualKeyCode=27)
                await asyncio.sleep(.3)
                assert not await c.evaluate("!!document.querySelector('[role=dialog]')")
            for sel, value in (('input[aria-label="Username"]',secret['username']), ('input[type=password]',secret['password'])):
                await c.evaluate('(()=>{const el=document.querySelector('+json.dumps(sel)+');el.focus();el.select()})()')
                assert await c.evaluate('document.activeElement===document.querySelector('+json.dumps(sel)+')')
                await c.call('Input.insertText', text=value)
            await c.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
            await wait('.bmt-kpi,.qp-root')

        async def quality():
            if await c.evaluate("!!document.querySelector('.qp-root')"):
                return
            await wait('.st-key-executive_quality_link a')
            await c.evaluate("document.querySelector('.st-key-executive_quality_link a').click()")
            await wait('.qp-root')
            await c.evaluate('document.fonts.ready')
            await asyncio.sleep(.4)

        async def sidebar(opened):
            collapsed = await c.evaluate("document.querySelector('[data-testid=stSidebar]').dataset.collapsed==='true'")
            if collapsed == opened:
                label = 'Expand sidebar' if opened else 'Collapse sidebar'
                await c.evaluate('document.querySelector('+json.dumps('button[aria-label="'+label+'"]')+').click()')
                await asyncio.sleep(.5)

        async def measure(stage, opened):
            value = await c.evaluate("""(()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right}};
            const side=document.querySelector('[data-testid=stSidebar]'),logo=document.querySelector('.bmt-brand img'),menu=document.querySelector('.st-key-executive_quality_link a'),h=document.querySelector('h1'),npf=document.querySelector('.qp-npf-value');
            const visible=e=>{let r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.x>=0&&r.right<=innerWidth&&!!hit&&(e.contains(hit)||hit.contains(e))};
            return {viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},overflow:document.documentElement.scrollWidth>innerWidth,
            sidebar:rect(side),main:rect(document.querySelector('[data-testid=stMain]')),logo_visible:visible(logo),menu_visible:visible(menu),
            title:{font:getComputedStyle(h).fontFamily,size:getComputedStyle(h).fontSize},npf:{font:getComputedStyle(npf).fontFamily,size:getComputedStyle(npf).fontSize},
            panels:[...document.querySelectorAll('.qp-main-grid article')].map(rect),filters:[...document.querySelectorAll('.st-key-executive_filters [role=combobox]')].map(rect),
            selected_background:getComputedStyle(menu).backgroundColor,padding:getComputedStyle(document.querySelector('.qp-npf')).padding,radius:getComputedStyle(document.querySelector('.qp-npf')).borderRadius,
            gap:getComputedStyle(document.querySelector('.qp-main-grid')).gap,button:getComputedStyle(document.querySelector('.qp-legend button')).fontSize,
            table_scroll:[...document.querySelectorAll('.qp-table-scroll')].map(e=>({client:e.clientWidth,scroll:e.scrollWidth}))}})()""")
            value['stage'] = stage
            value['fonts'] = await fonts('.qp-npf-value')
            assert not value['overflow']
            assert value['npf']['size'] == '40px'
            assert value['selected_background'] == 'rgb(24, 32, 26)'
            assert any(f['isCustomFont'] and 'Inter' in f['familyName'] for f in value['fonts'])
            if opened:
                assert value['logo_visible'] and value['menu_visible'] and value['sidebar']['x'] == 0
            else:
                assert value['main']['x'] == 0 and value['sidebar']['width'] == 0
            for r in value['panels'] + value['filters']:
                assert r['x'] >= 0 and r['right'] <= value['viewport']['width'] + 1
            report.append(value)
            await photo(stage)
            (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'checks':'in_progress'},indent=2))
            print(stage + ': passed', flush=True)

        await size(1440,1600)
        await c.call('Page.navigate', url='http://127.0.0.1:8523/quality')
        await wait('#composition-panel')
        await c.evaluate('document.fonts.ready')
        await asyncio.sleep(.8)
        reference = await c.evaluate("""(()=>{let p=document.querySelector('#composition-panel'),v=document.getElementsByClassName('text-[40px]')[0];return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale,padding:getComputedStyle(p).padding,radius:getComputedStyle(p).borderRadius,npf_size:getComputedStyle(v).fontSize,font:getComputedStyle(v).fontFamily}})()""")
        assert reference['npf_size'] == '40px' and reference['padding'] == '24px'
        await photo('target-html-1440')
        await c.call('Page.navigate', url=url)
        await login()
        await quality()
        await sidebar(True)
        await measure('quality-full-1440', True)
        assert await c.evaluate("document.querySelectorAll('.qp-stacked button').length===8")
        await c.evaluate("document.querySelector('.qp-stacked [data-pick=KL]').click()")
        await asyncio.sleep(.2)
        assert await c.evaluate("document.querySelector('.qp-detail-row[data-category=KL]').dataset.highlight==='true' && !document.querySelector('.qp-clear').hidden")
        await c.evaluate("document.querySelector('.qp-clear').click()")
        assert await c.evaluate("document.querySelector('.qp-clear').hidden")
        original_npf = await c.evaluate("document.querySelector('.qp-npf-value').textContent")
        original_filters = await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters [role=combobox]')].map(e=>e.value||e.placeholder)")
        # Real React Aria popup selection; None is rendered as an empty input with
        # a placeholder, so input.value alone cannot verify the filter's scope.
        await c.evaluate("document.querySelector('.st-key-executive_filters .react-aria-ComboBox button[aria-label=Open]').click()")
        await wait('[role=option]')
        await c.evaluate("[...document.querySelectorAll('[role=option]')].find(e=>e.textContent.includes('Synthetic marketing')).click()")
        for _ in range(100):
            if await c.evaluate("document.querySelector('.qp-bar-label strong').textContent==='Jumlah Kontrak (Total 2)'"):
                break
            await asyncio.sleep(.1)
        else:
            raise AssertionError('Selected marketing did not filter the snapshot to two synthetic contracts')
        assert await c.evaluate("document.querySelector('.qp-npf-value').textContent") != original_npf
        await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters button')].find(b=>b.textContent.includes('Reset filter')).click()")
        for _ in range(100):
            if await c.evaluate("document.querySelector('.qp-bar-label strong').textContent==='Jumlah Kontrak (Total 4)'"):
                break
            await asyncio.sleep(.1)
        else:
            await photo('filter-reset-failure')
            raise AssertionError('Native filter did not reset')
        assert await c.evaluate("document.querySelector('.qp-npf-value').textContent") == original_npf
        assert await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters [role=combobox]')].map(e=>e.value||e.placeholder)") == original_filters
        await c.evaluate("document.querySelector('.qp-legend [data-pick=M]').click()")
        assert await c.evaluate("document.querySelector('.qp-detail-row[data-category=M]').dataset.highlight==='true'")
        assert await c.evaluate("document.querySelector('.qp-npf-value').textContent") == original_npf
        assert await c.evaluate("[...document.querySelectorAll('.st-key-executive_filters [role=combobox]')].map(e=>e.value||e.placeholder)") == original_filters
        await c.evaluate("document.querySelector('.qp-clear').click()")
        for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25),(390,844,1.25)):
            await size(w,h,dpr)
            for opened in (True,False):
                await sidebar(opened)
                await measure(f'quality-{w}-'+('open' if opened else 'closed'),opened)
            full_height = await c.evaluate("Math.ceil(document.querySelector('.st-key-executive_home').getBoundingClientRect().bottom+document.querySelector('[data-testid=stMain]').scrollTop+32)")
            await size(w,max(h,full_height),dpr)
            await photo(f'quality-full-{w}-responsive')
        await size(1440,900)
        await sidebar(True)
        await c.evaluate("document.querySelector('.st-key-executive_home_link a').click()")
        await wait('.bmt-kpi')
        assert await c.evaluate("!document.querySelector('.qp-root') && document.querySelectorAll('.bmt-kpi').length===3")
        await c.evaluate("[...document.querySelectorAll('[data-testid=stPageLink] a')].find(a=>a.textContent.includes('Lihat Kualitas')).click()")
        await wait('.qp-root')
        await c.call('Page.reload')
        await asyncio.sleep(.8)
        await wait('input[type=password],.qp-root')
        # Streamlit sessions reconnect anonymously after a hard refresh in this setup.
        if await c.evaluate("!!document.querySelector('input[type=password]')"):
            await login()
            await quality()
        else:
            await wait('.qp-root')
        await c.evaluate("[...document.querySelectorAll('.st-key-executive_sidebar button')].find(b=>b.textContent.includes('Keluar')).click()")
        await wait('input[type=password]')
        assert await c.evaluate("!document.querySelector('.qp-root')")
        (output/'measurements.json').write_text(json.dumps({'reference':reference,'app':report,'checks':{'highlight_preserves_scope_kpi':True,'filter_popup_reset':True,'home_navigation':True,'refresh_logout':True}},indent=2))
        print(json.dumps({'reference':reference,'viewports':len(report),'checks':'passed'},indent=2))


if __name__ == '__main__':
    driver.check = check
    driver.main()
