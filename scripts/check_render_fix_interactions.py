"""Targeted real-app checks after render fixes; dedicated synthetic DB only."""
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
    from tests.mysql_support import get_test_connection,test_database_name
    from src.database.active_kpis import get_active_kpis
    from src.ui.shared.formatters import number, percent
    cfg=json.loads((ROOT/'docs/screenshots/render-fix/fixture.json').read_text())
    factory=lambda:get_test_connection(database=test_database_name(cfg['database']))
    baseline=get_active_kpis(include_context=True,connection_factory=factory)
    assert baseline['publication']['publication_id']==cfg['publication']
    marketing=baseline['context']['marketing'][0]['id']
    filtered=get_active_kpis(marketing_id=marketing,include_context=True,connection_factory=factory)
    secret=json.loads((ROOT/'tests/.interaction-browser-secret.json').read_text())
    report={}
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        await c.call('Emulation.setDeviceMetricsOverride',width=982,height=776,deviceScaleFactor=1.25,mobile=False)
        async def wait(expression):
            for _ in range(600):
                if await c.evaluate(expression):return
                await asyncio.sleep(.025)
            raise AssertionError('Interaction condition not reached; values omitted')
        async def press(expression):
            point=await c.evaluate('(()=>{const e='+expression+';e.scrollIntoView({block:"center",behavior:"instant"});const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
        async def idle():
            await wait('document.querySelector("[data-testid=stApp]").dataset.testScriptState==="notRunning" && !document.querySelector(".bmt-page-loading")')
        async def photo(name):
            await c.evaluate('document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))')
            png=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            (output/(name+'.png')).write_bytes(base64.b64decode(png['data']))
        async def quality_matches(result):
            count=number(result['kpis']['active_contracts']);ratio=percent(result['kpis']['npf_percent'])
            await wait('document.querySelector(".qp-detail-table tfoot td")?.textContent==='+json.dumps(count)+' && document.querySelector(".qp-npf-value [data-bmt-count]")?.dataset.bmtFinal==='+json.dumps(ratio))
            await idle()
        await c.call('Page.navigate',url=url)
        await wait('!!document.querySelector("input[type=password]")');await idle()
        for selector,value in [('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])]:
            await press('document.querySelector('+json.dumps(selector)+')');await c.call('Input.insertText',text=value)
        await press('document.querySelector("[data-testid=stFormSubmitButton] button")')
        await wait('!!document.querySelector(".bmt-kpi")');await idle()
        if os.getenv('BI_BMT_HISTORY_PAINT_ONLY')=='1':
            await press('document.querySelector(".st-key-executive_history_trends_link a")')
            await wait('!!document.querySelector(".rt-table-scroll table")');await idle()
            summary='[...document.querySelectorAll("summary")].find(e=>e.textContent.includes("Riwayat pencatatan, unggah, dan publikasi"))'
            await press(summary)
            await wait('!!document.querySelector("[data-testid=stDataFrame] canvas")');await idle()
            await c.evaluate('document.querySelector("[data-testid=stDataFrame]").scrollIntoView({block:"center",behavior:"instant"})')
            await wait('!![...document.querySelectorAll("[data-testid=stDataFrame] canvas")].find(e=>e.width>0&&e.height>0&&e.getBoundingClientRect().bottom>0&&e.getBoundingClientRect().top<innerHeight)')
            await photo('history-dataframe-visible-982')
            (output/'paint.json').write_text(json.dumps({'history_canvas_in_viewport':True,'width':982,'height':776,'dpr':1.25}))
            print('History dataframe canvas visible after opening and controlled scroll; synthetic DB only.')
            return
        await press('document.querySelector(".st-key-executive_quality_link a")')
        await quality_matches(baseline)
        await press('document.querySelector(\'[role=combobox][aria-label="Marketing"]\')')
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
        await wait('document.querySelectorAll("[role=option]").length>=2')
        await press('[...document.querySelectorAll("[role=option]")][1]')
        await quality_matches(filtered)
        report['native_filter_matches_service']=True
        await press('[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset filter"))')
        await quality_matches(baseline)
        report['reset_matches_service_same_publication']=True
        await wait('window.BMTMotion.inspect().active===0')
        await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0)')
        await photo('quality-982')
        await press('document.querySelector(".st-key-executive_history_trends_link a")')
        await wait('!!document.querySelector(".rt-table-scroll table")');await idle()
        assert not await c.evaluate('!!document.querySelector("[data-testid=stDataFrame]")')
        report['history_closed_no_dataframe']=True
        await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0)')
        await photo('history-closed-982')
        summary='[...document.querySelectorAll("summary")].find(e=>e.textContent.includes("Riwayat pencatatan, unggah, dan publikasi"))'
        await press(summary)
        await wait('!!document.querySelector("[data-testid=stDataFrame]")');await idle()
        await photo('history-open-982')
        report['history_open_real_dataframe']=True
        await press(summary)
        await wait('!document.querySelector("[data-testid=stDataFrame]")');await idle()
        report['history_close_removes_dataframe']=True
        with factory() as connection:
            with connection.cursor() as q:q.execute('DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s',(cfg['user_id'],'executive'))
            connection.commit()
        try:
            await press('document.querySelector(".st-key-executive_quality_link a")')
            await wait('!!document.querySelector("input[type=password]") && !window.BMTMotion')
            await idle()
            assert await c.evaluate('document.querySelector("[data-testid=stMain]").getBoundingClientRect().x===0 && !document.querySelector(".st-key-executive_sidebar")')
            report['runtime_mode_role_revocation_and_clean_login']=True
        finally:
            with factory() as connection:
                with connection.cursor() as q:q.execute('INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)',(cfg['user_id'],'executive'))
                connection.commit()
        (output/'interactions.json').write_text(json.dumps(report,indent=2))
        print('Six real-app interaction checks passed: filter/reset, history closed/open/close, role revocation. Synthetic DB only.')


if __name__=='__main__':driver.check=check;driver.main()
