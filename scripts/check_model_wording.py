"""Scoped wording review using existing model fixture and official launcher.

No production login, auth bypass, bulk inference, or configuration changes.
"""
import argparse
import asyncio
import base64
import json
import os
from pathlib import Path
import socket
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/model-wording'
SECRET=ROOT/'tests/.model-wording-secret.json'
PORT=8574


def fixture():
    from scripts import model_ui_fixture as module
    module.OUT=OUT;module.SECRET=SECRET
    return module


def prepare():
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1',PORT))==0:raise ValueError('Test port occupied')
    fixture().prepare()
    path=OUT/'fixture.json';cfg=json.loads(path.read_text());cfg['port']=PORT
    path.write_text(json.dumps(cfg))
    # Additional immutable baseline for presentation-only changes.
    import hashlib
    paths=[ROOT/'.env',ROOT/'scripts/run_dashboard.py',ROOT/'src/services/model_inference.py',
        ROOT/'src/services/model_features.py',ROOT/'src/services/model_ui.py',
        ROOT/'src/database/monitoring.py',ROOT/'src/database/model_input.py',ROOT/'src/auth/actions.py',
        *[p for p in (ROOT/'requirements').rglob('*') if p.is_file()]]
    (OUT/'wording-protected.json').write_text(json.dumps({p.relative_to(ROOT).as_posix():
        hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2))


async def browser(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    cfg=json.loads((OUT/'fixture.json').read_text());private=json.loads(SECRET.read_text())
    from tests.mysql_support import test_database_name
    test_database_name(cfg['database'])
    phase=os.environ['BI_BMT_WORDING_PHASE'];report=dict(phase=phase,views=[],checks={})
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws)
        t=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable')
        await c.call('Page.bringToFront')
        print('Browser target attached.',flush=True)
        async def wait(js):
            for _ in range(700):
                if await c.evaluate(js):return
                await asyncio.sleep(.035)
            await photo('failure');raise AssertionError('Browser condition not met: '+js[:180])
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def click(selector):await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def button(text):
            await c.evaluate('(()=>{let e=[...document.querySelectorAll("button")].find(e=>e.innerText.includes('+json.dumps(text)+'));if(!e)throw Error("Missing button");e.click()})()')
        async def input_text(selector,value,commit=True):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            for kind in ('keyDown','keyUp'):
                await c.call('Input.dispatchKeyEvent',type=kind,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            await c.call('Input.insertText',text=value)
            if commit:
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Enter',windowsVirtualKeyCode=13)
        async def navigate(key,title):
            await click('.st-key-executive_'+key+'_link a')
            await wait('document.querySelector("h1")?.innerText==='+json.dumps(title));await idle()
        async def detail(index,status):
            code=f'PB-{cfg["dataset"]:06d}-{cfg["facts"][index]:06d}'
            await input_text('input[aria-label="Cari kode pembiayaan"]',code)
            await wait('document.querySelectorAll(".pm-table button[data-detail]").length===1 && document.querySelector(".pm-table button[data-detail]").dataset.detail==='+json.dumps(code));await idle()
            await click('.pm-table button[data-detail]');await wait('!!document.querySelector("[data-model-status='+status+']")');await idle()
            await wait('!!document.querySelector(".st-key-model_analysis [data-testid=stMetricValue]")')
            await c.evaluate("document.querySelector('.st-key-model_analysis').scrollIntoView({block:'center'})")
        async def close():await button('Kembali ke daftar');await wait('!document.querySelector("[role=dialog]")');await idle()
        await c.call('Page.navigate',url=url)
        await wait('!!document.querySelector("input[type=password]")');await idle()
        print('Login form ready.',flush=True)
        await input_text('input[aria-label=Username]',private['username'],commit=False)
        await c.evaluate('document.querySelector("input[type=password]").focus()')
        await c.call('Input.insertText',text=private['password'])
        await click('[data-testid=stFormSubmitButton] button')
        await wait('!!document.querySelector(".st-key-executive_monitoring_link a")');await idle()
        print('Synthetic executive logged in.',flush=True)
        await navigate('monitoring','Pemantauan & Prioritas')
        for w,h,dpr in ((1366,768,1),(1440,900,1),(982,776,1.25)):
            await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
            await idle()
            await button('Dasar daftar');await wait('!!document.querySelector("[data-testid=stPopoverBody]")')
            basis=await c.evaluate('document.querySelector("[data-testid=stPopoverBody]").innerText')
            if phase=='after':
                assert 'Lancar tetap dapat muncul' in basis and 'tidak ditentukan oleh skor model' in basis
                assert 'tumpang tindih' in basis or 'beririsan' in basis
            await photo(f'basis-{w}')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Escape',windowsVirtualKeyCode=27)
            await detail(0,'scored')
            geometry=await c.evaluate("""(()=>{let p=document.querySelector('.st-key-model_analysis'),d=document.querySelector('[role=dialog]'),
                l=p.querySelector('[data-testid=stMetricLabel]')||p.querySelector('label'),r=d.getBoundingClientRect();return {
                width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,
                dialogInside:r.x>=0&&r.right<=innerWidth+1,label:l?.innerText,labelOverflow:l?l.scrollWidth>l.clientWidth+1:null,
                panel:p.innerText,score:p.querySelector('[data-testid=stMetricValue]').innerText}})()""")
            assert not geometry['overflow'] and geometry['dialogInside']
            if phase=='after':
                assert geometry['label']=='Skor model untuk keterlambatan penyelesaian'
                assert not geometry['labelOverflow']
                assert 'bukan label kelas' in geometry['panel'] and 'tidak menentukan status Lancar/Macet' in geometry['panel']
                assert geometry['panel'].count('belum dikalibrasi')==1
                assert 'Riwayat revisi jatuh tempo belum diketahui' in geometry['panel']
            # Synthetic score only; no production input/score is written by this script.
            await photo(f'detail-{w}')
            geometry.pop('panel');report['views'].append(geometry)
            await close()
        for i,status in ((1,'invalid_input'),(2,'out_of_training_range'),(0,'model_unavailable')):
            if status=='model_unavailable':(OUT/'fault-model').write_text('synthetic fixture fault')
            try:
                await detail(i,status)
                assert await c.evaluate("document.querySelector('.st-key-model_analysis [data-testid=stMetricValue]').innerText==='—'")
                await photo(status);await close()
            finally:
                if (OUT/'fault-model').exists():(OUT/'fault-model').unlink()
        report['checks']['unavailable_uses_dash_with_reason']=True
        await navigate('methodology','Model & Metodologi')
        await c.evaluate("[...document.querySelectorAll('[role=tab]')].find(e=>e.innerText.includes('Evaluasi Model')).click()")
        await wait('!!document.querySelector(".mm-verified-evaluation")');await idle()
        if phase=='after':
            body=await c.evaluate('document.body.innerText')
            assert 'kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal' in body
            assert 'keterlambatan angsuran bulanan' in body
        await c.evaluate("document.querySelector('.mm-verified-evaluation').scrollIntoView({block:'center'})")
        await photo('methodology-evaluation')
        await button('Keluar');await wait('!!document.querySelector("input[type=password]")');await idle()
        report['checks']['logout']=True
        (output/'browser.json').write_text(json.dumps(report,indent=2))
        print('Synthetic wording browser check complete: '+phase)


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','before','after','finalize'))
    action=p.parse_args().action
    if action=='prepare':prepare()
    elif action=='serve':fixture().serve()
    elif action=='finalize':
        import hashlib
        paths=json.loads((OUT/'wording-protected.json').read_text())
        assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in paths.items())
        fixture().finalize()
    else:
        from scripts import check_login_visual as driver
        os.environ['BI_BMT_WORDING_PHASE']=action;driver.check=browser
        sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{PORT}','--output',str(OUT/action)]
        driver.main()


if __name__=='__main__':main()
