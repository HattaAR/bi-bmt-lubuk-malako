"""Actual app login/refresh/live-save checks using a dedicated synthetic DB."""
import asyncio
import base64
import hashlib
import json
from pathlib import Path
import sys
from websockets.asyncio.client import connect
import check_login_visual as driver
from check_marketing_redesign import CDP

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
BASE=ROOT/'docs/screenshots/refresh-session'


async def check(ws_url,url,output,check_feedback=False):
    private=json.loads((ROOT/'tests/.refresh-session-secret.json').read_text())
    cfg=json.loads((BASE/'fixture.json').read_text());assert cfg['database'].startswith('bi_bmt_test_')
    report={'checks':{},'viewport':dict(width=982,height=776,dpr=1.25)}
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront');await c.call('Network.enable')
        await c.call('Emulation.setDeviceMetricsOverride',width=982,height=776,deviceScaleFactor=1.25,mobile=False)
        async def photo(name):
            r=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(r['data']))
        async def wait(expr):
            for _ in range(700):
                try:
                    if await c.evaluate(expr):return
                except RuntimeError as error:
                    # Reload can destroy the old execution context before the
                    # new document is attached. Retry polling, not the action.
                    if str(error) not in ('CDP command failed: Runtime.evaluate','Browser evaluation failed; values intentionally not logged'):raise
                await asyncio.sleep(.04)
            await photo('failure');raise AssertionError('Browser check timed out: '+expr)
        async def reload():
            previous=await c.evaluate('performance.timeOrigin')
            await c.call('Page.reload')
            await wait('performance.timeOrigin!=='+json.dumps(previous)+' && !!document.body')
        async def login(executive=True):
            await wait("!!document.querySelector('input[type=password]')")
            for selector,key in [('input[aria-label=Username]','executive_username' if executive else 'username'),('input[type=password]','executive_password' if executive else 'password')]:
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()');await c.call('Input.insertText',text=private[key])
            await c.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
            await wait("!!document.querySelector('.st-key-quality_redesign')" if executive else "!!document.querySelector('.st-key-admin_upload_redesign,.st-key-admin_history_redesign')")
        async def ticket():
            cookies=(await c.call('Network.getCookies',urls=[url]))['cookies']
            return next((r for r in cookies if r['name']=='bmt_session_8549'),None)
        async def clean_route():
            bad=await c.evaluate("document.body.innerText.includes('Page not found') || !!document.querySelector('[data-testid=stException]')")
            if bad:await photo('route-failure')
            assert not bad
        await c.call('Page.navigate',url=url+'/kualitas-portofolio')
        await wait("!!document.querySelector('input[type=password]')");await clean_route()
        initial=await ticket();old=initial['value'] if initial else None
        await login()
        current=await ticket()
        assert current['value']!=old and current['httpOnly'] and current['sameSite']=='Strict'
        report['checks']['login_rotates_httponly_cookie']=True
        await photo('quality-before-refresh')
        for _ in range(3):
            await reload();await wait("!!document.querySelector('.st-key-quality_redesign')")
            await clean_route();assert not await c.evaluate("!!document.querySelector('input[type=password]')")
        report['checks']['three_refreshes_keep_quality_and_login']=True
        await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        await photo('quality-after-refresh')
        # Save actual UI files, never inject an auth bypass; restore exact bytes.
        source=ROOT/'pages/executive/quality.py';css=ROOT/'assets/css/portfolio_quality.css'
        original=source.read_bytes();original_css=css.read_bytes()
        try:
            source.write_bytes(original+b'\n# Temporary synthetic live-save verification.\nst.caption("Pengujian pembaruan UI otomatis")\n')
            await wait("document.body.innerText.includes('Pengujian pembaruan UI otomatis')")
            await clean_route();report['checks']['python_save_updates_without_refresh']=True
            await photo('python-live-save')
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
            source.write_bytes(original)
            await wait("!document.body.innerText.includes('Pengujian pembaruan UI otomatis')")
            await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
            css.write_bytes(original_css+b'\n.st-key-quality_redesign h1 { outline: 2px solid rgb(22,119,107); }\n')
            await wait("getComputedStyle(document.querySelector('.st-key-quality_redesign h1')).outlineWidth==='2px'")
            await photo('css-live-save');report['checks']['css_save_updates_without_refresh']=True
        finally:
            source.write_bytes(original);css.write_bytes(original_css)
        await wait("getComputedStyle(document.querySelector('.st-key-quality_redesign h1')).outlineWidth!=='2px'")
        await reload();await wait("!!document.querySelector('.st-key-quality_redesign')");await clean_route()
        report['checks']['refresh_after_live_save_stays_authenticated']=True
        assert source.read_bytes()==original and css.read_bytes()==original_css
        # An executive cookie cannot open admin pages, including direct refresh.
        await c.call('Page.navigate',url=url+'/admin-riwayat')
        await wait("document.body.innerText.includes('Anda tidak memiliki akses')")
        await clean_route();assert not await c.evaluate("!!document.querySelector('.st-key-admin_history_redesign')")
        report['checks']['executive_direct_admin_denied']=True
        await c.call('Page.navigate',url=url+'/kualitas-portofolio');await wait("!!document.querySelector('.st-key-quality_redesign')")
        await wait("[...document.querySelectorAll('button')].some(e=>e.textContent.includes('Keluar'))")
        await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.textContent.includes('Keluar')).click()")
        await wait("!!document.querySelector('input[type=password]')")
        await reload();await wait("!!document.querySelector('input[type=password]')");await clean_route()
        assert not await c.evaluate("!!document.querySelector('.st-key-executive_sidebar')")
        report['checks']['logout_then_refresh_cannot_restore']=True
        await photo('logout-refresh-login')
        # Same browser can next authenticate with another explicit role.
        await c.call('Page.navigate',url=url+'/admin-riwayat');await wait("!!document.querySelector('input[type=password]')")
        await clean_route()
        await login(executive=False)
        await c.call('Page.navigate',url=url+'/admin-riwayat');await wait("!!document.querySelector('.st-key-admin_history_redesign')")
        await reload();await wait("!!document.querySelector('.st-key-admin_history_redesign')");await clean_route()
        report['checks']['admin_history_refresh_stays_authenticated']=True
        await photo('admin-history-refresh')
        assert all(report['checks'].values())
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Real app refresh, secure cookie rotation, live Python/CSS saves, logout and role isolation passed. Temporary UI bytes restored.')


if __name__=='__main__':driver.check=check;driver.main()
