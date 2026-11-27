"""Inspect only the anonymous page of an existing app; never submits login."""
import asyncio
import hashlib
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]


async def check(ws_url,url,output,check_feedback=False):
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
        await c.call('Page.enable');await c.call('Page.navigate',url=url)
        for _ in range(400):
            if await c.evaluate("!!document.querySelector('input[type=password]') && document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning'"):break
            await asyncio.sleep(.025)
        else:raise AssertionError('Anonymous page unavailable; no credentials requested')
        styles=await c.evaluate('[...document.querySelectorAll("style")].map(e=>e.textContent)')
        expected=(ROOT/'assets/css/executive.css').read_text(encoding='utf-8-sig')
        result={'port':8501,'anonymous_only':True,'submitted_login':False,
                'executive_css_matches_disk':any(expected in text for text in styles),
                'executive_css_sha256':hashlib.sha256(expected.encode()).hexdigest(),
                'expected_motion_version':hashlib.sha256((ROOT/'assets/js/motion.js').read_bytes()).hexdigest()[:12],
                'authenticated_runtime_verified':False,
                'reason':'Cannot inspect the already-authenticated user browser from this isolated anonymous session.'}
        (output/'public-source.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result))


if __name__=='__main__':driver.check=check;driver.main()
