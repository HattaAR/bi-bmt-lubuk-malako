"""Exercise Riwayat & Tren on the official launcher with isolated synthetic data."""

import asyncio
import base64
from datetime import date
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from websockets.asyncio.client import connect

from scripts.check_historical_coverage_browser import free_port, spawn, stop, wait_http
from scripts.check_login_visual import CDP
from src.database.history_trends import get_history_trends
from src.database.trend_comparison import TEST_KPI_DEFINITION, publication_signature
from src.ui.shared.paths import ROOT
from tests.marketing_stage6_support import synthetic_database

OUT = ROOT / "docs/screenshots/executive-decisions/trends"
ROUTE = "/riwayat-tren"


def create_publication(holder, name, scope, position, entries, *, export=None):
    stored = holder.portfolio([(code, "10000", amount, arrears, 0, 0) for code, amount, arrears in entries])
    with holder.factory() as connection, connection.cursor() as cursor:
        cursor.execute(
            "UPDATE dataset_versions SET report_name=%s, scope_description=%s, position_date=%s,"
            " position_date_status=%s, export_period_text=%s WHERE dataset_version_id=%s",
            (name, scope, position, "confirmed" if position else "unknown", export, stored["dataset"]),
        )
        cursor.execute(
            "INSERT INTO dataset_sources (dataset_version_id, source_file_id, source_role, sheet_name)"
            " SELECT dataset_version_id, MIN(source_file_id), 'active_primary', 'SQLRESULT'"
            " FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s GROUP BY dataset_version_id",
            (stored["dataset"],),
        )
        connection.commit()
    return next(row for row in get_history_trends(connection_factory=holder.factory)["reports"]
                if row["publication_id"] == stored["publication"])


