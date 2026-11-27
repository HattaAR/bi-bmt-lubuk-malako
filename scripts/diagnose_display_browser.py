"""Stage timing on the real app, one viewport, on/off motion; synthetic login."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
from websockets.asyncio.client import connect
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=Path(os.getenv('BI_BMT_DIAG_OUTPUT',ROOT/'docs/screenshots/display-diagnosis'))
mode=sys.argv.pop(1) if len(sys.argv)>1 and sys.argv[1] in ('on','off','detail','wire') else 'on'


class DiagnosticCDP(driver.CDP):
    def __init__(self,ws):
        super().__init__(ws);self.frames=[];self.epoch_offset=0

    async def call(self,method,**params):
        self.counter+=1
        message={'id':self.counter,'method':method,'params':params}
        if self.session:message['sessionId']=self.session
        await self.websocket.send(json.dumps(message))
        while True:
            reply=json.loads(await asyncio.wait_for(self.websocket.recv(),15))
            if reply.get('method')=='Network.webSocketFrameReceived' and self.epoch_offset:
                event=reply['params'];frame=event['response']
                if frame['opcode']==2:
                    raw=base64.b64decode(frame['payloadData'])
                    msg=ForwardMsg()
                    try:
                        msg.ParseFromString(raw)
                        kind=msg.WhichOneof('type');element=None;markers=[]
                        if kind=='delta' and msg.delta.WhichOneof('type')=='new_element':
                            element=msg.delta.new_element.WhichOneof('type')
                            if element=='html':
                                body=msg.delta.new_element.html.body
                                for marker in ('bmt-page-header','bmt-page-loading','qp-root','bmt-kpi'):
                                    if 'class="'+marker in body:markers.append(marker)
                        self.frames.append({'at':event['timestamp']*1000+self.epoch_offset,'bytes':len(raw),'message_type':kind,'element':element,'markers':markers})
                    except Exception:pass  # Never dump binary payloads or decoded values.
            if reply.get('id')==self.counter:
                if 'error' in reply:raise RuntimeError('Diagnostic CDP failed: '+method)
                return reply.get('result',{})


OBSERVER_DIAGNOSTIC="""(()=>{
 window.__displayDiagnostic={motionObserverCalls:0,motionObserverMs:0,longTasks:[]};
 const Original=window.MutationObserver;
 window.MutationObserver=class extends Original {
   constructor(callback){
     const motion=String(callback).includes('data-bmt-count');
     super((records,observer)=>{let start=performance.now();try{return callback(records,observer);}finally{if(motion){window.__displayDiagnostic.motionObserverCalls++;window.__displayDiagnostic.motionObserverMs+=performance.now()-start;}}});
   }
 };
 new PerformanceObserver(list=>{for(const entry of list.getEntries())window.__displayDiagnostic.longTasks.push({start:entry.startTime,duration:entry.duration});}).observe({type:'longtask',buffered:true});
})();"""


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads((OUTPUT/'fixture.json').read_text())
    assert cfg['database'].startswith('bi_bmt_test_')
    secret=json.loads((ROOT/'tests/.interaction-browser-secret.json').read_text())
    report={'mode':mode,'viewport':{'width':982,'height':776,'dpr':1.25},'samples':[],
            'cold_definition':'First measured navigation per page in fresh server/browser; Home was already opened by login.',
            'animation_off':'prefers-reduced-motion: reduce; CCv2 bootstrap and observers remain loaded.',
            'synthetic_only':True}
    async with connect(ws_url,max_size=16000000) as ws:
        c=DiagnosticCDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
        await c.call('Page.enable');await c.call('Network.enable');await c.call('Performance.enable');await c.call('Page.bringToFront')
        await c.call('Emulation.setDeviceMetricsOverride',width=982,height=776,deviceScaleFactor=1.25,mobile=False)
        await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce' if mode=='off' else 'no-preference'}])
        await c.call('Page.addScriptToEvaluateOnNewDocument',source=OBSERVER_DIAGNOSTIC)
        await c.call('Page.addScriptToEvaluateOnNewDocument',source=(ROOT/'docs/diagnostics/browser_display_probe.js').read_text())
        async def wait(expression):
            for _ in range(600):
                if await c.evaluate(expression):return
                await asyncio.sleep(.025)
            raise AssertionError('Display diagnosis timed out; no values logged')
        async def mouse(selector):
            point=await c.evaluate('(()=>{const e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center",behavior:"instant"});const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
            for kind in ('mousePressed','mouseReleased'):
                await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
        await c.call('Page.navigate',url=url)
        await wait("!!document.querySelector('input[type=password]') && document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning'")
        for selector,value in [('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            await c.call('Input.insertText',text=value)
        await c.evaluate('document.querySelector("[data-testid=stFormSubmitButton] button").click()')
        await wait("!!document.querySelector('.bmt-kpi') && !document.querySelector('.bmt-page-loading') && document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning' && !!window.BMTMotion")
        await wait('window.BMTMotion.inspect().active===0')
        clock={r['name']:r['value'] for r in (await c.call('Performance.getMetrics'))['metrics']}
        c.epoch_offset=await c.evaluate('performance.timeOrigin+performance.now()')-clock['Timestamp']*1000
        await c.evaluate('window.BMTDisplayProbe.autoScroll=true')
        order=['quality','concentration','marketing','monitoring','historical','simulation','history_trends','methodology','home']
        if mode=='detail':order=['quality','home','quality','history_trends','methodology']
        if mode=='wire':order=['quality','concentration','history_trends','methodology']
        if os.getenv('BI_BMT_DIAG_PAGES'):
            choices=os.environ['BI_BMT_DIAG_PAGES'].split(',')
            if not set(choices)<=set(order):raise ValueError('Unknown diagnostic pages')
            order=choices
        if os.getenv('BI_BMT_DIAG_TARGET'):
            wanted=os.environ['BI_BMT_DIAG_TARGET']
            if wanted not in order:raise ValueError('Unknown diagnostic page')
            order=[wanted]
        report['browser']=(await c.call('Browser.getVersion'))['product']
        for cycle in range(int(os.getenv('BI_BMT_DIAG_CYCLES',1 if mode in ('detail','wire') else 4))):
          for page in order:
            before=await c.evaluate('({observerCalls:window.__displayDiagnostic.motionObserverCalls,observerMs:window.__displayDiagnostic.motionObserverMs,resources:performance.getEntriesByType("resource").length})')
            count=await c.evaluate('window.BMTDisplayProbe.records.length')
            metrics_before={r['name']:r['value'] for r in (await c.call('Performance.getMetrics'))['metrics']}
            await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0);document.querySelector(".st-key-executive_'+page+'_link a").click()')
            interaction=None
            if os.getenv('BI_BMT_REAL_INTERACTIONS')=='1' and page=='quality' and cycle==0 and not any(r['page']=='quality' for r in report['samples']):
                await wait('window.BMTDisplayProbe.records.length>'+str(count)+' && !!window.BMTDisplayProbe.records.at(-1).table_visible_ms')
                interaction=await c.evaluate('({attempt_ms:performance.now()+performance.timeOrigin-window.BMTDisplayProbe.records.at(-1).click_epoch_ms,running:document.querySelector("[data-testid=stApp]").dataset.testScriptState,motion_active:window.BMTMotion.inspect().active})')
                await c.evaluate('window.__qualityFinal=document.querySelector(".qp-npf-value [data-bmt-count]")?.dataset.bmtFinal')
                await mouse('.qp-stacked button[data-pick="KL"]')
                await wait('document.querySelector(\'.qp-stacked button[data-pick="KL"]\').getAttribute("aria-pressed")==="true"')
                interaction['highlight_ack_ms']=await c.evaluate('performance.now()+performance.timeOrigin-window.BMTDisplayProbe.records.at(-1).click_epoch_ms')
                interaction['npf_unchanged']=await c.evaluate('window.__qualityFinal===document.querySelector(".qp-npf-value [data-bmt-count]")?.dataset.bmtFinal')
                interaction['native_attempt']=await c.evaluate('({ms:performance.now()+performance.timeOrigin-window.BMTDisplayProbe.records.at(-1).click_epoch_ms,running:document.querySelector("[data-testid=stApp]").dataset.testScriptState,disabled:document.querySelector(\'[role=combobox][aria-label="Marketing"]\').disabled||false})')
                await mouse('[role=combobox][aria-label="Marketing"]')
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
                await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                interaction['native_first_attempt_opened']=await c.evaluate('!!document.querySelector("[role=option]")')
                if not interaction['native_first_attempt_opened']:
                    await wait('document.querySelector("[data-testid=stApp]").dataset.testScriptState==="notRunning"')
                    await mouse('[role=combobox][aria-label="Marketing"]')
                    for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
                await wait('!!document.querySelector("[role=option]")')
                interaction['native_open_ack_ms']=await c.evaluate('performance.now()+performance.timeOrigin-window.BMTDisplayProbe.records.at(-1).click_epoch_ms')
                for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Escape',code='Escape',windowsVirtualKeyCode=27)
            await wait('window.BMTDisplayProbe.records.length>'+str(count)+' && window.BMTDisplayProbe.records.at(-1).page==='+json.dumps(page)+' && !window.BMTDisplayProbe.records.at(-1).cancelled && (!!window.BMTDisplayProbe.records.at(-1).finished_epoch_ms || window.BMTDisplayProbe.records.at(-1).timeout)')
            row=await c.evaluate('structuredClone(window.BMTDisplayProbe.records.at(-1))')
            row['cycle']=cycle
            if interaction:row['real_interaction']=interaction
            if row.get('timeout'):
                row['debug']=await c.evaluate('({state:document.querySelector("[data-testid=stApp]").dataset.testScriptState,loading:!!document.querySelector(".bmt-page-loading"),motion:window.BMTMotion?.inspect(),tiles:[...document.querySelectorAll(".cn-tile,.mk-chart-row")].map(e=>({className:e.className,click:typeof e.onclick,rect:e.getBoundingClientRect().toJSON(),stale:!!e.closest("[data-stale=true]")})),hero:!!document.querySelector(".cn-hero"),table:!!document.querySelector(".cn-details table")})')
                (output/'failed-probe.json').write_text(json.dumps(row,indent=2))
            assert row['page']==page and not row.get('timeout'),(page,'Incomplete timing')
            after=await c.evaluate('({observerCalls:window.__displayDiagnostic.motionObserverCalls,observerMs:window.__displayDiagnostic.motionObserverMs,resources:performance.getEntriesByType("resource").length,longTasks:window.__displayDiagnostic.longTasks.filter(e=>performance.timeOrigin+e.start>='+str(row['click_epoch_ms'])+'),resourceBytes:performance.getEntriesByType("resource").filter(e=>performance.timeOrigin+e.startTime>='+str(row['click_epoch_ms'])+').reduce((n,e)=>n+e.transferSize,0),scriptState:document.querySelector("[data-testid=stApp]").dataset.testScriptState})')
            metrics_after={r['name']:r['value'] for r in (await c.call('Performance.getMetrics'))['metrics']}
            row['observer_calls']=after['observerCalls']-before['observerCalls']
            row['observer_ms']=after['observerMs']-before['observerMs']
            row['new_resources']=after['resources']-before['resources']
            row['resource_bytes']=after['resourceBytes']
            row['long_tasks']=after['longTasks']
            row['browser_cpu_ms']={k:round((metrics_after.get(k,0)-metrics_before.get(k,0))*1000,2) for k in ('TaskDuration','ScriptDuration','LayoutDuration','RecalcStyleDuration')}
            row['incoming_frames']=[f for f in c.frames if row['click_epoch_ms']<=f['at']<=row['finished_epoch_ms']]
            report['samples'].append(row)
            (output/'browser.json').write_text(json.dumps(report,indent=2))
        report['document_navigations']=await c.evaluate('performance.getEntriesByType("navigation").length')
        print(f'Display diagnosis finished: {mode}, {len(report["samples"])} measured native navigations, 982x776 DPR 1.25.')
        (output/'browser.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':driver.check=check;driver.main()
