"""Chrome/CDP visual checks against the separate synthetic executive fixture only."""
import asyncio
import base64
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver

async def check(ws_url, app_url, output, check_feedback=False):
    async with connect(ws_url, max_size=10000000) as websocket:
        cdp = driver.CDP(websocket)
        target = await cdp.call('Target.createTarget', url='about:blank')
        attached = await cdp.call('Target.attachToTarget', targetId=target['targetId'], flatten=True)
        cdp.session = attached['sessionId']
        await cdp.call('Page.enable')
        report = []
        for width, height in ((1366,768),(1440,900),(390,844)):
            await cdp.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=False)
            await cdp.call('Page.navigate', url=app_url)
            for _ in range(200):
                if await cdp.evaluate("!!document.querySelector('.st-key-bmt_login input') || !!document.querySelector('.bmt-kpi')"):
                    break
                await asyncio.sleep(.1)
            if await cdp.evaluate("!!document.querySelector('.st-key-bmt_login input')"):
                secret_path=Path('tests/.login-browser-secret.json')
                secret=json.loads(secret_path.read_text())
                for selector,value in (('input[aria-label="Username"]',secret['username']),('input[type=password]',secret['password'])):
                    await cdp.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                    await cdp.call('Input.insertText',text=value)
                await cdp.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
                secret=None
            for _ in range(200):
                if await cdp.evaluate("document.querySelectorAll('.bmt-kpi').length===3 && document.querySelectorAll('.bmt-composition-label').length>0 && document.querySelectorAll('[role=combobox]').length===2 && !!document.querySelector('.bmt-review-table')"):
                    break
                await asyncio.sleep(.1)
            else:
                print(await cdp.evaluate("document.body.innerText"))
                raise RuntimeError('Executive fixture did not render')
            await asyncio.sleep(2)
            if width > 980:
                assert await cdp.evaluate("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x===0"), 'Sidebar hidden after login'
            else:
                await cdp.evaluate("document.querySelector('button[aria-label=\"Collapse sidebar\"]')?.click()")
                await asyncio.sleep(.4)
            assert await cdp.evaluate("getComputedStyle(document.querySelector('.bmt-kpi-hero')).backgroundColor==='rgb(19, 78, 42)'"), 'Executive theme not applied'
            result = await cdp.evaluate(r'''(() => {
                const rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height}};
                return {width:innerWidth,height:innerHeight,overflow:document.documentElement.scrollWidth>innerWidth,
                    cards:[...document.querySelectorAll('.bmt-kpi')].map(rect),
                    labels:[...document.querySelectorAll('.bmt-composition-label')].map(rect),
                    filters:[...document.querySelectorAll('[role=combobox]')].map(rect),
                    login_css:document.body.matches(':has(.st-key-bmt_login)'),
                    unknown:document.body.innerText.includes('Tanggal posisi belum dikonfirmasi'),
                    review_rows:document.querySelectorAll('.bmt-review-table tbody tr').length,
                    disabled_navigation:new Set([...document.querySelectorAll('.st-key-executive_sidebar button:disabled')].map(b=>b.textContent.replace(/\s+/g,''))).size,
                    segmented_buttons:[...document.querySelectorAll('.st-key-executive_composition button')].map(b=>({testid:b.dataset.testid,pressed:b.getAttribute('aria-pressed'),checked:b.getAttribute('aria-checked'),kind:b.getAttribute('kind')})),
                    errors:[...document.querySelectorAll('[data-testid=stException]')].length};
            })()''')
            (output/'diagnostics.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            assert not result['overflow'] and not result['errors'] and result['unknown'] and not result['login_css']
            if not (result['review_rows'] > 0 and result['disabled_navigation'] == 8):
                print(json.dumps(result,indent=2))
                print(await cdp.evaluate("[...document.querySelectorAll('[data-testid=stSidebar] button')].map(b=>({text:b.innerText,disabled:b.disabled}))"))
                shot = await cdp.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
                (output/'diagnostic.png').write_bytes(base64.b64decode(shot['data']))
                raise AssertionError('Review table/navigation incomplete')
            for group in ('cards','labels','filters'):
                assert result[group]
                for rect in result[group]:
                    assert rect['x']>=0 and rect['right']<=width+1 and rect['width']>0, 'Clipped '+group
            await cdp.evaluate("document.querySelector('[role=combobox]').focus()")
            await cdp.call('Input.dispatchKeyEvent', type='keyDown', key='Tab', code='Tab', windowsVirtualKeyCode=9)
            await cdp.call('Input.dispatchKeyEvent', type='keyUp', key='Tab', code='Tab', windowsVirtualKeyCode=9)
            result['keyboard_focus'] = await cdp.evaluate("({tag:document.activeElement.tagName,outline:getComputedStyle(document.activeElement).outlineStyle})")
            assert result['keyboard_focus']['tag'] != 'BODY'
            await cdp.evaluate("document.activeElement.blur()")
            await cdp.evaluate("document.querySelector('a[href=\"#pembiayaan-ditinjau\"]').click()")
            await asyncio.sleep(.4)
            result['review_anchor_works'] = await cdp.evaluate("document.querySelector('[data-testid=stMain]').scrollTop>100")
            assert result['review_anchor_works'], 'KPI action does not scroll to review table'
            await cdp.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=0")
            await asyncio.sleep(.3)
            shot = await cdp.call('Page.captureScreenshot', format='png', captureBeyondViewport=False)
            name = f'beranda-{width}x{height}.png'
            (output/name).write_bytes(base64.b64decode(shot['data']))
            result['screenshot'] = name
            await cdp.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=100000")
            await asyncio.sleep(.4)
            shot = await cdp.call('Page.captureScreenshot', format='png', captureBeyondViewport=False)
            (output/f'beranda-detail-{width}x{height}.png').write_bytes(base64.b64decode(shot['data']))
            if width < 700:
                controls = await cdp.evaluate("[...document.querySelectorAll('button')].filter(b=>/sidebar/i.test(b.getAttribute('aria-label')||'')).map(b=>({label:b.getAttribute('aria-label'),visible:b.getBoundingClientRect().width>0}))")
                result['sidebar_controls'] = controls
                assert any(c['label']=='Expand sidebar' and c['visible'] for c in controls)
                await cdp.evaluate("document.querySelector('button[aria-label=\"Expand sidebar\"]').click()")
                await asyncio.sleep(.5)
                result['mobile_sidebar_opened'] = await cdp.evaluate("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x>=0")
                assert result['mobile_sidebar_opened'], 'Mobile navigation cannot open'
                shot = await cdp.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
                (output/'beranda-menu-390x844.png').write_bytes(base64.b64decode(shot['data']))
                await cdp.evaluate("document.querySelector('button[aria-label=\"Collapse sidebar\"]').click()")
            if width == 1440:
                await cdp.call('Emulation.setDeviceMetricsOverride',width=1508,height=1600,deviceScaleFactor=1,mobile=False)
                await cdp.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=0")
                await asyncio.sleep(.5)
                shot = await cdp.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
                (output/'beranda-reference-comparison.png').write_bytes(base64.b64decode(shot['data']))
            report.append(result)
        (output/'browser-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2))

if __name__=='__main__':
    driver.check = check
    driver.main()