async def check(ws_url, url, holder, users, manifest):
    result = {}
    first = create_publication(holder, "Laporan periode Juli", "Cakupan sintetis", None,
                               [("L", "90", "1")], export="Juli 2026")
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

        async def size(width, height, dpr=1):
            await c.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                         deviceScaleFactor=dpr, mobile=False)
            await c.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

        async def login(role):
            c.session = None
            context = await c.call("Target.createBrowserContext")
            tab = await c.call("Target.createTarget", url="about:blank", **context)
            c.session = (await c.call("Target.attachToTarget", flatten=True, **tab))["sessionId"]
            await c.call("Page.enable")
            await c.call("Page.navigate", url=url + ROUTE)
            await wait('!!document.querySelector("input[type=password]")')
            assert not await c.evaluate('!!document.querySelector(".rt-reports-frame,.rt-comparison")')
            for sel, value in zip(('input[aria-label=Username]', 'input[type=password]'), users[role]):
                await c.evaluate(f"document.querySelector({json.dumps(sel)}).focus()")
                await c.call("Input.insertText", text=value)
            await c.evaluate('document.querySelector("[data-testid=stFormSubmitButton] button").click()')
            shell = ".st-key-executive_sidebar" if role == "executive" else ".st-key-admin_shell"
            await wait(f"!!document.querySelector({json.dumps(shell)})")

        async def expect_text(selector, expected):
            await wait(f'document.querySelector({json.dumps(selector)})?.innerText.includes({json.dumps(expected)})')

        async def refresh(report):
            await c.call("Page.reload")
            row = f'tr[data-current=true][data-publication="{report["publication_id"]}"]'
            await wait(f"!!document.querySelector({json.dumps(row)})")
            await wait('document.querySelector("[data-testid=stApp]")?.dataset.testScriptState==="notRunning"')

        async def choose(label, option):
            selector = f'input[role=combobox][aria-label="{label}"]'
            opener = (f'document.querySelector({json.dumps(selector)})'
                      '?.closest(".react-aria-ComboBox")?.querySelector("button[aria-label=Open]")')
            await wait(f'({opener})?.disabled===false')
            await c.evaluate(f'document.querySelector({json.dumps(selector)}).scrollIntoView({{block:"center",behavior:"instant"}})')
            await c.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            point = await c.evaluate(
                f'(()=>{{const r=({opener})'
                '.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()'
            )
            for kind in ("mousePressed", "mouseReleased"):
                await c.call("Input.dispatchMouseEvent", type=kind, button="left", clickCount=1, **point)
            match = f'[...document.querySelectorAll("[role=option]")].find(e=>e.textContent.trim()==={json.dumps(option)})'
            await wait(f"!!({match})")
            await c.evaluate(f"({match}).click()")
            await wait(f'document.querySelector({json.dumps(selector)})?.value==={json.dumps(option)}')

        async def photo(name, selector=None):
            if selector:
                await c.evaluate(f'document.querySelector({json.dumps(selector)}).scrollIntoView({{block:"center",behavior:"instant"}})')
            else:
                await c.evaluate('document.querySelector("[data-testid=stMain]").scrollTo({top:0,behavior:"instant"})')
            await asyncio.sleep(0.85)
            image = await c.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (OUT / f"{name}.png").write_bytes(base64.b64decode(image["data"]))

        async def unavailable(message):
            await expect_text(".rt-trend-unavailable", message)
            selector = '.rt-comparison,[aria-label="Periode awal"]'
            assert not await c.evaluate(f"!!document.querySelector({json.dumps(selector)})")

        await login("executive")
        await c.call("Page.navigate", url=url + ROUTE)
        await wait('location.pathname!=="/riwayat-tren" && !!document.querySelector(".rt-reports-frame")')
        await expect_text('[role=tab][aria-selected=true]', 'Riwayat & Tren')
        await size(1440, 900)
        await unavailable("Tren belum tersedia: belum ada tanggal posisi terkonfirmasi.")
        await expect_text(".rt-reports-frame", "Juli 2026")
        assert not await c.evaluate('document.querySelector(".rt-reports-frame").innerText.includes("31-07-2026")')
        await photo("riwayat-unknown-1440")
        assert await c.evaluate("document.querySelectorAll('.rt-reports-frame tbody tr[data-publication]').length===1")
        assert not await c.evaluate(f'document.querySelector(".rt-reports-frame").innerHTML.includes("{first["source_hashes"][0]}")')
        result["single_unknown_with_separate_export_month"] = True

        original = create_publication(holder, "Posisi Januari awal", "Cakupan sintetis A", date(2026, 1, 31),
                                      [("L", "90", "1")])
        await refresh(original)
        await unavailable("baru tersedia satu tanggal posisi terkonfirmasi.")
        early = create_publication(holder, "Posisi Januari koreksi", "Cakupan sintetis A", date(2026, 1, 31),
                                   [("L", "800", "10"), ("KL", "200", "50")])
        await refresh(early)
        await unavailable("baru tersedia satu tanggal posisi terkonfirmasi.")
        await expect_text(f'tr[data-publication="{original["publication_id"]}"]', "Versi lain pada posisi yang sama")
        await expect_text(f'tr[data-publication="{early["publication_id"]}"]', "Versi berlaku untuk posisi ini")
        result["correction_retained_single_confirmed_position"] = True

        out_of_scope = create_publication(holder, "Posisi Februari cakupan B", "Cakupan sintetis B", date(2026, 2, 28),
                                          [("L", "9000", "200")])
        await refresh(out_of_scope)
        await unavailable("kesebandingan cakupan bisnis belum disahkan.")
        result["different_periods_without_scope_proof_blocked"] = True

        late = create_publication(holder, "Posisi Februari koreksi", "Cakupan sintetis A", date(2026, 2, 28),
                                  [("L", "1000", "40"), ("L", "500", "0"), ("KL", "500", "60")])
        current = create_publication(holder, "Posisi Maret cakupan B", "Cakupan sintetis B", date(2026, 3, 31),
                                     [("L", "9000", "200")])
        manifest.write_text(json.dumps({"database": holder.database, "pairs": [{
            "early_signature": publication_signature(early), "late_signature": publication_signature(late),
            "scope_evidence": "Fixture Januari dan Februari sama-sama cakupan sintetis A",
            "definition_evidence": "Fixture memakai definisi KPI dan pengolahan yang sama",
            "kpi_definition": TEST_KPI_DEFINITION,
        }]}), encoding="utf8")
        with patch.dict(os.environ, {"BI_BMT_TREND_TEST_APPROVALS": str(manifest)}):
            approved = get_history_trends(connection_factory=holder.factory)
            assert approved["pairs"] == [(early["publication_id"], late["publication_id"])], approved["readiness"]
        await refresh(current)
        await expect_text(".rt-current", "Posisi Maret cakupan B")
        assert not await c.evaluate('!!document.querySelector(".rt-comparison")')
        await choose("Periode awal", "31-01-2026 · Posisi Januari koreksi")
        await choose("Periode akhir", "28-02-2026 · Posisi Februari koreksi")
        await expect_text('.rt-kpi[data-metric=outstanding_principal]', "+Rp1.000,00")
        for metric, values in (
            ("active_contracts", ["2", "3", "+1"]),
            ("outstanding_principal", ["Rp1.000,00", "Rp2.000,00", "+Rp1.000,00"]),
            ("overdue_principal", ["Rp60,00", "Rp100,00", "+Rp40,00"]),
            ("npf_percent", ["20,00%", "25,00%", "+5,00 poin persentase"]),
        ):
            selector = f'.rt-kpi[data-metric="{metric}"] dd'
            actual = await c.evaluate(f'[...document.querySelectorAll({json.dumps(selector)})].map(e=>e.textContent)')
            assert actual == values, (metric, actual)
        assert await c.evaluate('document.querySelector(".rt-delta-table").innerText.includes("+Rp300,00")')
        await expect_text(".rt-pair-chart", "Jumlah kontrak per kolektibilitas")
        metric_button = '[...document.querySelectorAll(".st-key-trend_chart_metric button")].find(e=>e.innerText.trim().includes("Sisa pokok"))'
        await wait(f'!!({metric_button})')
        await c.evaluate(f'({metric_button}).click()')
        await expect_text(".rt-pair-chart", "Sisa pokok per kolektibilitas")
        await expect_text(".rt-pair-chart", "Rp1.500,00")
        result["approved_pair_reconciled_while_third_position_active"] = True

        for width, height, dpr in ((1440, 900, 1), (982, 776, 1.25), (480, 860, 1)):
            await size(width, height, dpr)
            await photo(f"perbandingan-{width}", ".rt-comparison")
            assert await c.evaluate("""(() => {
                const main=document.querySelector('[data-testid=stMain]');
                return main.scrollWidth<=main.clientWidth+1 &&
                    ['.rt-current','.rt-comparison','.rt-pair-chart','.rt-delta-table'].every(
                        sel=>document.querySelector(sel).getBoundingClientRect().right<=innerWidth+1);
            })()"""), width
        result["viewports"] = [[1440, 900, 1], [982, 776, 1.25], [480, 860, 1]]

        await login("admin")
        await c.call("Page.navigate", url=url + ROUTE)
        await wait('document.body.innerText.includes("Anda tidak memiliki akses ke halaman ini.")')
        assert not await c.evaluate('!!document.querySelector(".rt-reports-frame,.rt-comparison")')
        result["executive_only"] = True
        c.session = None
        await c.call("Browser.close")
    (OUT / "browser.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print("PASS: official browser history, approvals, each period KPI, narrow layout and executive guard.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    with tempfile.TemporaryDirectory(prefix="bmt-trends-stage7-") as temp, synthetic_database() as (holder, users):
        manifest = Path(temp) / "comparison.json"
        server_port, chrome_port = free_port(), free_port()
        url = f"http://127.0.0.1:{server_port}"
        env = dict(os.environ, DB_NAME=holder.database, BI_BMT_MODEL_UI_ENABLED="0",
                   BI_BMT_TREND_TEST_APPROVALS=str(manifest))
        server = spawn([sys.executable, "-B", "-m", "scripts.run_dashboard", "--port", str(server_port)], env=env)
        try:
            wait_http(url + "/_stcore/health", server)
            browser = spawn([
                str(chrome), "--headless=new", f"--remote-debugging-port={chrome_port}",
                f"--user-data-dir={Path(temp) / 'chrome'}", "--no-first-run",
                "--disable-background-networking", "about:blank",
            ])
            try:
                ws_url = json.loads(wait_http(f"http://127.0.0.1:{chrome_port}/json/version", browser))["webSocketDebuggerUrl"]
                asyncio.run(check(ws_url, url, holder, users, manifest))
                browser.wait(timeout=10)
            finally:
                stop(browser)
        finally:
            stop(server)
    print("Owned processes stopped, fixture accounts disabled, and temporary manifest removed.")


if __name__ == "__main__":
    main()
