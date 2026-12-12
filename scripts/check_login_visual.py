"""Anonymous login browser checks via local Chrome/CDP. Never uses real accounts.

Uses the websockets package already installed with Streamlit. No browser driver
or application dependency is added. Screenshots contain public illustration only.
"""

import argparse
import asyncio
import base64
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from urllib.parse import urlparse
from urllib.request import urlopen

from websockets.asyncio.client import connect
from src.ui.shared.paths import ROOT


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def wait_http(url, process):
    for _ in range(200):
        if process.poll() is not None:
            raise RuntimeError("The isolated process exited before startup")
        try:
            with urlopen(url, timeout=1) as response:
                return response.read()
        except OSError:
            time.sleep(0.1)
    raise TimeoutError("The isolated process did not become ready")


def spawn(args, **kwargs):
    return subprocess.Popen(
        args, cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs,
    )


def stop(process):
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)


class CDP:
    def __init__(self, websocket):
        self.websocket, self.counter, self.session = websocket, 0, None
        self.requests = set()

    async def call(self, method, **params):
        self.counter += 1
        message = {"id": self.counter, "method": method, "params": params}
        if self.session:
            message["sessionId"] = self.session
        await self.websocket.send(json.dumps(message))
        while True:
            reply = json.loads(await asyncio.wait_for(self.websocket.recv(), 15))
            if reply.get("method") == "Network.requestWillBeSent":
                url = urlparse(reply["params"]["request"]["url"])
                if url.scheme in {"http", "https"}:
                    self.requests.add(url.hostname)
            if reply.get("id") == self.counter:
                if "error" in reply:
                    raise RuntimeError("CDP command failed: " + method)
                return reply.get("result", {})

    async def evaluate(self, expression):
        result = await self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            raise RuntimeError("Browser evaluation failed; values intentionally not logged")
        return result.get("result", {}).get("value")


GEOMETRY = """(() => {
 const rect = el => {if(!el)return null; const b=el.getBoundingClientRect(); return {x:b.x,y:b.y,width:b.width,height:b.height,right:b.right,bottom:b.bottom}};
 const one = s => document.querySelector(s);
 const visible = el => !!(el && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
 const cards = [...document.querySelectorAll('[data-illustration-card]')];
 const panel = one('.bmt-login-showcase');
 const copy = one('.bmt-login-summary');
 const frame = one('.st-key-bmt_login');
 const form = one('[data-testid="stForm"]');
 const footer = one('.bmt-login-panel-footer');
 const fields = [...document.querySelectorAll('[data-testid="stTextInput"] input')];
 const eye = one('[data-testid="stTextInput"]:has(input[type="password"]) button');
 return {viewport:{width:innerWidth,height:innerHeight}, frame:rect(frame), form:rect(form),
  panel_visible:visible(panel),panel:rect(panel),copy:rect(copy),
  footer:footer ? {rect:rect(footer),visible:visible(footer),display:getComputedStyle(footer).display,
    visibility:getComputedStyle(footer).visibility,text:footer.innerText,
    labels:[...footer.children].map(rect)} : null,
  left_panel:rect(one('.st-key-bmt_login_left')),
  horizontal_overflow:document.documentElement.scrollWidth>innerWidth,
  vertical_overflow:document.documentElement.scrollHeight>innerHeight,
  cards:cards.map(el=>({kind:el.dataset.illustrationCard,rect:rect(el),title:rect(el.querySelector('h3')),chart:rect(el.querySelector('[data-illustration-plot]'))})),
  treemap_areas:['farming','trade','services','other'].map(name=>{const b=rect(one('.bmt-sector-'+name));return b.width*b.height}),
  tooltips:cards.every(el=>el.title==='Contoh visualisasi' && el.getAttribute('aria-label').includes('Contoh visualisasi')),
  field_types:fields.map(el=>el.type), eye_label:eye?.getAttribute('aria-label'),
  fonts:{heading:getComputedStyle(one('h1')).fontFamily,body:getComputedStyle(fields[0]).fontFamily},
  input_ancestors:fields.map(el=>({rect:rect(el),
    ancestors:[el.parentElement,el.parentElement.parentElement].map(p=>({testid:p.dataset.testid,baseweb:p.dataset.baseweb,tag:p.tagName,height:getComputedStyle(p).height}))})),
  structure:['.st-key-bmt_login_left','.st-key-bmt_login_form_wrap','.st-key-bmt_login_feedback'].map(s=>{
    const e=one(s); if(!e)return {selector:s,missing:true}; return {selector:s,tag:e.tagName,testid:e.dataset.testid,display:getComputedStyle(e).display,
      children:[...e.children].map(c=>({tag:c.tagName,testid:c.dataset.testid,display:getComputedStyle(c).display,rect:rect(c)}))}}),
  stylesheet_active:getComputedStyle(frame).borderRadius, active_element:document.activeElement?.tagName};
})()"""


