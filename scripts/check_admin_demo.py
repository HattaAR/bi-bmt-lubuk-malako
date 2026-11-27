"""Exercise the presentation kit through app.py and real admin authentication."""
import asyncio
import base64
from decimal import Decimal
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import demo_admin as demo
OUT=demo.HOME/'bukti'


def snapshot():
    cfg=demo.load_demo()
    from src.database.active_kpis import get_active_kpis
    return get_active_kpis(connection_factory=lambda:demo.demo_connection(cfg['database']))


def reconcile(index):
    current=snapshot();target=json.loads((demo.HOME/'expected-kpi.json').read_text())[
        'demo_01_valid.xlsx' if index==1 else 'demo_02_pembaruan.xlsx']
    assert current['status']=='available'
    assert current['kpis']['active_contracts']==target['contracts']
    for key in ('original_principal','outstanding_principal','overdue_principal','npf_outstanding'):
        assert current['kpis'][key]==Decimal(target[key])
    assert abs(current['kpis']['npf_percent']-Decimal(target['npf_percent']))<Decimal('1e-24')
    assert current['kpis']['contracts_with_arrears']==target['contracts_with_arrears']
    assert current['npf_contracts']==target['npf_contracts']
    assert {r['code']:r['contracts'] for r in current['composition'] if r['code']!='UNKNOWN'}==target['collectibility']
    assert current['unknown_collectibility_contracts']==0
    assert current['publication']['position_date']==demo.metadata(index)['position_date']
    assert not current['capabilities']['position_trends']
    return current


