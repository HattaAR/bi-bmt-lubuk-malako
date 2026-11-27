"""Exercise both Marketing tabs and version-pinned drilldown on an isolated DB."""

import asyncio
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

from websockets.asyncio.client import connect

from scripts.check_historical_coverage_browser import free_port, spawn, stop, wait_http
from scripts.check_login_visual import CDP
from src.ui.shared.paths import ROOT
from tests.marketing_stage6_support import install_fixture, synthetic_database

OUT = ROOT / "docs/screenshots/marketing-stage6"
ROUTE = "/portofolio-marketing"


async def check(ws_url, url, users, holder):
    sources = (
        "pages/executive/marketing.py", "src/ui/executive/marketing.py",
        "assets/css/marketing.css", "src/database/marketing_analysis.py",
        "src/services/marketing_groups.py", "src/services/review_criteria.py",
        "src/database/active_review.py", "src/database/monitoring.py",
    )
    report = {"viewports": [], "source_sha256": {
        path: sha256((ROOT / path).read_bytes()).hexdigest() for path in sources
    }}
    async with connect(ws_url, max_size=24_000_000) as ws:
        c = CDP(ws)

        async def wait(js):
            for _ in range(400):
                try:
                    if await c.evaluate(js):
                        return
                except RuntimeError as error:
                    if str(error) != "CDP command failed: Runtime.evaluate":
                        raise
                await asyncio.sleep(0.05)
            raise AssertionError(f"Browser condition not met: {js}")

        async def size(width, height, dpr):
            await c.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                         deviceScaleFactor=dpr, mobile=False)

        async def login(role):
            c.session = None
            context = await c.call("Target.createBrowserContext")
            tab = await c.call("Target.createTarget", url="about:blank", **context)
            c.session = (await c.call("Target.attachToTarget", flatten=True, **tab))["sessionId"]
            await c.call("Page.enable")
            await c.call("Page.addScriptToEvaluateOnNewDocument", source=(
                "window.marketingEvents=[]; addEventListener('bmt:motion',e=>window.marketingEvents.push(e.detail));"
            ))
            await size(1440, 900, 1)
            await c.call("Page.navigate", url=url + ROUTE)
            await wait('!!document.querySelector("input[type=password]")')
            assert not await c.evaluate('!!document.querySelector(".mk-composition,.mk-workload")')
            for sel, value in zip(('input[aria-label=Username]', 'input[type=password]'), users[role]):
                await c.evaluate(f"document.querySelector({json.dumps(sel)}).focus()")
                await c.call("Input.insertText", text=value)
            await c.evaluate('document.querySelector("[data-testid=stFormSubmitButton] button").click()')
            shell = ".st-key-executive_sidebar" if role == "executive" else ".st-key-admin_shell"
            await wait(f"!!document.querySelector({json.dumps(shell)})")

        async def settled():
            await wait('document.querySelector("[data-testid=stApp]")?.dataset.testScriptState==="notRunning"')
            await wait("window.BMTMotion?.inspect().active===0")
            await c.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

        async def click_text(selector, label):
            matches = f'[...document.querySelectorAll({json.dumps(selector)})]'
            match = f'{matches}.find(e=>e.getClientRects().length && e.textContent.trim()==={json.dumps(label)})'
            await wait("!!(" + match + ")")
            await c.evaluate("(" + match + ").click()")

        async def nav_marketing():
            await wait('!!document.querySelector(".st-key-executive_marketing_link a")')
            await c.evaluate('document.querySelector(".st-key-executive_marketing_link a").click()')
            await wait('location.pathname==="/portofolio-marketing" && !!document.querySelector(".mk-composition")')
            await settled()

        async def tab(label, panel):
            await click_text(".st-key-marketing_tabs [role=tab]", label)
            await wait(f'document.querySelector({json.dumps(panel)})?.getClientRects().length>0')
            await settled()

        async def choose(label, option):
            selector = f'input[role=combobox][aria-label="{label}"]'
            await c.evaluate(f'document.querySelector({json.dumps(selector)}).scrollIntoView({{block:"center",behavior:"instant"}})')
            await c.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            point = await c.evaluate(
                f'(()=>{{const r=document.querySelector({json.dumps(selector)})'
                '.closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")'
                '.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()'
            )
            for kind in ("mousePressed", "mouseReleased"):
                await c.call("Input.dispatchMouseEvent", type=kind, button="left", clickCount=1, **point)
            await click_text("[role=option]", option)
            await wait(f'document.querySelector({json.dumps(selector)})?.value==={json.dumps(option)}')
            await settled()

        async def photograph(name):
            await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo({top:0,behavior:"instant"})')
            await settled()
            shot = await c.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (OUT / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))

        await login("executive")
        await nav_marketing()
        await wait('document.querySelector(".mk-summary").innerText.includes("52 kontrak aktif")')
        assert await c.evaluate('document.querySelector(".mk-summary").innerText.includes("Rp110.500.000,00")')
        assert await c.evaluate('document.querySelector(".mk-composition").innerText.includes("Marketing tidak diketahui")')
        assert await c.evaluate('!document.querySelector(".mk-detail") && !!document.querySelector(".st-key-marketing_quality_drilldown")')
        assert await c.evaluate('document.querySelector(".mk-composition [data-bmt-visual-key$=\\":KL\\"]")?.title.includes("3 kontrak. Porsi 7,50%")')
        assert await c.evaluate('!document.querySelector(".st-key-marketing_stage6").innerText.includes("Tunggakan margin")')
        report["unverified_margin_unavailable"] = True

        await c.evaluate('document.querySelector(".mk-composition").scrollIntoView({block:"center",behavior:"instant"})')
        await c.evaluate("window.marketingEvents=[]")
        await click_text(".st-key-marketing_composition_metric button", "Sisa pokok")
        await wait('document.querySelector(".mk-composition p")?.textContent.includes("total sisa pokok")')
        await wait('window.marketingEvents.some(e=>e.phase==="start" && e.kind==="horizontal")')
        assert await c.evaluate('document.querySelector(".mk-composition [data-bmt-visual-key$=\\":KL\\"]")?.title.includes("35,76%")')
        assert await c.evaluate('document.querySelectorAll(".mk-composition").length===1')
        report["composition_toggle_and_animation"] = True

        for width, height, dpr in ((1440, 900, 1), (982, 776, 1.25), (480, 860, 1)):
            await size(width, height, dpr)
            for label, panel, filename in (
                ("Kualitas Portofolio", ".mk-composition", "kualitas"),
                ("Beban Pemantauan", ".mk-workload", "beban"),
            ):
                await tab(label, panel)
                await photograph(f"{filename}-{width}")
                assert await c.evaluate(f"""(() => {{
                    const main=document.querySelector('[data-testid=stMain]');
                    const panel=document.querySelector('{panel}').getBoundingClientRect();
                    const filters=[...document.querySelectorAll('.st-key-marketing_stage6 .st-key-executive_filters input,.st-key-marketing_stage6 .st-key-executive_filters button')];
                    return main.scrollWidth<=main.clientWidth+1 && panel.right<=innerWidth+1 && panel.width>0
                        && filters.length>=3 && filters.every(e=>e.getBoundingClientRect().right<=innerWidth+1);
                }})()"""), (label, width)
            report["viewports"].append([width, height, dpr])
        await size(1440, 900, 1)
        for expected in ("8 dari 40 kontrak perlu ditinjau (20,00%)",
                         "4 dari 10 kontrak perlu ditinjau (40,00%)",
                         "1 dari 2 kontrak perlu ditinjau (50,00%)"):
            assert await c.evaluate(f'document.querySelector(".mk-workload").innerText.includes({json.dumps(expected)})')
        report["count_and_rate_distinct"] = True

        await c.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
        await wait("window.BMTMotion.inspect().reduced")
        await c.evaluate("window.marketingEvents=[]")
        await tab("Kualitas Portofolio", ".mk-composition")
        await click_text(".st-key-marketing_composition_metric button", "Jumlah kontrak")
        await wait('document.querySelector(".mk-composition p")?.textContent.includes("jumlah kontrak aktif")')
        await settled()
        assert not await c.evaluate('window.marketingEvents.some(e=>e.phase==="start")')
        report["reduced_motion"] = True
        await c.call("Emulation.setEmulatedMedia", features=[])

        async def drilldown(marketing, expected):
            await tab("Beban Pemantauan", ".mk-workload")
            current = await c.evaluate('document.querySelector(".st-key-marketing_selected input[role=combobox]").value')
            if current != marketing:
                await choose("Marketing untuk tindak lanjut", marketing)
            await click_text(".st-key-marketing_open_review button", "Lihat pembiayaan")
            await wait(f'location.pathname==="/pemantauan" && document.querySelector(".pm-scope-summary strong")?.textContent==="{expected} kontrak"')
            await wait('document.querySelector(".st-key-monitor_tabs button[aria-checked=true]")?.textContent.trim()==="Perlu Ditinjau"')

        async def reset_marketing_filters():
            await nav_marketing()
            selector = '.st-key-marketing_stage6 .st-key-executive_filters [data-testid="stButton"] button'
            await wait(f"!!document.querySelector({json.dumps(selector)})")
            await c.evaluate(f"document.querySelector({json.dumps(selector)}).click()")
            await wait('document.querySelector(".mk-summary")?.innerText.includes("52 kontrak aktif")')

        await drilldown("Marketing A", 8)
        await choose("Baris per halaman", "5")
        await wait('document.querySelector(".st-key-monitor_pagination").innerText.includes("1–5 dari 8 kontrak")')
        await click_text(".st-key-monitor_pagination button", "Berikutnya")
        await wait('document.querySelector(".st-key-monitor_pagination").innerText.includes("6–8 dari 8 kontrak")')
        assert await c.evaluate('document.querySelector(".pm-scope-summary strong").textContent==="8 kontrak"')
        await photograph("pemantauan-a-1440")

        await reset_marketing_filters()
        await drilldown("Marketing B", 4)
        await photograph("pemantauan-b-1440")
        await reset_marketing_filters()
        await drilldown("Marketing tidak diketahui", 1)
        await wait('document.querySelector(".pm-table-mount tbody")?.innerText.includes("Tidak diketahui")')
        report["drilldown_unfiltered_counts"] = {"Marketing A": 8, "Marketing B": 4, "Marketing tidak diketahui": 1}
        report["pagination_preserves_full_count"] = True

        await reset_marketing_filters()
        await choose("Sektor", "Sektor A")
        await tab("Beban Pemantauan", ".mk-workload")
        await wait('document.querySelector(".mk-workload").innerText.includes("5 dari 33 kontrak")')
        await drilldown("Marketing B", 2)
        for label, value in (("Marketing", "Marketing B"), ("Sektor", "Sektor A")):
            selector = f'input[role=combobox][aria-label="{label}"]'
            assert await c.evaluate(f'document.querySelector({json.dumps(selector)})?.value==={json.dumps(value)}')
        await photograph("pemantauan-1440")
        report["drilldown_respects_marketing_sector_and_review"] = True

        await nav_marketing()
        await tab("Beban Pemantauan", ".mk-workload")
        holder.portfolio([("L", "10", "0", "0", 0, 0)])
        await click_text(".st-key-marketing_open_review button", "Lihat pembiayaan")
        await wait('document.body.innerText.includes("Publikasi telah berubah.")')
        assert not await c.evaluate('!!document.querySelector(".pm-scope-summary")')
        report["changed_publication_rejected"] = True

        await login("admin")
        await c.call("Page.navigate", url=url + ROUTE)
        await wait('document.body.innerText.includes("Anda tidak memiliki akses ke halaman ini.")')
        assert not await c.evaluate('!!document.querySelector(".mk-composition,.mk-workload")')
        report["unauthenticated_and_admin_blocked"] = True
        c.session = None
        await c.call("Browser.close")

    (OUT / "browser.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print("PASS: official browser Marketing tabs, counts and rates, drilldown, publication change, access and viewports.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    with synthetic_database() as (holder, users):
        install_fixture(holder)
        server_port, chrome_port = free_port(), free_port()
        url = f"http://127.0.0.1:{server_port}"
        env = dict(os.environ, DB_NAME=holder.database, BI_BMT_MODEL_UI_ENABLED="0")
        server = spawn([sys.executable, "-B", "-m", "scripts.run_dashboard", "--port", str(server_port)], env=env)
        try:
            wait_http(url + "/_stcore/health", server)
            with tempfile.TemporaryDirectory(prefix="bmt-marketing-stage6-") as profile:
                browser = spawn([
                    str(chrome), "--headless=new", f"--remote-debugging-port={chrome_port}",
                    f"--user-data-dir={profile}", "--no-first-run", "--disable-background-networking", "about:blank",
                ])
                try:
                    endpoint = json.loads(wait_http(f"http://127.0.0.1:{chrome_port}/json/version", browser))
                    asyncio.run(check(endpoint["webSocketDebuggerUrl"], url, users, holder))
                    browser.wait(timeout=10)
                finally:
                    stop(browser)
        finally:
            stop(server)
    print("Owned processes stopped and synthetic accounts disabled.")


if __name__ == "__main__":
    main()
