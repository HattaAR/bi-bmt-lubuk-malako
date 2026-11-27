"""Same-tab real authentication, no cookie deletion or app bypass."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
from websockets.asyncio.client import connect
import check_login_visual as driver
from check_marketing_redesign import CDP

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/screenshots/relogin-fix'

async def check(ws_url,url,output,check_feedback=False):
    private=json.loads((ROOT/'tests/.relogin-secret.json').read_text())
    phase=os.getenv('BMT_RELOGIN_PHASE','before')
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront');await c.call('Network.enable')
        await c.call('Emulation.setDeviceMetricsOverride',width=1366,height=768,deviceScaleFactor=1,mobile=False)
        async def wait(expr):
            for _ in range(1000):
                try:
                    if await c.evaluate(expr):return
                except RuntimeError:pass # navigation destroys the old JS context
                await asyncio.sleep(.025)
            diagnostic=await c.evaluate("({path:location.pathname,login:!!document.querySelector('input[type=password]'),exception:!!document.querySelector('[data-testid=stException]'),headings:[...document.querySelectorAll('h1')].map(e=>e.textContent),state:document.querySelector('[data-testid=stApp]')?.dataset.testScriptState})")
            (output/'failure-state.json').write_text(json.dumps(diagnostic,indent=2))
            raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def login(role):
            await wait("!!document.querySelector('input[type=password]')");await idle()
            for selector,key in [('input[aria-label=Username]','executive_username' if role=='executive' else 'username'),('input[type=password]','executive_password' if role=='executive' else 'password')]:
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                await c.call('Input.insertText',text=private[key])
            await c.evaluate("window.__loginRan=false;window.__loginObserver=new MutationObserver(ms=>{if(ms.some(m=>m.oldValue==='running'||m.target.dataset.testScriptState==='running'))window.__loginRan=true});window.__loginObserver.observe(document.querySelector('[data-testid=stApp]'),{attributes:true,attributeOldValue:true,attributeFilter:['data-test-script-state']});document.querySelector('[data-testid=stFormSubmitButton] button').click()")
            await wait('window.__loginRan');await idle()
            await c.evaluate('window.__loginObserver.disconnect()')
            expected=".home-plot" if role=='executive' else '.st-key-admin_upload_redesign,.st-key-admin_history_redesign'
            await wait("(!document.querySelector('input[type=password]') && !!document.querySelector("+json.dumps(expected)+")) || !!document.querySelector('.st-key-bmt_login_feedback [data-testid=stAlert]') || document.body.innerText.includes('Anda tidak memiliki akses') || document.body.innerText.includes('Sesi browser belum dapat disiapkan')")
            await idle()
            return await c.evaluate("!!document.querySelector('.home-plot')" if role=='executive' else "!!document.querySelector('.st-key-admin_upload_redesign,.st-key-admin_history_redesign')")
        async def logout():
            await wait("!!document.querySelector('.st-key-executive_account button,.st-key-admin_account button')")
            await c.evaluate("document.querySelector('.st-key-executive_account button,.st-key-admin_account button').click()")
            await wait("!!document.querySelector('input[type=password]')");await idle()
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        await c.call('Page.navigate',url=url+'/pimpinan')
        assert await login('executive')
        if phase=='safety':
            cookies=(await c.call('Network.getCookies',urls=[url]))['cookies']
            relevant=[v for v in cookies if v['name'] in ('bmt_session_8551','bmt_browser_8551')]
            assert len(relevant)==2
            assert all(v['httpOnly'] and v['sameSite']=='Strict' and not v['secure'] for v in relevant)
            async def fresh(path=None):
                origin=await c.evaluate('performance.timeOrigin')
                if path:await c.call('Page.navigate',url=url+path)
                else:await c.call('Page.reload')
                await wait('performance.timeOrigin!=='+json.dumps(origin)+' && !!document.body')
            await fresh();await wait("!!document.querySelector('.home-plot')");await idle()
            assert not await c.evaluate("!!document.querySelector('input[type=password]')")
            await fresh('/admin-riwayat');await wait("document.body.innerText.includes('Anda tidak memiliki akses')");await idle()
            assert not await c.evaluate("!!document.querySelector('.st-key-admin_history_redesign')")
            await fresh('/pimpinan');await wait("!!document.querySelector('.home-plot')");await idle()
            # Revalidate roles even after restoring an authenticated cookie.
            sys.path.insert(0,str(ROOT))
            from tests.mysql_support import get_test_connection,test_database_name
            cfg=json.loads((OUT/'fixture.json').read_text());db=test_database_name(cfg['database'])
            try:
                with get_test_connection(database=db) as connection:
                    with connection.cursor() as cursor:
                        cursor.execute('DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s',(cfg['executive_id'],'executive'))
                    connection.commit()
                await fresh();await wait("!!document.querySelector('input[type=password]')");await idle()
                assert not await c.evaluate("!!document.querySelector('.home-plot')")
            finally:
                with get_test_connection(database=db) as connection:
                    with connection.cursor() as cursor:
                        cursor.execute('INSERT IGNORE INTO app_user_roles(user_id,role_code) VALUES(%s,%s)',(cfg['executive_id'],'executive'))
                    connection.commit()
            assert await login('executive')
            await fresh('/kualitas-portofolio');await wait("!!document.querySelector('.qp-npf')");await idle()
            await logout()
            history=await c.call('Page.getNavigationHistory')
            await c.call('Page.navigateToHistoryEntry',entryId=history['entries'][history['currentIndex']-1]['id'])
            await wait("!!document.querySelector('input[type=password]')");await idle()
            assert not await c.evaluate("!!document.querySelector('.home-plot,.qp-npf')")
            await photo('revoked-back-login')
            report=dict(cookie_flags_valid=True,authenticated_refresh=True,executive_admin_denied=True,
                        restored_cookie_role_revocation=True,back_across_documents_after_logout_denied=True)
            (output/'safety.json').write_text(json.dumps(report,indent=2))
            print('Cookie flags, refresh, direct guards, role revocation and cross-document Back passed.')
            return
        await logout()
        success=await login('executive')
        report=dict(first_login=True,same_tab_relogin=success)
        if phase=='before':
            await photo('reproduced')
            (output/'before.json').write_text(json.dumps(report,indent=2))
            assert not success,'Expected reproduction no longer fails'
            print('Reproduced: first login succeeds; same-tab relogin fails. Endpoint evidence contains booleans only.')
            return
        assert success,'Same-tab relogin failed'
        for _ in range(4):
            await logout();assert await login('executive')
        report['five_executive_relogin_cycles']=True
        (output/'progress.json').write_text(json.dumps(report,indent=2))
        await logout();assert await login('admin')
        await logout();assert await login('executive')
        await logout();assert await login('admin')
        report['cross_role_same_tab']=True
        await photo('same-tab-admin')
        # A revoked session never reappears through a full refresh/direct URL.
        async def navigate(path):
            old=await c.evaluate('performance.timeOrigin')
            await c.call('Page.navigate',url=url+path)
            await wait('performance.timeOrigin!=='+json.dumps(old)+' && !!document.body')
        await logout()
        await c.call('Page.reload');await wait("!!document.querySelector('input[type=password]')");await idle()
        await navigate('/pimpinan');await wait("!!document.querySelector('input[type=password]')");await idle()
        assert not await c.evaluate("!!document.querySelector('.home-plot,.st-key-admin_shell')")
        assert await login('executive')
        await c.evaluate("document.querySelector('.st-key-executive_quality_link a').click()")
        await wait("!!document.querySelector('.qp-npf')");await idle()
        await logout()
        history=await c.call('Page.getNavigationHistory')
        if history['currentIndex']>0:
            entry=history['entries'][history['currentIndex']-1]
            await c.call('Page.navigateToHistoryEntry',entryId=entry['id'])
        await wait("!!document.querySelector('input[type=password]')");await idle()
        assert not await c.evaluate("!!document.querySelector('.home-plot,.qp-npf')")
        report['refresh_direct_back_after_logout_denied']=True
        # Genuine failed fetch: no mocked app authentication or server bypass.
        await c.call('Network.setBlockedURLs',urls=[url+'/bmt/session'])
        assert not await login('executive')
        await wait("!!document.querySelector('input[type=password]')")
        assert await c.evaluate("document.body.innerText.includes('Sesi browser belum dapat disiapkan') && !document.querySelector('.home-plot') && document.querySelector('input[type=password]').value===''")
        await photo('setup-failure-login-recovery')
        await c.call('Network.setBlockedURLs',urls=[])
        assert await login('executive')
        report['failed_endpoint_returns_form_and_new_login_recovers']=True
        await photo('recovered-executive')
        (output/'progress.json').write_text(json.dumps(report,indent=2))
        (output/'after.json').write_text(json.dumps(report,indent=2))
        print('Same-tab login cycles and cross-role login passed; no cookie deletion.')

if __name__=='__main__':driver.check=check;driver.main()
