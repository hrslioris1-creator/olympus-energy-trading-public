"""Integration tests with synthetic fixtures and an optional local Ember file."""

import os, sys, tempfile, json
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpyxl import Workbook
from datetime import datetime


def csv(name, rows, header="UTC,Price_EUR_MWh"):
    return dict(
        name=name + ".csv", mimeType="text/csv", buffer=(header + "\n" + rows).encode()
    )


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    path = Path(tmp) / "Italy.xlsx"
    wb = Workbook()
    wb.active.append(["Year", "Generation"])
    wb.active.append([2025, 99])
    sh = wb.create_sheet("prices")
    sh.append(["UTC", "Price_EUR_kWh"])
    sh.append([datetime(2025, 1, 1), 0.01])
    sh.append([datetime(2025, 1, 1, 0, 15), 0.02])
    wb.save(path)
    for width in (360, 1280):
        b = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"]
        )
        t = b.new_page(viewport=dict(width=width, height=820))
        t.set_default_timeout(5000)
        errors = []
        sent = []
        t.on("pageerror", lambda e: (errors.append(str(e)), print(e)))
        t.on("request", lambda r: sent.append(r.url))
        t.goto(Path("demo/index.html").resolve().as_uri())
        t.wait_for_function('document.querySelector("#phaseBtn").onclick!==null')
        q = t.locator
        q("#phaseBtn").click()

        def load(files):
            q("#batch").set_input_files(files)
            t.wait_for_function('!document.querySelector("#applyA").disabled')

        def apply():
            q("#applyA").click()
            print(q("#statusA").inner_text(), flush=True)
            return q("#phase").inner_text()

        def fit():
            assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")

        load(csv("Ember_Greece", "2025,15", "Year,Generation TWh"))
        assert "μηνιαία" in q("#maps").inner_text()
        assert not q("#resultsA").is_visible()
        gr = csv(
            "GR",
            "2025-01-01T00:00Z,-2\n2025-01-01T00:15Z,4\n2025-01-01T00:45Z,10\n2025-01-01T00:45Z,10\n2025-01-01T01:00Z,bad",
        )
        load(gr)
        text = apply()
        assert (
            "3 αποδεκτές · 2 απορριφθείσες" in text
            and "1 κενά" in text
            and "1 αρνητικές" in text
            and "Δεν υπάρχει δεύτερη" in text
        ), text[-900:]
        fit()
        with t.expect_download() as ev:
            q("#archiveA").click()
        saved = Path(tmp) / "test.json"
        ev.value.save_as(saved)
        assert len(json.loads(saved.read_text())["points"]) == 3
        load(
            [
                gr,
                dict(
                    name=path.name,
                    mimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    buffer=path.read_bytes(),
                ),
            ]
        )
        q("#maps article").last.locator("select").first.select_option("1")
        q("#maps article").last.get_by_text("2 εγγραφές", exact=False).wait_for()
        text = apply()
        assert "2/3" in text and "-14 " in text, text[-900:]
        q("#viewA").select_option("Hybrid")
        assert "αποκλείστηκε" in q("#reportA").inner_text()
        q("#seriesA").select_option(index=1)
        assert "Italy · 15 " in q("#reportA").inner_text()
        load(csv("Greece", "2025-01-01T00:00Z,6\n2025-01-01T00:15Z,4"))
        assert "1 αναθεωρήσεις" in apply()
        q("#restoreA").set_input_files(saved)
        q("#statusA").filter(has_text="3 αποδεκτές").wait_for()
        load(
            csv(
                "Greece",
                "2026-10-25 03:00,10\n2026-10-25T03:00+03:00,0\n2026-10-25T03:00+02:00,12\n2026-03-29 03:00,1",
                "Date,Price_EUR_MWh",
            )
        )
        assert "2 αποδεκτές · 2 απορριφθείσες" in apply()
        load(csv("test", "2025-01-01T00:00Z,4", "UTC,Price_USD_MWh"))
        q("#maps select").nth(3).select_option("Greece")
        assert "4 USD/MWh" in apply()
        if len(sys.argv) > 1:
            load(sys.argv[1])
            text = apply()
            assert "8760 αποδεκτές · 0 απορριφθείσες" in text and "0 κενά" in text
            print(q("#reportA").inner_text()[:180])
            fit()
            q("#viewA").select_option("Hybrid")
            assert "Greece · Demo" in q("#reportA").inner_text()
            q("#periodA").select_option("2025-01-01")
            assert "24 παρατηρήσεις" in q("#reportA").inner_text()
        q("#clearA").click()
        assert not q("#resultsA").is_visible() and not errors and len(sent) == 1, (
            errors,
            sent,
        )
        b.close()
        print("PASS", width)