async def check(ws_url, app_url, output, check_feedback=False):
    async with connect(ws_url, max_size=10_000_000) as websocket:
        cdp = CDP(websocket)
        target = await cdp.call("Target.createTarget", url="about:blank")
        attached = await cdp.call("Target.attachToTarget", targetId=target["targetId"], flatten=True)
        cdp.session = attached["sessionId"]
        await cdp.call("Page.enable")
        await cdp.call("Network.enable")
        report = {"viewports": [], "checks": {}}
        for width, height in ((1366,768),(1440,900),(390,844)):
            await cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
            await cdp.call("Page.navigate", url=app_url)
            for _ in range(120):
                if await cdp.evaluate("!!document.querySelector('.st-key-bmt_login input')"):
                    break
                await asyncio.sleep(0.1)
            else:
                raise RuntimeError("Login did not render in local browser")
            await cdp.evaluate("document.fonts.ready.then(() => true)")
            await asyncio.sleep(0.4)
            geometry = await cdp.evaluate(GEOMETRY)
            screenshot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            filename = f"login-{width}x{height}.png"
            (output / filename).write_bytes(base64.b64decode(screenshot["data"]))
            geometry["screenshot"] = filename
            report["viewports"].append(geometry)
        # Browser keyboard checks use no login submission and no account identity.
        await cdp.call("Page.reload")
        # Allow navigation to discard the previous DOM before polling the new form.
        await asyncio.sleep(0.8)
        for _ in range(120):
            if await cdp.evaluate("!!document.querySelector('[data-testid=stTextInput] input')"):
                break
            await asyncio.sleep(0.1)
        await cdp.evaluate("document.querySelector('[data-testid=stTextInput] input').focus()")
        focus_order = []
        for _ in range(4):
            focus_order.append(await cdp.evaluate("({tag:document.activeElement.tagName,type:document.activeElement.type,label:document.activeElement.getAttribute('aria-label'),text:document.activeElement.tagName==='BUTTON'?document.activeElement.innerText:''})"))
            await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab", windowsVirtualKeyCode=9)
            await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Tab", code="Tab", windowsVirtualKeyCode=9)
        report["checks"]["keyboard_focus_order"] = focus_order
        await cdp.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').focus()")
        report["checks"]["submit_focus_outline"] = await cdp.evaluate("getComputedStyle(document.activeElement).outline")
        await cdp.evaluate("document.querySelector('[data-testid=stTextInput] input').focus()")
        await asyncio.sleep(0.3)
        report["checks"]["input_focus_border"] = await cdp.evaluate("getComputedStyle(document.querySelector('[data-testid=stTextInputRootElement]')).borderColor")
        secret = secrets.token_urlsafe(24)
        await cdp.evaluate("(() => {const i=document.querySelector('input[type=password]'); const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set; set.call(i,"+json.dumps(secret)+"); i.dispatchEvent(new Event('input',{bubbles:true})); return true})()")
        await cdp.evaluate("document.querySelector('[data-testid=stTextInput]:has(input[type=password]) button').click()")
        report["checks"]["password_revealed"] = await cdp.evaluate("[...document.querySelectorAll('[data-testid=stTextInput] input')][1].type==='text'")
        await cdp.evaluate("[...document.querySelectorAll('[data-testid=stTextInput]')][1].querySelector('button').click()")
        report["checks"]["password_hidden_again"] = await cdp.evaluate("!!document.querySelector('input[type=password]')")
        await cdp.evaluate("document.querySelector('input[type=password]').value=''")
        if check_feedback:
            # This opt-in path is for tests/login_visual_fixture.py only. Its
            # authentication stub always fails and its database is blocked.
            await cdp.call("Emulation.setDeviceMetricsOverride",width=1366,height=768,deviceScaleFactor=1,mobile=False)
            await cdp.call("Page.navigate",url=app_url)
            for _ in range(100):
                if await cdp.evaluate("!!document.querySelector('.st-key-bmt_login input')"):
                    break
                await asyncio.sleep(0.1)
            before = await cdp.evaluate(GEOMETRY)
            await cdp.evaluate("document.querySelector('[data-testid=stTextInput] input').focus()")
            await cdp.call("Input.insertText",text="visual_"+secrets.token_hex(8))
            await cdp.evaluate("document.querySelector('input[type=password]').focus()")
            await cdp.call("Input.insertText",text=secrets.token_urlsafe(24))
            await cdp.evaluate("document.querySelector('[data-testid=stFormSubmitButton] button').click()")
            for _ in range(30):
                if await cdp.evaluate("document.body.innerText.includes('Memeriksa akses')"):
                    break
                await asyncio.sleep(0.1)
            report["checks"]["loading_visible"] = await cdp.evaluate("document.body.innerText.includes('Memeriksa akses')")
            shot = await cdp.call("Page.captureScreenshot",format="png",captureBeyondViewport=False)
            (output / "login-loading.png").write_bytes(base64.b64decode(shot["data"]))
            for _ in range(70):
                if await cdp.evaluate("document.body.innerText.includes('Login tidak berhasil.')"):
                    break
                await asyncio.sleep(0.1)
            report["checks"]["generic_error_visible"] = await cdp.evaluate("document.body.innerText.includes('Login tidak berhasil.')")
            after = await cdp.evaluate(GEOMETRY)
            report["feedback_after"] = after
            report["checks"]["feedback_form_shift_px"] = abs(before["form"]["y"]-after["form"]["y"])
            report["checks"]["password_cleared_after_failure"] = await cdp.evaluate("document.querySelector('input[type=password]').value===''")
            shot = await cdp.call("Page.captureScreenshot",format="png",captureBeyondViewport=False)
            (output / "login-error.png").write_bytes(base64.b64decode(shot["data"]))
        report["checks"]["login_css_guard_deactivates"] = await cdp.evaluate("(() => {document.querySelector('.st-key-bmt_login').remove(); return !document.body.matches(':has(.st-key-bmt_login)')})()")
        report["network_hosts"] = sorted(cdp.requests)
        (output / "browser-checks.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps({"viewports":[{"size":entry["viewport"],"overflow":entry["horizontal_overflow"],
                          "panel_visible":entry["panel_visible"],"form":entry["form"],"screenshot":entry["screenshot"]}
                         for entry in report["viewports"]],"checks":report["checks"],"network_hosts":report["network_hosts"]},indent=2))
        for view in report["viewports"]:
            assert not view["horizontal_overflow"] and not view["vertical_overflow"], "Viewport overflow"
            footer = view["footer"]
            assert footer and footer["visible"], "Login footer is not visible"
            assert "© 2026 BMT Lubuk Malako" in footer["text"] and "Sistem Internal" in footer["text"]
            left = view["left_panel"]
            assert 24 <= left["bottom"]-footer["rect"]["bottom"] <= 32, "Footer bottom spacing"
            assert 24 <= footer["rect"]["x"]-left["x"] <= 32, "Footer left spacing"
            assert 24 <= left["right"]-footer["rect"]["right"] <= 32, "Footer right spacing"
            assert footer["rect"]["bottom"] <= view["viewport"]["height"], "Footer clipped"
            assert footer["rect"]["y"] >= view["form"]["bottom"], "Footer overlaps login form"
            assert len(footer["labels"]) == 2 and abs(footer["labels"][0]["y"]-footer["labels"][1]["y"]) < 1
            if view["viewport"]["width"] > 980:
                assert view["panel_visible"] and len(view["cards"])==3
                assert view["stylesheet_active"] == "32px 0px 0px 32px"
                assert view["copy"]["y"]-max(card["rect"]["bottom"] for card in view["cards"]) >= 24
                assert view["copy"]["bottom"] <= view["panel"]["bottom"]
                assert view["tooltips"]
                total=sum(view["treemap_areas"])
                for area,weight in zip(view["treemap_areas"],(59.35,35.61,2.97,2.08)):
                    assert abs(area/total-weight/100.01)<0.002, "Treemap area is not proportional"
                assert 340 <= view["form"]["width"] <= 380
                for card in view["cards"]:
                    assert card["chart"] is not None and card["chart"]["height"] > 0, "Missing chart"
                    assert card["rect"]["x"] >= view["panel"]["x"] and card["rect"]["right"] <= view["panel"]["right"]
                    for other in view["cards"]:
                        if card is other:
                            continue
                        for area in (card["title"],card["chart"]):
                            b=other["rect"]
                            assert min(area["right"],b["right"])<=max(area["x"],b["x"]) or min(area["bottom"],b["bottom"])<=max(area["y"],b["y"]), "Chart content obscured by another card"
                assert view["frame"]["x"] == 0 and view["frame"]["y"] == 0
                assert view["frame"]["width"] == view["viewport"]["width"]
            else:
                assert not view["panel_visible"]
        assert report["checks"]["password_revealed"] and report["checks"]["password_hidden_again"]
        assert report["checks"]["input_focus_border"] == "rgb(15, 118, 110)"
        assert report["checks"]["login_css_guard_deactivates"]
        assert report["network_hosts"]==["127.0.0.1"], "Unexpected external request"
        if check_feedback:
            for name in ("loading_visible","generic_error_visible","password_cleared_after_failure"):
                assert report["checks"][name], "Feedback check failed: "+name
            assert report["checks"]["feedback_form_shift_px"]<=1, "Form moved during feedback"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8517")
    parser.add_argument("--output", type=Path, default=Path("docs/screenshots/login"))
    parser.add_argument("--check-feedback",action="store_true",help="Only against tests/login_visual_fixture.py; uses synthetic inputs")
    args = parser.parse_args()
    parsed = urlparse(args.url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1","localhost"} or parsed.query:
        parser.error("Only a local HTTP URL without query parameters is supported")
    browser = next((path for path in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                                     Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")) if path.exists()),None)
    if browser is None:
        raise SystemExit("No installed local Chrome/Edge browser found")
    args.output.mkdir(parents=True,exist_ok=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix="bmt-login-browser-") as profile:
        process = subprocess.Popen([str(browser),"--headless=new",f"--remote-debugging-port={port}",
                                    f"--user-data-dir={profile}","--no-first-run","--no-default-browser-check",
                                    "--disable-background-networking","about:blank"],
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
        try:
            for _ in range(100):
                try:
                    with urlopen(f"http://127.0.0.1:{port}/json/version",timeout=1) as response:
                        ws_url = json.load(response)["webSocketDebuggerUrl"]
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Local browser debug endpoint unavailable")
            asyncio.run(check(ws_url,args.url,args.output,args.check_feedback))
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
