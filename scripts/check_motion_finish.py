"""Validate actual sidebar pixels through app.py; only a test DB is allowed."""
import asyncio
import base64
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import sys
from PIL import Image
from websockets.asyncio.client import connect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import check_login_visual as driver


def sidebar_pixels(png,landmarks,dpr):
    """Read PNG pixels rather than treating DOM existence as paint."""
    with Image.open(io.BytesIO(png)) as source:
        image=source.convert('RGB')
        result=[]
        for item in landmarks:
            r=item['rect']
            box=tuple(round(v*dpr) for v in (r['x'],r['y'],r['right'],r['bottom']))
            if box[0]<0 or box[1]<0 or box[2]>image.width or box[3]>image.height:
                raise AssertionError('Sidebar landmark outside screenshot')
            pixels=sum(min(p)<180 for p in image.crop(box).get_flattened_data())
            result.append({'name':item['name'],'ink_pixels':pixels,'painted':pixels>=20})
        return result


@contextmanager
def test_snapshot(cfg):
    from tests.mysql_support import get_test_connection,test_database_name
    factory=lambda:get_test_connection(database=test_database_name(cfg['database']))
    with factory() as connection:
        with connection.cursor() as q:
            q.execute('SELECT publication_id FROM current_publications WHERE dataset_kind=%s',('active',))
            previous=q.fetchone()['publication_id']
            q.execute('UPDATE current_publications SET publication_id=%s WHERE dataset_kind=%s',(cfg['publication_id'],'active'))
        connection.commit()
    try:yield
    finally:
        with factory() as connection:
            with connection.cursor() as q:
                q.execute('UPDATE current_publications SET publication_id=%s WHERE dataset_kind=%s',(previous,'active'))
            connection.commit()


LANDMARKS="""(()=>{
 const named=[['logo','.bmt-brand img'],['brand','.bmt-brand strong'],['home','.st-key-executive_home_link a p']];
 const items=named.map(([name,s])=>({name,element:document.querySelector(s)}));
 document.querySelectorAll('.bmt-nav-group').forEach((e,i)=>items.push({name:'heading-'+i,element:e}));
 return items.map(({name,element:e})=>{
  if(!e)return {name,missing:true};let rect=e.getBoundingClientRect().toJSON(),s=getComputedStyle(e);
  let hit=document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2);
  let parents=[];for(let p=e;p;p=p.parentElement){let c=getComputedStyle(p);if(c.display==='none'||c.visibility!=='visible'||Number(c.opacity)<.99||c.contentVisibility==='hidden')parents.push({tag:p.tagName,display:c.display,visibility:c.visibility,opacity:c.opacity});}
  return {name,rect,hiddenParents:parents,hit:hit===e||e.contains(hit),color:s.color,clip:s.clipPath};
 });
})()"""


