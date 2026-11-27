"""Actual app navigation/counter timing, no real accounts or portfolio logs."""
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
OUT=ROOT/'docs/screenshots/motion-recovery'

async def check(ws_url,url,output,check_feedback=False):
    private=json.loads((ROOT/'tests/.motion-recovery-secret.json').read_text())
    phase=os.getenv('BMT_RECOVERY_PHASE','before')
    async with connect(ws_url,max_size=24000000) as ws:
        c=CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        c.session=(await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True))['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        await c.call('Emulation.setDeviceMetricsOverride',width=982,height=776,deviceScaleFactor=1.25,mobile=False)
        async def wait(expr):
            for _ in range(800):
                if await c.evaluate(expr):return
                await asyncio.sleep(.025)
            print(json.dumps(await c.evaluate("({login:!!document.querySelector('input[type=password]'),bridge:document.body.innerText.includes('Menyiapkan sesi browser'),error:!!document.querySelector('[data-testid=stException]'),state:document.querySelector('[data-testid=stApp]')?.dataset.testScriptState})")))
            raise AssertionError(expr)
        async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
        await c.call('Page.navigate',url=url+'/konsentrasi')
        await wait("!!document.querySelector('input[type=password]')");await idle()
        for selector,key in [('input[aria-label=Username]','executive_username'),('input[type=password]','executive_password')]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            await c.call('Input.insertText',text=private[key])
        await c.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
        await wait("!!document.querySelector('.cn-root')");await idle()
        await c.evaluate("window.__motionEvents=[];window.addEventListener('bmt:motion',e=>window.__motionEvents.push(e.detail));")
        async def nav(key):
            selector='.st-key-executive_'+key+'_link a'
            await c.evaluate('document.querySelector('+json.dumps(selector)+').click()')
        async def measure(action,selector):
            await c.evaluate("window.__stage={start:performance.now(),events:window.__motionEvents.length};")
            await action()
            await wait('!!document.querySelector('+json.dumps(selector)+')')
            first=await c.evaluate('performance.now()-window.__stage.start')
            await idle()
            done=await c.evaluate('performance.now()-window.__stage.start')
            await asyncio.sleep(1.1)
            state=await c.evaluate("({motion:window.BMTMotion?.inspect(),boundary:window.BMTMotion?.domBoundary,events:window.__motionEvents.slice(window.__stage.events),runtime:!!document.querySelector('[data-bmt-runtime]'),numbers:document.querySelectorAll('.cn-root [data-bmt-count]').length,overflow:document.documentElement.scrollWidth>innerWidth})")
            return dict(first_ms=round(first),done_ms=round(done),**state)
        report={}
        for n in range(0 if phase in ('interactions','lifecycle','final','font') else 3):
            report['home_'+str(n)]=await measure(lambda:nav('home'),'.home-plot')
            report['concentration_'+str(n)]=await measure(lambda:nav('concentration'),'.cn-root')
        if phase=='font':
            report['font']=await c.evaluate("[...document.querySelectorAll('.cn-summary-total strong,.cn-summary-total strong *')].map(e=>({tag:e.tagName,cls:e.className,size:getComputedStyle(e).fontSize,color:getComputedStyle(e).color}))")
            print(json.dumps(report['font']))
        if phase=='lifecycle':
            origin=await c.evaluate('performance.timeOrigin')
            await c.call('Page.reload')
            for _ in range(800):
                try:
                    if await c.evaluate('performance.timeOrigin!=='+json.dumps(origin)+' && !!document.querySelector(".cn-root")'):break
                except RuntimeError:pass
                await asyncio.sleep(.025)
            else:raise AssertionError('Refresh lost the authenticated page')
            await idle()
            css=ROOT/'assets/css/concentration.css';original=css.read_bytes()
            try:
                css.write_bytes(original+b'\n.cn-root { --bmt-live-check: 1; }\n')
                await wait("getComputedStyle(document.querySelector('.cn-root')).getPropertyValue('--bmt-live-check').trim()==='1'")
                await idle()
            finally:css.write_bytes(original)
            await wait("getComputedStyle(document.querySelector('.cn-root')).getPropertyValue('--bmt-live-check').trim()!== '1'")
            await idle();await asyncio.sleep(1.1)
            assert await c.evaluate("!!window.BMTMotion && document.querySelectorAll('.cn-root [data-bmt-count]').length>0")
            report['refresh_and_live_css_preserve_auth_and_motion']=True
            source=ROOT/'src/ui/executive/concentration.py';original_source=source.read_bytes()
            try:
                source.write_bytes(original_source.replace(b'Sebaran Pembiayaan per ',b'Sebaran Pembiayaan per [uji] ',1))
                await wait("document.body.innerText.includes('Sebaran Pembiayaan per [uji]')")
                await idle()
            finally:source.write_bytes(original_source)
            await wait("!document.body.innerText.includes('Sebaran Pembiayaan per [uji]')")
            await idle()
            report['live_python_component_updates']=True
            await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.textContent.includes('Keluar')).click()")
            await wait("!!document.querySelector('input[type=password]')");await idle()
            assert await c.evaluate("!window.BMTMotion && !document.querySelector('.cn-root')")
            report['logout_removes_motion_controller']=True
        if phase in ('after','interactions','final'):
            frames=[];samples=[]
            async def record(label,action):
                await action()
                for _ in range(15):
                    samples.append(await c.evaluate("({at:performance.now(),label:"+json.dumps(label)+",values:[...document.querySelectorAll('.cn-root [data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,text:e.querySelector('[aria-hidden=true]').textContent})),active:window.BMTMotion.inspect().active})"))
                    image=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
                    frames.append((samples[-1]['at'],base64.b64decode(image['data'])))
                    await asyncio.sleep(.06)
                await idle()
                assert await c.evaluate("[...document.querySelectorAll('.cn-root [data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
            async def metric(value):
                await c.evaluate("document.querySelector('.cn-switch [data-metric="+value+"]').click()")
            async def choose(label):
                selector='[role=combobox][aria-label='+json.dumps(label)+']'
                point=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center"});let r=e.closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
                for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
                await wait("document.querySelectorAll('[role=option]').length>1")
                token=await c.evaluate("document.querySelector('.cn-root').dataset.bmtSnapshot")
                await c.evaluate("document.querySelectorAll('[role=option]')[1].click()")
                await wait("document.querySelector('.cn-root').dataset.bmtSnapshot!=="+json.dumps(token))
            async def reset():
                token=await c.evaluate("document.querySelector('.cn-root').dataset.bmtSnapshot")
                await c.evaluate("[...document.querySelectorAll('button')].find(e=>e.textContent.includes('Reset filter')).click()")
                await wait("document.querySelector('.cn-root').dataset.bmtSnapshot!=="+json.dumps(token))
            await record('metric-contracts',lambda:metric('contracts'))
            await record('metric-outstanding',lambda:metric('outstanding'))
            if phase in ('interactions','final'):
                await record('filter-marketing',lambda:choose('Marketing'))
                await record('filter-sector',lambda:choose('Sektor'))
                await record('reset',reset)
                await nav('quality');await wait("!!document.querySelector('.qp-npf')");await idle();await asyncio.sleep(1.1)
                assert await c.evaluate("window.BMTMotion.inspect().active===0 && !!document.querySelector('[data-bmt-quality-donut]')")
                report['quality_regression']=True
                await nav('home');await wait("!!document.querySelector('.home-plot')");await idle();await asyncio.sleep(1.1)
                assert await c.evaluate("[...document.querySelectorAll('.home-plot [data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
                report['home_regression']=True
                await nav('concentration');await wait("!!document.querySelector('.cn-root')");await idle();await asyncio.sleep(1.1)
            # Rapid changes: latest event wins, no interpolated contract/rupiah units.
            await metric('contracts');await asyncio.sleep(.1)
            await metric('outstanding');await idle();await asyncio.sleep(1.1)
            assert await c.evaluate("document.querySelector('.cn-root').dataset.metric==='outstanding'")
            before=await c.evaluate('window.BMTMotion.inspect().started')
            await c.evaluate("document.querySelector('.cn-tile').click()")
            await asyncio.sleep(.15)
            assert await c.evaluate('window.BMTMotion.inspect().started')==before
            report['highlight_does_not_replay']=True
            await c.evaluate("document.querySelector('.cn-clear').click()")
            await c.evaluate("document.querySelector('.cn-tile').focus()")
            assert await c.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth)>=2")
            assert await c.evaluate("getComputedStyle(document.querySelector('.cn-summary-total [aria-hidden=true]')).fontSize===getComputedStyle(document.querySelector('.cn-summary-total>strong')).fontSize")
            assert await c.evaluate("[...document.getAnimations()].every(a=>!a.effect?.target?.closest('[data-testid=stSidebar]'))")
            report['keyboard_focus_and_summary_font']=True
            for width,height,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
                await c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=dpr,mobile=False)
                await asyncio.sleep(.2)
                assert not await c.evaluate('document.documentElement.scrollWidth>innerWidth')
                image=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
                (output/('final-'+str(width)+'.png')).write_bytes(base64.b64decode(image['data']))
            await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
            await metric('contracts');await idle()
            assert await c.evaluate("window.BMTMotion.inspect().active===0 && [...document.querySelectorAll('.cn-root [data-bmt-count]')].every(e=>e.querySelector('[aria-hidden=true]').textContent===e.dataset.bmtFinal)")
            report['reduced_motion_exact_final']=True
            assert any(s['values'] and any(v['text']!=v['final'] for v in s['values']) for s in samples),'Counter never moved'
            assert any(s['active']>0 for s in samples),'Motion never active'
            (output/'frames.json').write_text(json.dumps(samples,indent=2))
            from PIL import Image
            import io
            pictures=[Image.open(io.BytesIO(raw)).convert('RGB') for _,raw in frames]
            durations=[max(20,round(frames[i+1][0]-frames[i][0])) for i in range(len(frames)-1)]+[400]
            pictures[0].save(output/'motion.gif',save_all=True,append_images=pictures[1:],duration=durations,loop=0)
        shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
        (output/(phase+'.png')).write_bytes(base64.b64decode(shot['data']))
        (output/(phase+'.json')).write_text(json.dumps(report,indent=2))
        print('Stage timing and motion evidence saved; no credentials printed.')

if __name__=='__main__':driver.check=check;driver.main()