async def check(ws_url,url,output,check_feedback=False):
    from websockets.asyncio.client import connect
    from scripts.check_login_visual import CDP
    cfg=demo.load_demo();folder=demo.PRIVATE/cfg['generation']
    accounts=json.loads((folder/'browser-accounts.json').read_text())
    report=dict(checks={},publications=[],source_database=cfg['database'])
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront');await c.call('DOM.enable')
        print('Demo browser attached.',flush=True)
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
        async def wait(js):
            for _ in range(300):
                if await c.evaluate(js):return
                await asyncio.sleep(.035)
            await photo('failure')
            (output/'failure.json').write_text(json.dumps(dict(condition=js,stage=await c.evaluate("[...document.querySelectorAll('.adm-step')].findIndex(e=>e.classList.contains('active'))+1")),indent=2))
            raise AssertionError('Browser demo condition not met: '+js[:160])
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        async def click(selector):
            await c.evaluate('document.querySelector('+json.dumps(selector)+').scrollIntoView({block:"center",behavior:"instant"})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(r))')
            point=await c.evaluate('(()=>{let r=document.querySelector('+json.dumps(selector)+').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):
                await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
            await asyncio.sleep(.12)  # test-side native input/rerun settlement only
        async def button(key):
            selector='.st-key-'+key+' button'
            await wait('!!document.querySelector('+json.dumps(selector)+') && !document.querySelector('+json.dumps(selector)+').disabled')
            await click(selector);await idle()
        async def fill(selector,value,commit=True):
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='a',code='KeyA',modifiers=2,windowsVirtualKeyCode=65)
            await c.call('Input.insertText',text=value)
            if commit:
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
                await idle()
        async def login(executive=False):
            await wait('!!document.querySelector("input[type=password]")');await idle()
            print('Demo login form ready.',flush=True)
            await fill('input[aria-label=Username]',accounts['executive_username' if executive else 'username'],commit=False)
            await fill('input[type=password]',accounts['executive_password' if executive else 'password'],commit=False)
            await click('[data-testid=stFormSubmitButton] button')
            await wait('!document.querySelector("input[type=password]") && !!document.querySelector("section[data-testid=stSidebar]")');await idle()
            assert await c.evaluate('!!document.querySelector(".bmt-demo-marker")')
            print('Demo role authenticated: '+('executive' if executive else 'admin'),flush=True)
        async def logout(executive=False):
            if executive:
                await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.innerText.includes('Keluar')).click()")
            else:await button('admin_logout')
            await wait('!!document.querySelector("input[type=password]")');await idle()
        async def checkbox(key,desired):
            selector='.st-key-'+key+' input'
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            if await c.evaluate('document.querySelector('+json.dumps(selector)+').checked')!=desired:
                await click('.st-key-'+key+' label')
                await wait('document.querySelector('+json.dumps(selector)+').checked==='+str(desired).lower())
                await idle()
        async def choose_month(month):
            await wait('!document.querySelector(".st-key-admin_export_month [role=combobox]").disabled')
            await click('.st-key-admin_export_month button[aria-label=Open]')
            await wait('document.querySelectorAll("[role=option]").length>2')
            await c.evaluate('[...document.querySelectorAll("[role=option]")].find(e=>e.innerText.trim()==='+json.dumps(month)+').click()');await idle()
        async def date_field(key,value):
            for part,token in (('day',value.strftime('%d')),('month',value.strftime('%m')),('year',value.strftime('%Y'))):
                selector='.st-key-'+key+' [role=spinbutton][data-type='+part+']'
                await wait('!!document.querySelector('+json.dumps(selector)+')')
                await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
                for digit in token:
                    for kind in ('keyDown','keyUp'):
                        await c.call('Input.dispatchKeyEvent',type=kind,key=digit,code='Digit'+digit,
                            windowsVirtualKeyCode=48+int(digit),**({'text':digit} if kind=='keyDown' else {}))
            for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',windowsVirtualKeyCode=9)
            await c.evaluate("document.querySelector('.bmt-page-header h1').click()")
            await wait('document.querySelector('+json.dumps('.st-key-'+key+' input[type=date]')+').value==='+json.dumps(value.isoformat()));await idle()
        async def upload(index,name):
            values=demo.metadata(index)
            await wait('!!document.querySelector("input[type=file]")');await idle()
            print('Filling demo metadata: '+name,flush=True)
            await fill('.st-key-admin_report_name input',values['report_name'])
            await fill('.st-key-admin_scope textarea',values['scope_description'])
            await checkbox('admin_export_unknown',False)
            print('Selecting export month.',flush=True)
            await choose_month('Agustus' if index==1 else 'September')
            await fill('.st-key-admin_export_year input','2026')
            await date_field('admin_export_date',values['export_date'])
            print('Export date entered.',flush=True)
            await checkbox('admin_position_unknown',False)
            await date_field('admin_position_date',values['position_date'])
            document=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=document['root']['nodeId'],selector='input[type=file]')
            await c.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(demo.HOME/'files'/name)])
            await wait('document.querySelector(".st-key-admin_files").innerText.includes('+json.dumps(name)+')')
            await idle();await photo('file-'+str(index)+'-upload' if name!='demo_03_validasi_gagal.xlsx' else 'invalid-upload')
        await c.call('Page.navigate',url=url);await login()
        if os.getenv('BI_BMT_DEMO_SMOKE_ONLY')=='1':
            assert snapshot()['publication'] is None
            await photo('initial-admin')
            await logout();await login(executive=True)
            await wait('document.body.innerText.includes("Belum ada publikasi")');await idle()
            await photo('initial-dashboard-empty')
            await logout(executive=True)
            assert snapshot()['publication'] is None
            (output/'smoke.json').write_text(json.dumps(dict(database=cfg['database'],
                initial_empty=True,admin_and_executive_login=True,marker_visible=True,logout=True)))
            print('Fresh presentation generation verified: both roles and empty publication.');return
        for index,name in ((1,'demo_01_valid.xlsx'),(2,'demo_02_pembaruan.xlsx')):
            existing=snapshot()['publication']
            resumed=bool(existing and existing['position_date']==demo.metadata(index)['position_date'])
            if not resumed:
                await upload(index,name)
                await button('admin_validate');await wait('!!document.querySelector(".st-key-admin_load button")');await idle()
                assert await c.evaluate('!document.querySelector(".adm-status.blocking")')
                await c.evaluate("document.querySelector('.st-key-admin_checks').scrollIntoView({block:'center'})")
                await photo(f'file-{index}-validation')
                await checkbox('admin_warning_ack',True)
                await button('admin_load');await wait('!!document.querySelector(".st-key-admin_preview button")')
                await button('admin_preview');await wait('!!document.querySelector(".st-key-admin_publish button")')
                assert await c.evaluate('document.querySelector(".st-key-admin_publish button").disabled')
                await c.evaluate("document.querySelector('.st-key-admin_publish_impact').scrollIntoView({block:'center'})")
                await photo(f'file-{index}-preview')
                await checkbox('admin_publish_ack',True);await button('admin_publish')
                await wait('document.body.innerText.includes("Menjadi sumber aktif dashboard")');await idle()
            current=reconcile(index)
            report['publications'].append(dict(publication_id=current['publication']['publication_id'],
                dataset_id=current['publication']['dataset_version_id'],kpis=current['kpis']))
            if not resumed:await photo(f'file-{index}-published')
            (output/'progress.json').write_text(json.dumps(report,indent=2,default=str))
            await logout();await login(executive=True)
            await wait('!!document.querySelector(".home-header")');await idle()
            await wait('document.querySelector(".home-header").innerText.includes('+json.dumps(values_date(index))+')')
            from src.ui.shared.formatters import percent,compact_rupiah
            expected=json.loads((demo.HOME/'expected-kpi.json').read_text())[name]
            await wait('document.body.innerText.includes('+json.dumps(percent(Decimal(expected['npf_percent'])))+')')
            # Match the actual visual spans, not the screen-reader final text
            # that exists before count-up finishes. Do not change app animation.
            await wait("!!window.BMTMotion && window.BMTMotion.inspect().started>0 && window.BMTMotion.inspect().active===0 && document.querySelectorAll('.home-kpis [data-bmt-count]').length===4 && [...document.querySelectorAll('.home-kpis [data-bmt-count], .home-visuals [data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]')?.textContent===e.dataset.bmtFinal)")
            visual=await c.evaluate("[...document.querySelectorAll('.home-kpis [data-bmt-count]')].map(e=>e.querySelector('[aria-hidden=true]').textContent)")
            assert visual==[str(expected['contracts']),compact_rupiah(Decimal(expected['outstanding_principal'])),
                compact_rupiah(Decimal(expected['overdue_principal'])),percent(Decimal(expected['npf_percent']))]
            report['checks'][f'dashboard_{index}_visual_values_final']=True
            await photo(f'file-{index}-dashboard')
            await logout(executive=True);await login()
        await c.evaluate("document.querySelector('.st-key-admin_nav_admin_history a').click()")
        await wait('document.querySelector("h1")?.innerText==="Riwayat Unggahan"');await idle()
        await wait('document.body.innerText.includes("Demo Fiktif")')
        await photo('history-two-publications')
        body=await c.evaluate('document.body.innerText')
        assert 'Juli 2026' in body and 'Agustus 2026' in body and 'Digunakan dashboard' in body
        report['checks']['two_publications_and_history']=True
        await c.evaluate("document.querySelector('.st-key-admin_nav_admin_upload a').click()")
        await wait('!!document.querySelector("input[type=file]")')
        before=snapshot()['publication']
        await upload(2,'demo_03_validasi_gagal.xlsx');await button('admin_validate')
        await wait('!!document.querySelector(".adm-status.blocking")');await idle()
        assert await c.evaluate('document.querySelector(".st-key-admin_load button").disabled')
        assert not await c.evaluate('!!document.querySelector(".st-key-admin_publish button")')
        await c.evaluate("document.querySelector('.st-key-admin_checks').scrollIntoView({block:'center'})")
        await photo('invalid-blocked')
        assert snapshot()['publication']==before
        report['checks']['invalid_cannot_load_or_publish_and_pointer_unchanged']=True
        report['checks']['two_snapshots_reconciled_separately']=True
        await logout()
        (output/'browser.json').write_text(json.dumps(report,indent=2,default=str))
        print('Three demo files exercised through real admin UI; production not targeted.')


def values_date(index):return '31-07-2026' if index==1 else '31-08-2026'


if __name__=='__main__':
    from scripts import check_login_visual as driver
    if '--smoke-only' in sys.argv[1:]:os.environ['BI_BMT_DEMO_SMOKE_ONLY']='1'
    cfg=demo.load_demo();OUT.mkdir(parents=True,exist_ok=True);driver.check=check
    sys.argv=[sys.argv[0],'--url',f'http://127.0.0.1:{cfg["port"]}','--output',str(OUT)]
    driver.main()
