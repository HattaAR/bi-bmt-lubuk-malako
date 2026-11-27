"""Actual app.py browser timing: painted usable content versus animation finish."""
import asyncio
import base64
import json
import os
from pathlib import Path
import statistics
import sys

from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
VIEWS={
 'home':('.bmt-kpi','.bmt-composition .bmt-track','.bmt-review-table'),
 'quality':('.qp-npf-value','.qp-stacked button','.qp-detail-table'),
 'concentration':('.cn-hero','.cn-tile','.cn-details table'),
 'marketing':('.mk-summary','.mk-point','.mk-details table'),
 'historical':('.hi-kpis','.hi-bar','.hi-duration table'),
}


async def check(ws_url,url,output,check_feedback=False):
 cfg=json.loads((ROOT/'tests/.interaction-browser-config.json').read_text())
 assert cfg['database'].startswith('bi_bmt_test_')
 secret=json.loads((ROOT/'tests/.interaction-browser-secret.json').read_text())
 after=os.getenv('BI_BMT_MOTION_PHASE')=='after'
 report={'phase':'after' if after else 'before','contracts':427,'samples':[],'layouts':[]}
 async with connect(ws_url,max_size=16000000) as ws:
  c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
  attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=attached['sessionId']
  await c.call('Page.enable');await c.call('DOM.enable');await c.call('CSS.enable');await c.call('Network.enable')
  report['browser']=(await c.call('Browser.getVersion'))['product']
  async def photo(name):
   r=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
   (output/(name+'.png')).write_bytes(base64.b64decode(r['data']))
  async def wait(expr):
   for _ in range(450):
    if await c.evaluate(expr):return
    await asyncio.sleep(.025)
   await photo('failed-state');raise AssertionError(expr)
  async def idle():await wait("document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning'")
  async def size(w,h,dpr=1):
   await c.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=dpr,mobile=False)
  async def click(expr):await c.evaluate(expr+'.click()')
  async def mouse(selector):
   point=await c.evaluate('(()=>{let e=document.querySelector('+json.dumps(selector)+');e.scrollIntoView({block:"center"});let r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()')
   for kind in ('mousePressed','mouseReleased'):await c.call('Input.dispatchMouseEvent',type=kind,button='left',clickCount=1,**point)
  async def login():
   await wait("!!document.querySelector('input[type=password]')");await idle()
   for selector,value in [('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])]:
    await mouse(selector);await c.evaluate('document.querySelector('+json.dumps(selector)+').select()');await c.call('Input.insertText',text=value)
   await click('document.querySelector("[data-testid=stFormSubmitButton] button")')
   await wait("!!document.querySelector('.bmt-kpi') && !!document.querySelector('.st-key-executive_quality_link a')");await idle()
  async def nav(key):
   await wait('!!document.querySelector(".st-key-executive_'+key+'_link a")')
   await click('document.querySelector(".st-key-executive_'+key+'_link a")')
   await wait('!!document.querySelector('+json.dumps(VIEWS[key][0])+')');await idle()
  async def measure(name,action,selectors,condition='true'):
   # Three real paints: KPI, plot and then table after automatic scrolling.
   # Same scrolling sequence and readiness tests are used in both phases.
   js='''(()=>new Promise(resolve=>{
    let start=performance.now(),times={},stage=0,ran=false,settled=0,skeleton=null;
    let selectors=SELECTORS,names=['kpi_ms','graph_ms','table_ms'];
    const shown=e=>{if(!e)return false;let r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&r.bottom>0&&r.top<innerHeight&&s.visibility==='visible'&&s.display!=='none'&&Number(s.opacity)>.05};
    window.__bmtBenchFrames=[];
    ACTION.click();
    function tick(){
      let now=performance.now(),state=document.querySelector('[data-testid=stApp]')?.dataset.testScriptState;
      if(state==='running')ran=true;
      if(skeleton===null&&document.querySelector('.bmt-page-loading'))skeleton=now-start;
      if(ran&&CONDITION&&document.fonts.status==='loaded'){
        let e=document.querySelector(selectors[stage]);
        if(e){let r=e.getBoundingClientRect();if(r.top<0||r.bottom>innerHeight)e.scrollIntoView({block:'center',behavior:'instant'});
          if(shown(e)){
            // A painted frame, with the next sample confirming the result.
            if(++settled>=2){times[names[stage]]=now-start;stage++;settled=0;}
          }else settled=0;
        }
      }
      if(stage===3){
        const controls=[...document.querySelectorAll('.qp-stacked button,.cn-tile,.mk-chart-row')];
        const functional=controls.every(e=>typeof e.onclick==='function');
        if(functional){
          let usable=now-start;
          const finish=()=>{let active=window.BMTMotion?.inspect().active||0;
            if(!active||performance.now()-start>7000){resolve({...times,usable_ms:usable,animation_done_ms:performance.now()-start,python_done:state==='notRunning',skeleton_ms:skeleton});return;}
            requestAnimationFrame(finish);};requestAnimationFrame(finish);return;
        }
        stage=2;
      }
      if(now-start>10000){resolve({failed:true,stage,times,ran});return;}
      requestAnimationFrame(tick);
    }requestAnimationFrame(tick);
   }))()'''.replace('SELECTORS',json.dumps(selectors)).replace('ACTION',action).replace('CONDITION','('+condition+')')
   row=await c.evaluate(js)
   assert not row.get('failed'),(name,row)
   report['samples'].append(dict(operation=name,**row));(output/'progress.json').write_text(json.dumps(report,indent=2))
   await idle()
  await size(1440,900);await c.call('Page.navigate',url=url);await login()
  for key in VIEWS:await nav(key)
  for _ in range(5):
   for key in ('quality','concentration','marketing','historical'):
    await nav('home')
    await measure('nav_'+key,'document.querySelector(".st-key-executive_'+key+'_link a")',VIEWS[key])
   await nav('quality')
   await measure('nav_home','document.querySelector(".st-key-executive_home_link a")',VIEWS['home'])
   selector='[role=combobox][aria-label="Marketing"]'
   await mouse(selector)
   await c.call('Input.dispatchKeyEvent',type='keyDown',key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
   await c.call('Input.dispatchKeyEvent',type='keyUp',key='ArrowDown',code='ArrowDown',windowsVirtualKeyCode=40)
   await wait("!!document.querySelector('[role=option]')")
   await measure('filter','[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==="Marketing Uji A")',VIEWS['home'],"document.querySelector('.bmt-kpi').textContent.includes('214 kontrak')")
   await measure('reset','[...document.querySelectorAll(".st-key-executive_filters button")].find(e=>e.textContent.includes("Reset filter"))',VIEWS['home'],"document.querySelector('.bmt-kpi').textContent.includes('427 kontrak')")
  report['summary']={name:{field:round(statistics.median(r[field] for r in report['samples'] if r['operation']==name),2) for field in ('kpi_ms','graph_ms','table_ms','usable_ms','animation_done_ms')} for name in sorted({r['operation'] for r in report['samples']})}
  (output/'timings.json').write_text(json.dumps(report,indent=2));print(json.dumps(report['summary']),flush=True)
  if after:
   for w,h,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
    await size(w,h,dpr)
    for key in VIEWS:
     await nav(key)
     await c.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
     await wait("!window.BMTMotion?.inspect().active")
     await photo(f'{key}-{w}')
     geometry=await c.evaluate("({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,logo:document.querySelector('.bmt-brand img').getBoundingClientRect().width,groups:[...document.querySelectorAll('.bmt-nav-group')].map(e=>e.textContent),counts:[...document.querySelectorAll('[data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,visual:e.querySelector('[aria-hidden=true]').textContent}))})")
     assert not geometry['overflow'] and geometry['logo']==40 and len(geometry['groups'])==2
     assert all(x['final']==x['visual'] for x in geometry['counts']);report['layouts'].append(dict(page=key,**geometry))
   await size(1440,900);await nav('home')
   for target in ('quality','concentration','marketing'):
    await click('document.querySelector(".st-key-executive_'+target+'_link a")')
    frames=[]
    for i in range(14):
     await photo(f'transition-{target}-{i:02d}')
     frames.append(await c.evaluate("({at:performance.now(),animation:window.BMTMotion?.inspect(),counts:[...document.querySelectorAll('[data-bmt-count]')].map(e=>({final:e.dataset.bmtFinal,visual:e.querySelector('[aria-hidden=true]').textContent}))})"))
     await asyncio.sleep(.025)
    report.setdefault('transition_frames',{})[target]=frames;await idle()
   await c.call('Emulation.setEmulatedMedia',features=[dict(name='prefers-reduced-motion',value='reduce')])
   await nav('home');await nav('quality')
   await wait("!window.BMTMotion.inspect().active")
   reduced=await c.evaluate("({matches:matchMedia('(prefers-reduced-motion: reduce)').matches,active:window.BMTMotion.inspect().active,counts:[...document.querySelectorAll('[data-bmt-count]')].every(e=>e.dataset.bmtFinal===e.querySelector('[aria-hidden=true]').textContent)})")
   assert reduced['matches'] and not reduced['active'] and reduced['counts'];report['reduced_motion']=reduced
  (output/'browser-checks.json').write_text(json.dumps(report,indent=2));print('Page motion verification finished: '+report['phase'],flush=True)


if __name__=='__main__':driver.check=check;driver.main()
