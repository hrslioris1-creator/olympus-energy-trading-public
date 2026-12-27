from playwright.sync_api import sync_playwright
from pathlib import Path
import datetime, openpyxl, sys, os, tempfile

tmp = tempfile.TemporaryDirectory()
path = Path(tmp.name) / "prices.xlsx"


def workbook():
    w = openpyxl.Workbook()
    s = w.active
    s.append(["Ημερομηνία", "Τιμή"])
    for i in [0, 1, 3]:
        s.append([datetime.datetime(2026, 12, 24, i), -10 + i])
    s = w.create_sheet("Sheet2")
    s.append(["Date", "Hour", "Price"])
    for i in range(24):
        s.append([datetime.date(2026, 12, 23), i, 25 + i])
    w.save(str(path))


workbook()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
    for width in [360, 1280]:
        t = b.new_page(viewport=dict(width=width, height=820))
        t.set_default_timeout(3200)
        errors = []
        sent = []
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.on("request", lambda r: sent.append(r.url))
        t.goto(
            Path(sys.argv[1] if len(sys.argv) > 1 else "demo/index.html")
            .resolve()
            .as_uri()
        )
        q = t.locator
        q("h1").first.wait_for(state="attached")
        t.wait_for_function('document.querySelector("#launch").onclick!==null')
        latest = q("#day").input_value()
        q("#launch").click()
        q("#inputFile").set_input_files(str(path))
        q("#preview").filter(has_text="3 records").wait_for()
        q("#analyse").click()

        assert "1 missing hours" in q("#metrics").inner_text()
        assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")
        q("#sheet").select_option("1")
        q("#preview").filter(has_text="24 records").wait_for()
        q("#analyse").click()
        assert "24 unique hours" in q("#message").inner_text()
        with t.expect_download() as e:
            q("#exportRange").click()
        csv = e.value.path().read_text().splitlines()
        assert len(csv) == 25
        x = csv[1].split(",")
        if x[3]:
            assert abs(float(x[2]) - float(x[3]) - float(x[4])) < 0.0001

        def upload(content):
            q("#inputFile").set_input_files(
                dict(name="test.csv", mimeType="text/csv", buffer=content.encode())
            )
            q("#preview").filter(has_text="records").wait_for()
            q("#analyse").click()
            return q("#message").inner_text()

        assert "Duplicate" in upload(
            "UTC,Price\n2026-01-02 00:00,1\n2026-01-02 00:00,2"
        )
        assert "invalid price" in upload("UTC,Price\n2026-01-02 00:00,")
        assert "non-hourly" in upload("UTC,Price\n2026-01-02 00:15,10")
        q("#zone").select_option("Europe/Athens")
        assert "Ambiguous" in upload("Date,Price\n2026-10-25 03:00,1")
        assert "2026-01-01" in upload(
            'Ημερομηνία;Τιμή\n02/01/2026 01:00;"-1,15"\n02/01/2026 02:00;4,2'
        )
        q("#to").fill("2026-01-01")
        assert "1\nhourly prices" in q("#metrics").inner_text()
        assert "2 unique" in upload(
            "UTC,Price\n2026-10-25T03:00+03:00,0\n2026-10-25T03:00+02:00,12"
        )
        assert "1 unique" in upload("UTC,Price\n1990-01-01T00:00Z,50")
        assert "No overlap" in q("#metrics").inner_text()
        q("#mode").select_option("custom")
        q("#analyse").click()
        assert "benchmark" not in q("#metrics").inner_text().lower()
        q("#resetFile").click()
        assert q("#day").input_value() == latest
        assert q("#g0 path").count() > 0
        assert not errors, errors
        assert len(sent) == 1, sent
        print("All checks passed", width)
