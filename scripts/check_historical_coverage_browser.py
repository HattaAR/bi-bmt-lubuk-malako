"""Test the executive historical page through the official local launcher."""

import asyncio
import base64
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from urllib.request import urlopen
from uuid import uuid4

from websockets.asyncio.client import connect

from scripts.check_login_visual import CDP
from src.ui.shared.paths import ROOT


OUT = ROOT / "docs/screenshots/historical-stage5"
ROUTE = "/analisis-historis"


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


async def check(ws_url, app, users, artifact, verified_bytes):
    report = {}
    async with connect(ws_url, max_size=24_000_000) as ws:
        c = CDP(ws)

        async def open_page():
            c.session = None
            context = await c.call("Target.createBrowserContext")
            tab = await c.call("Target.createTarget", url="about:blank", **context)
            c.session = (await c.call("Target.attachToTarget", flatten=True, **tab))["sessionId"]
            await c.call("Page.enable")
            await c.call("Page.addScriptToEvaluateOnNewDocument", source=(
                "window.coverageEvents=[]; addEventListener('bmt:motion', "
                "e=>window.coverageEvents.push(e.detail));"
            ))
            await size(1440, 900, 1)
            await c.call("Page.navigate", url=app + ROUTE)

        async def size(width, height, dpr):
            await c.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                         deviceScaleFactor=dpr, mobile=False)

        async def wait(expression):
            for _ in range(400):
                try:
                    if await c.evaluate(expression):
                        return
                except RuntimeError as error:
                    # Navigation can discard the old JS context between poll and reply.
                    if str(error) != "CDP command failed: Runtime.evaluate":
                        raise
                await asyncio.sleep(0.05)
            raise AssertionError(f"Browser condition not met: {expression}")

        async def settled():
            await wait('document.querySelector("[data-testid=stApp]")?.dataset.testScriptState==="notRunning"')
            await wait("window.BMTMotion && window.BMTMotion.inspect().active===0")

        async def photo(name, selector):
            await c.evaluate(f'document.querySelector({json.dumps(selector)}).scrollIntoView({{block:"start",behavior:"instant"}})')
            await settled()
            # Scrolling can enqueue an animation on the following frame.
            await asyncio.sleep(0.85)
            screenshot = await c.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (OUT / f"{name}.png").write_bytes(base64.b64decode(screenshot["data"]))

        async def login(role):
            await wait('!!document.querySelector("input[type=password]")')
            for selector, value in zip(('input[aria-label=Username]', 'input[type=password]'), users[role]):
                await c.evaluate(f"document.querySelector({json.dumps(selector)}).focus()")
                await c.call("Input.insertText", text=value)
            await c.evaluate('document.querySelector("[data-testid=stFormSubmitButton] button").click()')
            expected = ".st-key-executive_sidebar" if role == "executive" else ".st-key-admin_shell"
            await wait(f"!!document.querySelector({json.dumps(expected)})")

        async def select_coverage(percent):
            await c.evaluate(
                '[...document.querySelectorAll(".st-key-historical_coverage_percent button")]'
                f'.find(e=>e.textContent.trim()==="{percent}%").click()'
            )
            await wait(f'!!document.querySelector(".hi-coverage-result[data-coverage=\\"{percent}\\"]")')
            await settled()

        async def expect_values(percent, selected, late, random, outside):
            actual = await c.evaluate("""({
                metrics: [...document.querySelectorAll('.hi-coverage-kpis [data-bmt-final]')].map(e=>e.dataset.bmtFinal),
                bars: [...document.querySelectorAll('.hi-coverage-label strong')].map(e=>e.textContent),
            })""")
            assert actual["metrics"] == [str(selected), str(late), str(outside)], (percent, actual)
            assert actual["bars"] == [f"{late} kasus", f"{random} kasus"], (percent, actual)
            assert not await c.evaluate('!!document.querySelector(".hi-coverage-narrative")')

        async def choose_filter(label, option):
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
            options = '[...document.querySelectorAll("[role=option]")]'
            match = f'{options}.find(e=>e.textContent.trim()==={json.dumps(option)})'
            try:
                await wait(f"!!({match})")
            except AssertionError as error:
                state = await c.evaluate(
                    f'({{expanded:document.querySelector({json.dumps(selector)})?.getAttribute("aria-expanded"),'
                    f'options:{options}.map(e=>e.textContent.trim())}})'
                )
                raise AssertionError(f"Fixture filter could not be opened: {state}") from error
            await c.evaluate(f"({match}).click()")
            await wait(f"document.querySelector({json.dumps(selector)})?.value==={json.dumps(option)}")
            await settled()

        await open_page()
        assert not await c.evaluate('!!document.querySelector(".hi-coverage-result")')
        await login("executive")
        await wait('!!document.querySelector(".st-key-executive_historical_link a")')
        await c.evaluate('document.querySelector(".st-key-executive_historical_link a").click()')
        await wait('location.pathname==="/analisis-historis" && !!document.querySelector(".hi-coverage-result")')
        await settled()
        assert await c.evaluate('document.querySelector(".hi-coverage-result").dataset.coverage') == "10"
        assert await c.evaluate('document.querySelector(".st-key-historical_coverage").innerText.includes("Data uji historis: 742 record")')
        buttons = await c.evaluate("""[...document.querySelectorAll('.st-key-historical_coverage_percent button')].map(button=>({
            label: button.textContent.trim(),
            state: [...button.attributes].filter(a=>a.name.startsWith('aria-')||a.name.startsWith('data-')).map(a=>[a.name,a.value]),
            background: getComputedStyle(button).backgroundColor,
        }))""")
        assert any(button["label"] == "10%" and button["background"] == "rgb(232, 243, 240)" for button in buttons), buttons
        await expect_values(10, 75, 48, "28,81", 237)
        report["default_percent"] = 10
        await photo("historis-1440", ".bmt-page-header")

        for row in ((5, 38, 25, "14,60", 260), (20, 149, 91, "57,23", 194), (10, 75, 48, "28,81", 237)):
            await select_coverage(row[0])
            await expect_values(*row)
        report["coverage_choices"] = [5, 10, 20]
        await c.evaluate(
            '[...document.querySelectorAll(".st-key-historical_coverage summary")]'
            '.find(e=>e.textContent.includes("Cara membaca hasil")).click()'
        )
        for phrase in ("48 dari 75", "48 dari 285", "5%: 25", "10%: 37–55", "20%: 85–94"):
            assert await c.evaluate(f'document.querySelector(".st-key-historical_coverage").innerText.includes({json.dumps(phrase)})')

        initial = await c.evaluate('document.querySelector(".hi-scope").textContent')
        await choose_filter("Tahun realisasi", "2021")
        await wait(f'document.querySelector(".hi-scope")?.textContent!=={json.dumps(initial)}')
        await wait('document.querySelector(".hi-scope")?.textContent.includes("cakupan filter: 4 record")')
        await choose_filter("Durasi kontrak", "≤ 90 hari")
        await wait('document.querySelector(".hi-scope")?.textContent.includes("cakupan filter: 1 record")')
        await choose_filter("Nominal pembiayaan", "< Rp10.000.000")
        await wait('document.querySelector(".hi-scope")?.textContent.includes("cakupan filter: 0 record")')
        await expect_values(10, 75, 48, "28,81", 237)
        await select_coverage(5)
        assert await c.evaluate('document.querySelector(".hi-scope").textContent.includes("cakupan filter: 0 record")')
        report["filters_isolated_both_directions"] = True
        await c.evaluate('document.querySelector(".st-key-historical_filters [data-testid=stButton] button").click()')
        await wait(f'document.querySelector(".hi-scope")?.textContent==={json.dumps(initial)}')

        report["viewports"] = []
        await select_coverage(10)
        for width, height, dpr in ((1440, 900, 1), (982, 776, 1.25), (480, 860, 1)):
            await size(width, height, dpr)
            await photo(f"simulasi-{width}", ".st-key-historical_coverage")
            assert await c.evaluate("""(() => {
                const container=document.querySelector('[data-testid=stMain]');
                const panel=document.querySelector('.hi-coverage-result');
                return container.scrollWidth<=container.clientWidth+1 && panel.scrollWidth<=panel.clientWidth+1
                    && panel.getBoundingClientRect().right<=innerWidth+1;
            })()"""), width
            report["viewports"].append([width, height, dpr])
        await size(1440, 900, 1)

        await c.evaluate('document.querySelector(".st-key-historical_coverage").scrollIntoView({block:"start",behavior:"instant"})')
        await c.evaluate("window.coverageEvents=[]")
        await select_coverage(5)
        await wait('window.coverageEvents.some(e=>e.phase==="start" && e.kind==="horizontal")')
        report["coverage_change_animated"] = True

        await c.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
        await wait("window.BMTMotion.inspect().reduced")
        await c.evaluate("window.coverageEvents=[]")
        await select_coverage(20)
        await expect_values(20, 149, 91, "57,23", 194)
        assert not await c.evaluate('window.coverageEvents.some(e=>e.phase==="start")')
        report["reduced_motion"] = True
        await c.call("Emulation.setEmulatedMedia", features=[])

        for year, value in (("2021", None), ("2022", b"not a valid artifact")):
            if value is None:
                artifact.unlink()
            else:
                artifact.write_bytes(value)
            await choose_filter("Tahun realisasi", year)
            await wait('document.querySelector(".st-key-historical_coverage")?.innerText.includes("Simulasi belum tersedia")')
            assert await c.evaluate('!!document.querySelector(".hi-chart") && !document.querySelector(".hi-coverage-result")')
            assert await c.evaluate('!!document.querySelector(".st-key-historical_filters input")')
        await photo("artefak-tidak-valid", ".st-key-historical_coverage")
        artifact.write_bytes(verified_bytes)
        await choose_filter("Tahun realisasi", "2020")
        await wait('!!document.querySelector(".hi-coverage-result")')
        report["missing_invalid_artifact_isolated_and_recovery"] = True

        await open_page()
        await login("admin")
        await c.call("Page.navigate", url=app + ROUTE)
        await wait('document.body.innerText.includes("Anda tidak memiliki akses ke halaman ini.")')
        assert not await c.evaluate('!!document.querySelector(".hi-root, .st-key-historical_coverage")')
        report["unauthenticated_and_admin_blocked"] = True
        c.session = None
        await c.call("Browser.close")

    (OUT / "browser.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print("PASS: official browser checks for scenarios, scope, artifact failure, access and viewports.")


def main():
    from tests.historical_redesign_data import publish_fixture
    from tests.mysql_support import create_test_database, get_test_connection
    from tests.test_auth_mysql import AuthMySQLTests
    from src.ui.executive.historical_coverage import COVERAGE_ARTIFACT

    browser_binary = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    assert browser_binary.is_file(), "Local Chrome is required"
    OUT.mkdir(parents=True, exist_ok=True)
    database = create_test_database("bi_bmt_test_hist_coverage_" + uuid4().hex[:12])
    fixture = SimpleNamespace(factory=lambda: get_test_connection(database=database))
    users = {}
    user_ids = []
    for role in ("admin", "executive"):
        user_id, name, password = AuthMySQLTests.user(fixture, (role,))
        user_ids.append(user_id)
        users[role] = (name, password)

    try:
        publish_fixture(fixture.factory, user_ids[0])
        server_port, chrome_port = free_port(), free_port()
        with tempfile.TemporaryDirectory(prefix="bmt-historical-coverage-") as temp:
            test_artifact = Path(temp) / "results.json"
            verified_bytes = COVERAGE_ARTIFACT.read_bytes()
            test_artifact.write_bytes(verified_bytes)
            # Redirect only the test process's artifact reader to a disposable copy.
            launcher = (
                "import sys; from pathlib import Path; "
                "from src.ui.executive import historical_coverage; "
                "historical_coverage.COVERAGE_ARTIFACT = Path(sys.argv.pop(1)); "
                "from scripts.run_dashboard import main; main()"
            )
            env = dict(os.environ, DB_NAME=database, BI_BMT_MODEL_UI_ENABLED="0")
            server = spawn([sys.executable, "-B", "-c", launcher, str(test_artifact), "--port", str(server_port)], env=env)
            try:
                app = f"http://127.0.0.1:{server_port}"
                wait_http(app + "/_stcore/health", server)
                browser = spawn([
                    str(browser_binary), "--headless=new", f"--remote-debugging-port={chrome_port}",
                    f"--user-data-dir={Path(temp) / 'chrome'}", "--no-first-run",
                    "--no-default-browser-check", "--disable-background-networking", "about:blank",
                ])
                try:
                    ws_url = json.loads(wait_http(f"http://127.0.0.1:{chrome_port}/json/version", browser))["webSocketDebuggerUrl"]
                    asyncio.run(check(ws_url, app, users, test_artifact, verified_bytes))
                    browser.wait(timeout=10)
                finally:
                    stop(browser)
            finally:
                stop(server)
    finally:
        with fixture.factory() as conn:
            with conn.cursor() as cursor:
                cursor.executemany(
                    "UPDATE app_users SET is_active=0, password_hash=NULL WHERE user_id=%s",
                    [(user_id,) for user_id in user_ids],
                )
            conn.commit()
        print("Isolated fixture accounts disabled. Owned processes stopped.")


if __name__ == "__main__":
    main()
