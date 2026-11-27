"""Verify the sampled browser recording decodes and animates in local Chrome."""
import base64
import asyncio
import hashlib
import argparse
import sys
import json
from pathlib import Path
from websockets.asyncio.client import connect
import check_login_visual as driver

ROOT=Path(__file__).resolve().parents[1]
RECORDING=ROOT/'docs/screenshots/home-redesign/after/home-motion.gif'


async def check(ws_url,url,output,check_feedback=False):
    async with connect(ws_url,max_size=16000000) as ws:
        c=driver.CDP(ws);t=await c.call('Target.createTarget',url='about:blank')
        a=await c.call('Target.attachToTarget',targetId=t['targetId'],flatten=True);c.session=a['sessionId']
        await c.call('Page.enable');await c.call('Page.bringToFront')
        await c.call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
        tree=await c.call('Page.getFrameTree')
        data='data:image/gif;base64,'+base64.b64encode(RECORDING.read_bytes()).decode()
        await c.call('Page.setDocumentContent',frameId=tree['frameTree']['frame']['id'],html='<img alt="Rekaman tersampel Beranda" src="'+data+'"><canvas hidden></canvas>')
        result=await c.evaluate("(async()=>{let img=document.querySelector('img');await img.decode();return {width:img.naturalWidth,height:img.naturalHeight,complete:img.complete}})()")
        frames=[]
        for i in range(2):
            shot=await c.call('Page.captureScreenshot',format='png',captureBeyondViewport=False)
            raw=base64.b64decode(shot['data']);frames.append(hashlib.sha256(raw).hexdigest())
            (output/f'gif-preview-{i}.png').write_bytes(raw)
            if i==0:await asyncio.sleep(.7)
        result['framesDiffer']=frames[0]!=frames[1]
        assert result['width']==1440 and result['height']==900 and result['complete'] and result['framesDiffer'],result
        (output/'gif-browser.json').write_text(json.dumps(result,indent=2))
        print('Sampled GIF decodes and changes frames in Chrome; 1440x900.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(add_help=False);parser.add_argument('--recording',type=Path)
    args,rest=parser.parse_known_args()
    if args.recording:RECORDING=args.recording
    sys.argv=[sys.argv[0],*rest];driver.check=check;driver.main()
