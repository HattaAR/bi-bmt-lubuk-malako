"""Verify compact dashboard copy with synthetic accounts via the official launcher."""

import asyncio
import base64
import json
import os
from pathlib import Path
import sys
import tempfile

from websockets.asyncio.client import connect

from scripts.check_historical_coverage_browser import free_port, spawn, stop, wait_http
from scripts.check_login_visual import CDP
from tests.historical_redesign_data import publish_fixture
from tests.marketing_stage6_support import synthetic_database
from tests.maturity_support import install_fixture
from tests.test_admin_upload import reference_bytes, workbook_bytes


INDICATORS = "--indicators" in sys.argv
OUT = Path("docs/screenshots/ui-indicators-2026-11-27" if INDICATORS else
           "docs/screenshots/executive-decisions" if "--decisions" in sys.argv else "docs/screenshots/dashboard-copy")


async def check(ws_url, url, users, workbook, *, admin_only=False, reminder_code=None, replace_publication=None):
    report = {}
    async with connect(ws_url, max_size=24_000_000) as ws:
        c = CDP(ws)

        async def wait(expression):
            for _ in range(400):
                try:
                    if await c.evaluate(expression):
                        return
                except RuntimeError as error:
                    if str(error) != "CDP command failed: Runtime.evaluate":
                        raise
                await asyncio.sleep(.05)
            state = await c.evaluate("""({
                path:location.pathname, summary:document.querySelector('.pm-scope-summary')?.innerText,
                scope:[...document.querySelectorAll('.st-key-monitor_scope button')].map(b=>[b.textContent,b.getAttribute('aria-checked')]),
                filters:[...document.querySelectorAll('[data-testid=stMain] input[role=combobox]')].map(i=>[i.getAttribute('aria-label'),i.value]),
                marketing:[...document.querySelectorAll('.mk-composition .mk-row-head')].map(e=>e.innerText),
                metric:[...document.querySelectorAll('.st-key-marketing_composition_metric button')].map(b=>[b.textContent,b.getAttribute('aria-checked')]),
                alerts:[...document.querySelectorAll('[data-testid=stAlert],[data-testid=stException]')].map(e=>e.innerText),
            })""")
            (OUT / "browser-failure.json").write_text(json.dumps(state, indent=2), encoding="utf8")
            raise AssertionError(expression)

        async def idle():
            await wait('document.querySelector("[data-testid=stApp]")?.dataset.testScriptState==="notRunning"')
            assert not await c.evaluate('!!document.querySelector("[data-testid=stException]")')

        async def click(selector):
            await wait(f'!!document.querySelector({json.dumps(selector)})')
            await c.evaluate(f'document.querySelector({json.dumps(selector)}).click()')

        async def click_text(selector, text, *, native=False):
            query = (f'[...document.querySelectorAll({json.dumps(selector)})].find(e=>'
                     f'e.getClientRects().length && e.textContent.trim().endsWith({json.dumps(text)}))')
            await wait(f'!!({query})')
            if native:
                await c.evaluate(f'({query}).scrollIntoView({{block:"center",behavior:"instant"}})')
                await c.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                point = await c.evaluate(
                    f'(()=>{{const r=({query}).getBoundingClientRect();return {{x:r.x+r.width/2,y:r.y+r.height/2}}}})()'
                )
                for event in ("mousePressed", "mouseReleased"):
                    await c.call("Input.dispatchMouseEvent", type=event, button="left", clickCount=1, **point)
            else:
                await c.evaluate(f'({query}).click()')

        async def route(path, destination):
            link = f'[...document.querySelectorAll("a")].find(a=>a.pathname==="/{path}")'
            await wait(f'!!({link})')
            await c.evaluate(f'({link}).click()')
            await wait(f'location.pathname==="/{path}" && !!document.querySelector({json.dumps(destination)})')
            await idle()
            print(f"Opened {path}", flush=True)

        async def login(role):
            c.session = None
            context = await c.call("Target.createBrowserContext")
            tab = await c.call("Target.createTarget", url="about:blank", **context)
            c.session = (await c.call("Target.attachToTarget", flatten=True, **tab))["sessionId"]
            await c.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
            await c.call("Page.navigate", url=url)
            await wait('!!document.querySelector("input[type=password]")')
            for selector, value in zip(('input[aria-label=Username]', 'input[type=password]'), users[role]):
                await c.evaluate(f'document.querySelector({json.dumps(selector)}).focus()')
                await c.call("Input.insertText", text=value)
            await click('[data-testid=stFormSubmitButton] button')

        async def contains(selector, *expected):
            target = f'document.querySelector({json.dumps(selector)})'
            await wait(f'{json.dumps(expected)}.every(text=>{target}?.innerText.includes(text))')

        async def choose(label, option):
            combo = f'input[role=combobox][aria-label="{label}"]'
            await wait(f'!!document.querySelector({json.dumps(combo)})')
            await idle()
            opener = (f'document.querySelector({json.dumps(combo)})'
                      '.closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]")')
            await c.evaluate(f'{opener}.scrollIntoView({{block:"center",behavior:"instant"}})')
            await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            await wait(f"""(() => {{
                const button={opener}, r=button.getBoundingClientRect();
                return !button.disabled && button.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }})()""")
            point = await c.evaluate(f'(()=>{{const r={opener}.getBoundingClientRect();return {{x:r.x+r.width/2,y:r.y+r.height/2}}}})()')
            for event in ("mousePressed", "mouseReleased"):
                await c.call("Input.dispatchMouseEvent", type=event, button="left", clickCount=1, **point)
            await click_text("[role=option]", option)
            await wait(f'document.querySelector({json.dumps(combo)})?.value==={json.dumps(option)}')
            await idle()

        async def reset_monitoring():
            await click_text(".st-key-monitor_filters button", "Reset filter")
            await wait("""(() => {
              const value=label=>document.querySelector('input[aria-label="'+label+'"]')?.value;
              return ['', 'Semua Kolektibilitas'].includes(value('Kolektibilitas'))
                && ['', 'Semua Marketing'].includes(value('Marketing'))
                && ['', 'Semua Sektor'].includes(value('Sektor'))
                && value('Tunggakan Pokok')==='Semua'
                && ['', 'Semua'].includes(value('Status Jatuh Tempo'))
                && !document.body.innerText.includes('Filter jatuh tempo aktif:')
                && !!document.querySelector('.pm-table-review');
            })()""")
            await idle()

        async def absent(*texts):
            body = await c.evaluate("document.body.innerText")
            for text in texts:
                assert text not in body, text

        async def capture(name, selector, *, offset=0, scroll=True):
            if scroll:
                await c.evaluate(
                    f'document.querySelector({json.dumps(selector)}).scrollIntoView({{block:"center",behavior:"instant"}})'
                )
            if offset:
                await c.evaluate(f'document.querySelector("[data-testid=stMain]").scrollBy(0,{offset})')
            await idle()
            await c.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            assert await c.evaluate('(()=>{const m=document.querySelector("[data-testid=stMain]");return m.scrollWidth<=m.clientWidth+1})()')
            screenshot = await c.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (OUT / f"{name}.png").write_bytes(base64.b64decode(screenshot["data"]))

        async def close_dialog(key):
            await click(f'.st-key-{key} button')
            await wait('!document.querySelector("[role=dialog]")')
            await idle()

        async def fill(selector, value):
            await c.evaluate(f'document.querySelector({json.dumps(selector)}).focus()')
            await c.call("Input.insertText", text=value)
            for event in ("keyDown", "keyUp"):
                await c.call("Input.dispatchKeyEvent", type=event, key="Tab", code="Tab", windowsVirtualKeyCode=9)
            await idle()

        async def executive_pages(width, height, dpr):
            await login("executive")
            await c.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=dpr, mobile=False)
            await contains(".ps-kpis", "Kontrak aktif")
            await idle()
            await wait('!!document.querySelector(".st-key-executive_methodology_link a")')
            links = await c.evaluate('[...document.querySelectorAll(".st-key-executive_sidebar [class*=\'st-key-executive_\'][class*=\'_link\'] a")].map(a=>a.pathname)')
            assert len(links) == 7 and set(links) - {"/","/pimpinan"} == {
                "/pemantauan","/jatuh-tempo","/konsentrasi","/portofolio-marketing",
                "/analisis-historis","/model-metodologi"}, links
            await contains(".st-key-executive_help_heading", "BANTUAN")
            await contains(".st-key-executive_methodology_link", "Panduan Membaca Dashboard")
            await contains(".bmt-page-header", "Tanggal posisi: 1 Maret 2024")
            assert "Admin" not in await c.evaluate('document.querySelector(".bmt-page-header").innerText')
            assert await c.evaluate("""
              [...document.querySelectorAll('.st-key-executive_sidebar [data-testid=stPageLink] a p')]
              .every(p=>p.scrollWidth<=p.clientWidth+1 && getComputedStyle(p).whiteSpace==='normal')
            """)
            await contains(".ps-kpis", "Kontrak aktif", "Sisa pokok pembiayaan", "Tunggakan pokok")
            assert await c.evaluate('document.querySelectorAll(".ps-kpi").length===3 && !document.querySelector(".ps-kpi p")')
            await absent("Seluruh angka mengikuti", "Jumlah kontrak dan sisa pokok dibaca bersama", "Porsi terhadap total ", "Kontrak menunggak dan KL/D/M dapat beririsan")
            await contains(".ps-composition", "Komposisi kolektibilitas", "Batas umum NPF 5,00%")
            await capture(f"ringkasan-{width}", ".ps-kpis")
            await capture(f"fokus-pemeriksaan-{width}", ".st-key-summary_focus")

            if INDICATORS:
                await contains(".ps-kpis", "0,79% dari sisa pokok")
                await contains(".ps-ring-context", "Batas umum NPF 5,00%", "Melewati batas:")
                await contains(".ps-ring-badge", "Waspada (> 5%)")
                await contains(".st-key-summary_focus", "1 kontrak Lancar yang menunggak", "13 kontrak KL/D/M",
                               "14 kontrak unik Perlu Ditinjau")
                await click(".st-key-summary_monitor_arrears button")
            else:
                await click(".st-key-summary_monitor_review button")
            await wait('location.pathname==="/pemantauan" && !!document.querySelector(".pm-table-review [data-detail]")')
            if INDICATORS:
                await contains(".pm-scope-summary", "1 kontrak", "Rp10,00")
                await contains(".pm-table-review", "Lancar", "Lewat jatuh tempo")
            await click(".pm-table-review [data-detail]")
            await contains("[role=dialog]", "Kondisi pokok", "Alasan ditinjau")
            if INDICATORS:
                await contains("[role=dialog]", "Lewat jatuh tempo", "Lewat 366 hari (>365 hari)")
                await absent("Angsuran pokok per periode", "Tunggakan denda", "Setoran pokok terakhir")
                await capture(f"detail-jatuh-tempo-{width}", "[role=dialog]")
            await click(".st-key-monitor_sim_expander summary")
            await contains(".st-key-monitor_sim_expander", "Periode skenario", "Pembayaran skenario pertama")
            await click_text(".st-key-monitor_sim_expander button", "Hitung simulasi pokok")
            await contains("[role=dialog]", "Pilih periode skenario dan isi tanggal pembayaran pertama.")
            await close_dialog("monitor_detail_actions")
            if INDICATORS:
                await reset_monitoring()
                await click_text(".st-key-monitor_scope button", "Semua Pembiayaan")
                await wait('!!document.querySelector(".pm-table:not(.pm-table-review)")')
                await idle()
                await choose("Status Jatuh Tempo", "Sudah lewat jatuh tempo")
                await contains(".pm-scope-summary", "11 kontrak")
                await choose("Baris per halaman", "5")
                await click_text(".st-key-monitor_pagination button:not(:disabled)", "Berikutnya", native=True)
                await contains(".st-key-monitor_pagination", "Halaman 2 / 3")
                await contains(".pm-scope-summary", "11 kontrak")
                assert await c.evaluate('document.querySelectorAll(".pm-table .pm-maturity-badge").length===5')
                await capture(f"filter-jatuh-tempo-{width}", ".st-key-monitor_filter_secondary")
                await reset_monitoring()

            await route("jatuh-tempo", ".mt-chart-grid")
            await contains(".st-key-maturity_drilldown", "Lihat kelompok di Pemantauan")
            await absent("Membuka Semua Pembiayaan dengan kelompok")
            await capture(f"jatuh-tempo-bawah-{width}", ".st-key-maturity_drilldown")
            if INDICATORS:
                await choose("Kelompok jatuh tempo", "Akan jatuh tempo 1–30 hari · 2 kontrak")
                await click(".st-key-maturity_open_monitoring button")
                await wait('location.pathname==="/pemantauan" && !!document.querySelector(".pm-table:not(.pm-table-review)")')
                await contains(".st-key-monitor_redesign", "Filter jatuh tempo aktif: Akan jatuh tempo 1–30 hari")
                await contains(".pm-scope-summary", "2 kontrak")
                assert await c.evaluate("""document.querySelector('input[aria-label="Status Jatuh Tempo"]').value.includes("1–30")
                                           && !document.querySelector('.pm-table .pm-maturity-badge')""")
                await choose("Status Jatuh Tempo", "Sudah lewat jatuh tempo")
                await contains(".pm-scope-summary", "11 kontrak")
                await absent("Filter jatuh tempo aktif:")
                await reset_monitoring()

            if reminder_code:
                combo = 'input[role=combobox][aria-label="Kelompok jatuh tempo"]'
                await c.evaluate(f'document.querySelector({json.dumps(combo)}).scrollIntoView({{block:"center",behavior:"instant"}})')
                await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                point = await c.evaluate(f'(()=>{{const r=document.querySelector({json.dumps(combo)}).closest(".react-aria-ComboBox").querySelector("button[aria-label=Open]").getBoundingClientRect();return {{x:r.x+r.width/2,y:r.y+r.height/2}}}})()')
                for event in ("mousePressed","mouseReleased"):
                    await c.call("Input.dispatchMouseEvent",type=event,button="left",clickCount=1,**point)
                await click_text('[role=option]', 'Akan jatuh tempo 1–30 hari · 2 kontrak')
                await wait(f'document.querySelector({json.dumps(combo)})?.value.includes("1–30")')
                await click('.st-key-maturity_open_monitoring button')
                await contains('.pm-table:not(.pm-table-review)', reminder_code)
                await click(f'button[data-detail="{reminder_code}"]')
                await contains('[role=dialog]', 'Lancar', 'Setoran pokok terakhir', 'Rp43,00', 'Rp42,00')
                assert await c.evaluate('document.querySelector("[role=dialog]").innerText.split("Rp42,00").length===3')
                await absent('Rp901,00', 'Rp902,00', 'Rp903,00')
                await capture(f"setoran-{width}", "[role=dialog] table")
                await close_dialog("monitor_detail_actions")
                await click_text('.st-key-monitor_filters button', 'Reset filter')
                await wait('!document.body.innerText.includes("Filter jatuh tempo aktif:")')
                await contains('.st-key-monitor_pagination','Halaman 1 / 2')
                await idle()
                await click_text('.st-key-monitor_pagination button:not(:disabled)', 'Berikutnya', native=True)
                await contains('.st-key-monitor_pagination','Halaman 2')
            await route("konsentrasi", ".ca-charts")
            for label, dimension in (("Sektor ekonomi", "sector"), ("Tenor tercatat", "tenor"), ("Nominal awal", "nominal")):
                await click_text(".st-key-concentration_analysis_tab [role=tab]", label)
                await wait(f'!!document.querySelector(".ca-charts[data-dimension={dimension}]")')
                await contains(".st-key-concentration_drilldown", "Kelompok untuk diperiksa", "Lihat pembiayaan")
                assert await c.evaluate('!!document.querySelector(\'.ca-panel[data-chart=overdue_principal] [title*="Porsi dari total tunggakan"][title*="Rasio terhadap sisa pokok kelompok"]\')')
                await contains('.ca-panel[data-chart=overdue_principal] .ca-metrics',
                               "dari total tunggakan", "terhadap sisa pokok kelompok")
                await absent("Eksposur besar menunjukkan", "Membuka Semua Pembiayaan pada kelompok", "tersedia pada tooltip")
                await capture(f"konsentrasi-{dimension}-{width}", ".st-key-concentration_drilldown")
            if INDICATORS:
                await choose("Marketing", "Marketing Z")
                await contains(".ca-summary", "13 kontrak")
                await c.evaluate('document.querySelector(".ca-row[tabindex]").focus()')
                for event in ("keyDown", "keyUp"):
                    await c.call("Input.dispatchKeyEvent", type=event, key="Tab", code="Tab",
                                 windowsVirtualKeyCode=9, modifiers=8)
                assert await c.evaluate("""(() => {
                    const tab=document.activeElement;
                    const style=getComputedStyle(tab);
                    return tab.matches('.st-key-concentration_analysis [role=tab][aria-selected=true]')
                        && style.outlineColor==='rgb(20, 120, 109)' && style.boxShadow==='none';
                })()""")
            await click('.st-key-concentration_drilldown button[kind="primary"]')
            await wait('location.pathname==="/pemantauan" && !!document.querySelector(".pm-table:not(.pm-table-review)")')
            await contains(".st-key-monitor_redesign", "Filter Konsentrasi aktif")
            if INDICATORS:
                await contains(".pm-scope-summary", "13 kontrak")
                await reset_monitoring()

            await route("portofolio-marketing", ".mk-composition")
            await contains(".st-key-marketing_stage6", "Tunggakan pokok", "Lihat pembiayaan di Pemantauan")
            await absent("Tunggakan margin belum tersedia", "Tunggakan pokok merupakan bagian dari outstanding.")
            assert not await c.evaluate('!!document.querySelector(".mk-composition + table,.mk-detail")')
            if INDICATORS:
                await contains(".mk-composition", "Marketing A", "Marketing Z")
                await contains(".mk-composition .mk-composition-row", "Marketing Z")
                await click_text(".st-key-marketing_composition_metric button", "Sisa pokok")
                await contains(".mk-composition .mk-composition-row", "Marketing A")
                assert await c.evaluate('document.querySelector(".mk-composition .mk-track").title.includes("Rp")')
            await capture(f"marketing-kualitas-{width}", ".st-key-marketing_quality_drilldown")
            if INDICATORS:
                await choose("Sektor", "Sektor I")
                await choose("Marketing untuk diperiksa", "Marketing Z")
                await click(".st-key-marketing_open_quality button")
                await wait('location.pathname==="/pemantauan" && !!document.querySelector(".pm-table:not(.pm-table-review)")')
                await contains(".pm-scope-summary", "13 kontrak")
                assert await c.evaluate("""document.querySelector('input[aria-label="Sektor"]').value==="Sektor I"
                                           && document.querySelector('input[aria-label="Marketing"]').value==="Marketing Z" """)
                await reset_monitoring()
                await route("portofolio-marketing", ".mk-composition")
            await click_text(".st-key-marketing_tabs [role=tab]", "Beban Pemantauan")
            await contains(".mk-workload-ranking", "Kontrak perlu ditinjau", "Tunggakan pokok")
            await capture(f"marketing-beban-{width}", ".st-key-marketing_open_review")
            await click(".st-key-marketing_open_review button")
            await wait('location.pathname==="/pemantauan" && !!document.querySelector(".pm-table-review")')

            await route("analisis-historis", ".hi-chart")
            await absent("Definisi, cakupan, dan kualitas data", "Pola historis pembiayaan selesai tidak memastikan",
                         "Jika hanya sebagian pembiayaan", "Hasil eksplorasi historis ini memberi dasar")
            await contains(".hi-chart", "median 8 hari")
            await absent("Rincian Durasi Kontrak")
            await contains(".hi-summary", "Dikecualikan")
            await contains(".st-key-historical_coverage", "Data uji historis: 742 record", "Tidak memprediksi kontrak aktif.")
            await capture(f"historis-ke-simulasi-{width}", ".hi-chart")
            for coverage, selected, late, random, outside in ((5, "38", "25", "14,60", "260"), (10, "75", "48", "28,81", "237"), (20, "149", "91", "57,23", "194")):
                await click_text(".st-key-historical_coverage_percent button", f"{coverage}%")
                await wait(f'!!document.querySelector(\'.hi-coverage-result[data-coverage="{coverage}"]\')')
                await contains(".hi-coverage-result", selected, f"{late} kasus", f"{random} kasus", outside)
                await contains(".hi-coverage-axis span:last-child", f"{selected} kasus")
            await click_text(".st-key-historical_coverage_percent button", "10%")
            await wait('!!document.querySelector(\'.hi-coverage-result[data-coverage="10"]\')')
            await capture(f"simulasi-{width}", ".hi-coverage-result")

            await c.call("Page.navigate", url=url+"/riwayat-tren")
            await wait('!!document.querySelector(".rt-trend-unavailable") && location.pathname!=="/riwayat-tren"')
            await contains('[role=tab][aria-selected=true]', 'Riwayat & Tren')
            await contains(".rt-trend-unavailable", "Tren belum tersedia: baru tersedia satu tanggal posisi terkonfirmasi.")
            await contains(".rt-reports-frame", "Tanggal Posisi", "Dipakai dashboard")
            await absent("Satu baris per versi", "Unggah adalah waktu pertama", "TREN KONDISI PEMBIAYAAN")
            assert await c.evaluate('document.querySelector(".rt-trend-unavailable").children.length===1')
            await capture(f"tren-{width}", ".st-key-trend_panel", offset=-115)
            await click(".st-key-trend_report_details summary")
            await contains(".rt-detail", "Tanggal posisi", "ID publikasi")

            await click_text('.st-key-trend_empty button','Lihat Kondisi Saat Ini')
            await contains('.ps-kpis','Kontrak aktif')
            await route("model-metodologi", ".st-key-methodology_tabs")
            for tab, expected in (("Penggunaan Skor", ".st-key-methodology_status"),
                                  ("Data & Definisi", ".st-key-methodology_definitions")):
                await click_text(".st-key-methodology_tabs [role=tab]", tab)
                await wait(f'!!document.querySelector("{expected}")')
                await capture(f"metodologi-{tab.split()[0].lower()}-{width}", expected)
            await contains(".st-key-methodology_definitions", "Arti Indikator Dashboard", "Simulasi pokok")
            assert await c.evaluate('document.querySelectorAll(".st-key-methodology_tabs [role=tab]").length===2')
            assert not await c.evaluate('document.querySelector(".st-key-methodology_data_content")?.innerText.includes("Data yang Digunakan")')

        async def admin_pages(width, height, dpr):
            await login("admin")
            await c.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=dpr, mobile=False)
            await contains(".st-key-admin_files", "SQLRESULT", "Maksimal 50 MB")
            await contains(".st-key-admin_metadata", "Nama Laporan Pengenal *", "Cakupan Laporan *")
            await capture(f"unggah-{width}", ".st-key-admin_files")
            if width == 1440:
                await fill(".st-key-admin_report_name input", "Laporan sintetis untuk uji teks")
                doc = await c.call("DOM.getDocument")
                node = await c.call("DOM.querySelector", nodeId=doc["root"]["nodeId"], selector="input[type=file]")
                await c.call("DOM.setFileInputFiles", nodeId=node["nodeId"], files=[str(workbook)])
                await wait('document.querySelector(".st-key-admin_validate button")?.disabled===false')
                await click(".st-key-admin_validate button")
                await contains(".st-key-admin_checks", "Format, sheet, atau metadata sumber", "Penghambat",
                               "Perbaiki sumber dan jalankan pemeriksaan ulang.")
                await click(".st-key-admin_edit button")
                await wait('!!document.querySelector(".st-key-admin_scope textarea")')
                await fill(".st-key-admin_scope textarea", "Seluruh kontrak sintetis pada fixture.")
                assert await c.evaluate('document.querySelector(".st-key-admin_scope textarea").value.length>0')
                assert await c.evaluate('document.querySelector(".st-key-admin_report_name input").value.length>0')
                await wait('document.querySelector(".st-key-admin_validate button")?.disabled===false')
                await click(".st-key-admin_validate button")
                await wait('!!document.querySelector(".st-key-admin_checks_tab")')
                await idle()
                await capture("pemeriksaan-admin", ".st-key-admin_checks")
                assert not await c.evaluate('!!document.querySelector(".adm-status.blocking")'), "Corrected synthetic upload still blocked"
                await click_text(".st-key-admin_checks_tab [role=tab]", "Pratinjau Data", native=True)
                await wait('document.querySelector(".st-key-admin_checks .adm-table th")?.textContent==="Lineage"')
                await click_text(".st-key-admin_checks_tab [role=tab]", "Hasil Pemeriksaan", native=True)
                await wait('!!document.querySelector(".st-key-admin_warning_ack input")')
                await click(".st-key-admin_warning_ack input")
                await wait('document.querySelector(".st-key-admin_load button")?.disabled===false')
                await click(".st-key-admin_load button")
                await wait('!!document.querySelector(".st-key-admin_preview button")')
                await click(".st-key-admin_preview button")
                await contains(".st-key-admin_upload_redesign", "Konfirmasi Data untuk Dashboard")
                await wait('!!document.querySelector(".st-key-admin_publish button")')
                assert await c.evaluate('document.querySelector(".st-key-admin_publish button").disabled')
                await capture("konfirmasi-admin", ".st-key-admin_publish_ack")

            await route("admin-riwayat", ".ah-table")
            await capture(f"riwayat-admin-{width}", ".st-key-ah_inventory")
            await click(".ah-table button[data-detail]")
            await contains(".st-key-ah_detail", "Hasil validasi tersimpan", "Publikasi")
            await close_dialog("ah_close")
            if INDICATORS:
                await c.call("Page.navigate", url=url+"/pemantauan")
                await contains('[data-testid=stMain]', 'Anda tidak memiliki akses')
                assert not await c.evaluate('!!document.querySelector(".pm-table")')

        viewports = ((1366, 768, 1), (1440, 900, 1), (982, 776, 1.25)) if INDICATORS else ((1440, 900, 1), (982, 776, 1.25))
        for width, height, dpr in viewports:
            if not admin_only:
                await executive_pages(width, height, dpr)
            if reminder_code:
                await login("admin")
                await contains(".st-key-admin_files", "SQLRESULT")
                await route("admin-riwayat", ".ah-table")
                for path in ("riwayat-tren", "analisis-historis"):
                    await c.call("Page.navigate", url=url+"/"+path)
                    await contains('[data-testid=stMain]', 'Anda tidak memiliki akses')
                    assert not await c.evaluate('!!document.querySelector(".hi-chart,.rt-reports-frame,.ps-kpis")')
            else:
                await admin_pages(width, height, dpr)
            report[str(width)] = "Admin only" if admin_only else "Six targets, Monitoring detail/simulation, Maturity, Methodology tabs, and Admin"
            if reminder_code:
                report[str(width)] = "Enam menu, bantuan, bookmark, empat drilldown, detail setoran, reset, pagination, simulasi, median dan akses admin."
                (OUT / f"verified-{width}.json").write_text(json.dumps(report[str(width)], ensure_ascii=False), encoding="utf8")
            print(f"PASS {width}×{height}, DPR {dpr}", flush=True)

        if replace_publication:
            await login("executive")
            await contains(".ps-kpis", "Kontrak aktif")
            await c.call("Page.navigate", url=url+"/portofolio-marketing")
            await contains(".mk-composition", "Marketing Z")
            replace_publication()
            await click(".st-key-marketing_open_quality button")
            await contains('[data-testid=stMain]', 'Publikasi telah berubah')
            assert not await c.evaluate('!!document.querySelector(".pm-table")')
            await click_text('[data-testid=stMain] button', 'Reset filter')
            await click_text('.st-key-monitor_scope button', 'Semua Pembiayaan')
            await contains(".bmt-page-header", "Tanggal posisi belum dikonfirmasi")
            await wait("""document.querySelector('input[aria-label="Status Jatuh Tempo"]')?.disabled===true""")
            assert not await c.evaluate('!!document.querySelector(".pm-maturity-badge")')
            report["stale_publication"] = "Aksi lama ditolak dan reset membaca tanggal posisi belum dikonfirmasi."

        c.session = None
        await c.call("Browser.close")
    (OUT / ("browser-admin.json" if admin_only else "browser.json")).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bmt-copy-") as temp, synthetic_database() as (holder, users):
        holder.db_name = holder.database
        snapshot = install_fixture(holder)
        def replace_publication():
            holder.portfolio([('L','100','100','0',0,0)])

        if INDICATORS:
            with holder.factory() as connection, connection.cursor() as cursor:
                for identifier, label in zip(snapshot["marketing"], ("Marketing Z", "Marketing A")):
                    cursor.execute("UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s", (label, identifier))
                for identifier, label in zip(snapshot["sectors"], ("Sektor I", "Sektor II")):
                    cursor.execute("UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s", (label, identifier))
                cursor.execute("""UPDATE fact_pembiayaan_aktif SET overdue_principal=10
                               WHERE dataset_version_id=%s AND source_row_number=2""", (snapshot["dataset"],))
                cursor.execute("""UPDATE fact_pembiayaan_aktif f JOIN dim_kolektibilitas c USING(collectibility_id)
                               SET f.collectibility_id=(SELECT collectibility_id FROM dim_kolektibilitas WHERE collectibility_code='KL')
                               WHERE f.dataset_version_id=%s AND c.collectibility_code='OTHER'""", (snapshot["dataset"],))
                cursor.execute("""UPDATE fact_pembiayaan_aktif SET outstanding_principal=900, original_principal=900
                               WHERE dataset_version_id=%s AND source_row_number=3""", (snapshot["dataset"],))
                connection.commit()
            from src.database.marketing_analysis import get_marketing_analysis
            groups = get_marketing_analysis(connection_factory=holder.factory)["groups"]
            assert [(g["label"],g["contracts"],g["outstanding_principal"]) for g in groups] == [
                ("Marketing A",9,1700), ("Marketing Z",13,1200)
            ]
        reminder_code = None
        if "--decisions" in sys.argv:
            from unittest.mock import patch
            from tests.executive_decisions_fixture import install_deposits
            with patch.dict(os.environ, {"BI_BMT_DEPOSIT_TEST_DATABASE":holder.database}):
                reminder_code = install_deposits(holder,snapshot)
        publish_fixture(holder.factory, holder.actor)
        root = Path(temp)
        workbook = root / "pembiayaan-sintetis.xlsx"
        workbook.write_bytes(workbook_bytes())
        reference = root / "kamus-sintetis.xlsx"
        reference.write_bytes(reference_bytes())
        port, chrome_port = free_port(), free_port()
        url = f"http://127.0.0.1:{port}"
        env = dict(os.environ, DB_NAME=holder.database, BI_BMT_MODEL_UI_ENABLED="0",
                   BI_BMT_REFERENCE_FILE=str(reference), BI_BMT_UPLOAD_DIR=str(root / "uploads"))
        if reminder_code:
            env["BI_BMT_DEPOSIT_TEST_DATABASE"] = holder.database
        server = spawn([sys.executable, "-B", "-m", "scripts.run_dashboard", "--port", str(port)], env=env)
        try:
            wait_http(url + "/_stcore/health", server)
            browser = spawn([
                "C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new",
                f"--remote-debugging-port={chrome_port}", f"--user-data-dir={root / 'chrome'}",
                "--no-first-run", "--disable-background-networking", "about:blank",
            ])
            try:
                ws_url = json.loads(wait_http(f"http://127.0.0.1:{chrome_port}/json/version", browser))["webSocketDebuggerUrl"]
                asyncio.run(check(ws_url, url, users, workbook, admin_only="--admin-only" in sys.argv[1:],
                                  reminder_code=reminder_code, replace_publication=replace_publication if INDICATORS else None))
                browser.wait(timeout=10)
            finally:
                stop(browser)
        finally:
            stop(server)
    print("Owned processes stopped and synthetic accounts disabled.")


if __name__ == "__main__":
    main()
