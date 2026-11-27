"""Inspect supplied video frames with native Chrome; no decoder dependencies."""
import asyncio
import base64
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver

VIDEO=Path(r'C:\Users\IdeaPad Gaming 3\Downloads\WhatsApp Video 2026-10-28 at 22.10.47.mp4')

async def check(ws_url,url,output,check_feedback=False):
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws);target=await c.call('Target.createTarget',url='about:blank')
        a=await c.call('Target.attachToTarget',targetId=target['targetId'],flatten=True);c.session=a['sessionId'];await c.call('Page.enable')
        data='data:video/mp4;base64,'+base64.b64encode(VIDEO.read_bytes()).decode()
        html='<video muted preload="auto" src="'+data+'"></video><canvas></canvas>'
        await c.call('Page.setDocumentContent',frameId=(await c.call('Page.getFrameTree'))['frameTree']['frame']['id'],html=html)
        meta=await c.evaluate("new Promise((resolve,reject)=>{let v=document.querySelector('video');let done=()=>resolve({duration:v.duration,width:v.videoWidth,height:v.videoHeight});if(v.readyState>=1)done();else v.onloadedmetadata=done;v.onerror=()=>reject(Error('Video unavailable'))})")
        (output/'video.json').write_text(json.dumps(meta,indent=2))
        for i,fraction in enumerate((.02,.25,.5,.75,.97)):
            await c.evaluate('new Promise(resolve=>{let v=document.querySelector("video");v.onseeked=()=>requestAnimationFrame(resolve);v.currentTime='+str(meta['duration']*fraction)+'})')
            frame=await c.evaluate('(()=>{let v=document.querySelector("video"),c=document.querySelector("canvas");c.width=v.videoWidth;c.height=v.videoHeight;c.getContext("2d").drawImage(v,0,0);return c.toDataURL("image/png").split(",")[1]})()')
            (output/f'frame-{i}.png').write_bytes(base64.b64decode(frame))
        print('Five source-video frames inspected through native browser decoding.')

if __name__=='__main__':driver.check=check;driver.main()