async def check(ws_url,url,output,check_feedback=False):
    cfg=json.loads((ROOT/'tests/.interaction-browser-config.json').read_text())
    secret=json.loads((ROOT/'tests/.interaction-browser-secret.json').read_text())
    resume=os.getenv('BI_BMT_CAPTURE_RESUME_LOGOUT')=='1'
    report=json.loads((output/'paint-checks.json').read_text()) if resume else {'test_database':True,'layouts':[]}
    with test_snapshot(cfg):
      async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws)
        target=await c.call('Target.createTarget',url='about:blank')
        attached=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True)
        c.session=attached['sessionId']
        await c.call('Page.enable')
        async def wait(expression):
            for _ in range(450):
                if await c.evaluate(expression):return
                await asyncio.sleep(.025)
            raise AssertionError('Paint check target not ready')
        async def photo(name):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            png=base64.b64decode(shot['data'])
            (output/(name+'.png')).write_bytes(png)
            return png
        async def navigate(page,selector):
            # An old target and notRunning can both still be present directly
            # after click. Observe the NEW run, not that old successful state.
            result=await c.evaluate('''(()=>new Promise(resolve=>{
              const app=document.querySelector('[data-testid=stApp]');
              let started=false,ended=false;const began=performance.now();
              const update=()=>{if(app.dataset.testScriptState==='running')started=true;else if(started)ended=true;};
              const observer=new MutationObserver(update);observer.observe(app,{attributes:true,attributeFilter:['data-test-script-state']});
              document.querySelector(LINK).click();
              function tick(){update();let target=document.querySelector(TARGET);
                const ready=started&&ended&&app.dataset.testScriptState==='notRunning'&&target&&!target.closest('[data-stale=true]')&&!document.querySelector('.bmt-page-loading');
                if(ready||performance.now()-began>12000){observer.disconnect();resolve({ready,started,ended});return;}
                requestAnimationFrame(tick);
              }requestAnimationFrame(tick);
            }))()'''.replace('LINK',json.dumps('.st-key-executive_'+page+'_link a')).replace('TARGET',json.dumps(selector)))
            assert result['ready'], 'New navigation run did not finish'
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        await c.call('Page.navigate',url=url)
        await wait("!!document.querySelector('input[type=password]') && document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning'")
        for selector,value in [('input[aria-label=Username]',secret['username']),('input[type=password]',secret['password'])]:
            await c.evaluate('document.querySelector('+json.dumps(selector)+').focus()')
            await c.call('Input.insertText',text=value)
        await c.evaluate('document.querySelector("[data-testid=stFormSubmitButton] button").click()')
        await wait("!!document.querySelector('.bmt-kpi') && !!window.BMTMotion")
        report['browser']=(await c.call('Browser.getVersion'))['product']
        pages=[('home','.bmt-kpi'),('quality','.qp-root'),('concentration','.cn-tile')]
        for reduced in (() if resume else (False,True)):
          await c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce' if reduced else 'no-preference'}])
          for width,height,dpr in [(1366,768,1),(1440,900,1),(982,776,1.25)]:
            await c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=dpr,mobile=False)
            for page,selector in pages:
                await navigate(page,selector)
                await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo(0,0)')
                name=f'{page}-{width}'+('-reduced' if reduced else '')
                landmarks=await c.evaluate(LANDMARKS)
                raw=await photo(name+'-immediate')
                row={'page':page,'width':width,'height':height,'dpr':dpr,'reduced':reduced,'immediate':sidebar_pixels(raw,landmarks,dpr)}
                # No CSS injection, fake delay or resize workaround. Final
                # screenshots require foreground, fonts and two real paints.
                await c.call('Page.bringToFront')
                await c.evaluate('document.fonts.ready')
                await wait('window.BMTMotion && window.BMTMotion.inspect().active===0 && [...document.querySelectorAll("[data-bmt-count]")].every(e=>e.dataset.bmtFinal===e.querySelector("[aria-hidden=true]").textContent)')
                await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                landmarks=await c.evaluate(LANDMARKS)
                assert len(landmarks)==5 and all(not e.get('missing') and not e['hiddenParents'] and e['hit'] for e in landmarks)
                final=await photo(name)
                row['final']=sidebar_pixels(final,landmarks,dpr)
                row['landmarks']=landmarks
                row['environment']=await c.evaluate('({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale,focus:document.hasFocus(),visibility:document.visibilityState,overflow:document.documentElement.scrollWidth>innerWidth,sidebarAnimations:document.getAnimations().filter(a=>a.effect?.target?.closest?.("[data-testid=stSidebar]")).length})')
                row['content_ready_after_capture']=await c.evaluate('document.querySelector("[data-testid=stApp]").dataset.testScriptState==="notRunning" && !document.querySelector(".bmt-page-loading") && !!document.querySelector('+json.dumps(selector)+') && !document.querySelector('+json.dumps(selector)+').closest("[data-stale=true]")')
                report['layouts'].append(row)
                (output/'paint-checks.json').write_text(json.dumps(report,indent=2))
                assert all(x['painted'] for x in row['final']), 'Sidebar raster is blank despite DOM visibility'
                assert not row['environment']['overflow']
                assert row['environment']['sidebarAnimations']==0
                assert row['content_ready_after_capture'], 'Screenshot crossed a rerun boundary'
        if resume:
            await c.call('Emulation.setDeviceMetricsOverride',width=982,height=776,deviceScaleFactor=1.25,mobile=False)
        await c.evaluate('[...document.querySelectorAll(".st-key-executive_sidebar button")].find(e=>e.textContent.includes("Keluar")).click()')
        await wait("!!document.querySelector('input[type=password]') && !window.BMTMotion")
        report['logout_first_input']=await c.evaluate('({mainX:document.querySelector("[data-testid=stMain]").getBoundingClientRect().x,sidebar:!!document.querySelector(".st-key-executive_sidebar"),running:document.querySelector("[data-testid=stApp]").dataset.testScriptState})')
        (output/'paint-checks.json').write_text(json.dumps(report,indent=2))
        await wait("document.querySelector('[data-testid=stApp]').dataset.testScriptState==='notRunning' && !document.querySelector('.st-key-executive_sidebar') && document.querySelector('[data-testid=stMain]').getBoundingClientRect().x===0")
        await c.evaluate('document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))')
        report['logout']=await c.evaluate('({mainX:document.querySelector("[data-testid=stMain]").getBoundingClientRect().x,width:document.querySelector("[data-testid=stMain]").getBoundingClientRect().width,viewport:innerWidth,sidebar:!!document.querySelector(".st-key-executive_sidebar"),dataAnimations:document.querySelectorAll("[data-bmt-count]").length})')
        assert report['logout']['mainX']==0 and report['logout']['width']==report['logout']['viewport'] and not report['logout']['sidebar'] and report['logout']['dataAnimations']==0
        await photo('logout-final')
        (output/'paint-checks.json').write_text(json.dumps(report,indent=2))
        print('Sidebar raster/DOM verification passed: 18 layouts, motion on/reduced, native logout.')


if __name__=='__main__':
    driver.check=check
    driver.main()
