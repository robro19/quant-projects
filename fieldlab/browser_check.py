"""Optional Chromium acceptance test. Run after generating the default report."""

import csv
import json
import os
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 840})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(Path(__file__).with_name("report.html").as_uri())
    page.set_default_timeout(4000)
    for i in range(5):
        page.locator("nav button").nth(i).click()
        assert page.locator(".metrics b").count() == 4
        page.locator("#live summary").click()
        n = [7, 1, 24, 24, 1][i]
        assert page.locator("#live tbody tr").count() == n
        assert len(page.locator("#live footer strong").inner_text().split(" · ")[1]) > 5
        assert (
            "Historical coverage" in page.locator("#live .review").inner_text()
            if i != 3
            else "holdings" in page.locator("#live .review").inner_text()
        )
        if i in (0, 2):
            sel = page.get_by_label("Diagnostic ticker")
            sel.select_option(index=1)
            assert sel.input_value() in page.locator("#live .review").inner_text()
        if width < 650:
            page.get_by_label("Forecast model").select_option("0")
            assert page.locator("#live th:visible").count() == 3
        with page.expect_download() as output:
            page.locator("#live button").click()
        with output.value.path().open() as f:
            records = list(csv.DictReader(f))
            assert len(records) == n and all(not r["actual"] for r in records)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator("#live summary").click()
        if i == 3:
            assert page.locator("#chart tr").count() == 8
            assert page.locator("#detail tr").count() == 3
        else:
            assert page.locator("#chart svg").count() == 1
            page.locator("#play").click()
            page.wait_for_function(
                "Number(document.querySelector('#controls input').value)>0"
            )
            page.locator("#play").click()
            page.locator("#controls input").press("End")
        if i == 1:
            page.wait_for_function("document.querySelector('img').naturalWidth===380")
            page.get_by_text("Cutoff 150").click()
            assert "23.5" in page.locator("#widths").inner_text()
        if i == 4:
            page.locator("#next").click()
            assert "17 vol" in page.locator("#skew").inner_text()
        with page.expect_download() as download:
            page.locator("#save").click()
        exported = json.loads(download.value.path().read_text())
        assert exported["results"]
        check = exported["results"]["transfer"]
        page.locator("#jump").click()
        fresh = exported["results"]["challenge"]
        assert page.locator("#transfer h2").inner_text() == fresh["title"]
        assert page.locator("#trace polyline").count() == 2
        assert fresh["series"][-1][0] in page.locator("#trace output").inner_text()
        page.get_by_label("Plotted model").select_option("0")
        page.get_by_label("Historical observation").press("Home")
        assert fresh["series"][0][0] in page.locator("#trace output").inner_text()
        assert fresh["models"][0] in page.locator("#trace output").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if len(fresh["by_year"]) > 1:
            first = min(fresh["by_year"])
            page.get_by_label("Score period").select_option(first)
            assert page.locator("#trace output strong").inner_text().startswith(first)
        if i == 0:
            for j, key in enumerate(["eps", "margin"], 1):
                page.locator("#experiments button").nth(j).click()
                study = exported["results"]["gary"][key]
                assert page.locator("#transfer h2").inner_text() == study["title"]
                assert study["line"] in page.locator("#trace").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if i == 0:
            gc = exported["results"]["granite"]
            page.locator("#experiments button").filter(has_text="Granite City").click()
            assert page.locator("#sceneDay").inner_text() == gc["series"][-1]["day"]
            page.get_by_label("Scene date").press("Home")
            assert page.locator("#sceneDay").inner_text() == gc["series"][0]["day"]
            page.locator("#cells").uncheck()
            page.get_by_label("Later image").click()
            assert page.locator("#sceneDay").inner_text() == gc["series"][1]["day"]
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            with page.expect_download() as file:
                page.click("#millExport")
            assert json.loads(file.value.path().read_text()) == gc
            extra = exported["results"]["revisit"]
            page.get_by_role("button", name="Additional overpasses").click()
            assert page.locator("#sceneDay").inner_text() == extra["series"][-1]["day"]
            page.click("#nextMiss")
            assert "Missed" in page.locator("#phase").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            with page.expect_download() as file:
                page.click("#millExport")
            assert json.loads(file.value.path().read_text()) == extra
            zug = exported["results"]["zug"]
            page.get_by_role("button", name="Zug Island transfer").click()
            assert "Michigan" in page.locator("#transfer h2").inner_text()
            page.get_by_label("Scene date").press("Home")
            assert page.locator("#sceneDay").inner_text() == zug["series"][0]["day"]
            assert "Heat contrast" in page.locator("#pixelInfo").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            with page.expect_download() as file:
                page.click("#millExport")
            assert json.loads(file.value.path().read_text()) == zug
            page.get_by_role("button", name="Michigan calibration").click()
            assert "Local signal" in page.locator("#pixelInfo").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            with page.expect_download() as file:
                page.click("#millExport")
            assert json.loads(file.value.path().read_text()) == exported["results"]["calibrated"]
            for sample in exported["results"]["wales"]:
                page.get_by_role("button", name=sample["title"]).click()
                page.click("#closure")
                assert page.locator("#sceneDay").inner_text()==next(r["day"] for r in sample["series"] if not r["active"])
                assert page.locator("#heatHistory circle").count()==sample["n"]
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                with page.expect_download() as file:
                    page.click("#millExport")
                assert json.loads(file.value.path().read_text())==sample
        for study in exported["results"]["external"]:
            page.locator("#experiments button").filter(has_text=study["title"]).click()
            assert page.locator("#transfer h2").inner_text() == study["title"]
            page.get_by_label("Historical observation").press("Home")
            assert study["series"][0][0] in page.locator("#trace output").inner_text()
            if len(study["by_year"]) > 1:
                page.get_by_label("Score period").select_option(max(study["by_year"]))
            else:
                assert page.get_by_label("Score period").is_hidden()
            if "early" in study or "exposure" in study:
                assert page.locator("#trace > .thermal b").count() == 3
                if "exposure" in study:
                    assert page.locator("#trace section .thermal b").count() == 3
                    assert "Drawdown" in page.locator("#trace section .thermal").text_content()
                page.get_by_label("Plotted model").select_option("2")
                assert "NaN" not in page.locator("#trace").inner_text()
            if "pending" in study:
                assert "2026-12-27" in page.locator("#transfer .estimate").inner_text()
            if "thermal" in study:
                assert page.locator("#trace .thermal b").count() == 3
                assert "Faircrest" in page.locator("#trace").text_content()
                page.locator("#trace details summary").click()
                assert "30 days" in page.locator("#trace details").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator("#experiments button").last.click()
        assert page.locator("#trace").count() == 0
        period = page.get_by_label("Score period")
        reference = page.get_by_label("Reference model")
        assert page.locator("#annual rect").count() == len(check["by_year"])
        for year, scores in check["by_year"].items():
            period.select_option(year)
            display = page.locator("#period-scores b").all_text_contents()
            assert np.allclose(list(map(float, display)), scores, atol=0.00501)
        reference.select_option("0")
        assert "95%" in page.locator("#confidence").inner_text()
        period.select_option("")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        repeats = exported["results"]["replications"]
        assert len(repeats) == [1, 3, 1, 1, 1][i]
        for n, repeat in enumerate(repeats.values()):
            panel = page.locator("#replication section").nth(n)
            assert panel.locator(".scoreboard b").count() == 3
            panel.locator(".comparison select").select_option("0")
            assert repeat["models"][2] in panel.locator(".comparison p").inner_text()
            assert panel.locator("h2").inner_text() == repeat["title"]
            panel.locator("summary").click()
            panel.locator(".ledger tbody tr").last.wait_for()
            assert panel.locator(".ledger tbody tr").count() > 0
            panel.locator("summary").click()
        checks = exported["results"]["audit"]
        assert len(checks) == [1, 3, 3, 1, 1][i]
        for key, expected in checks.items():
            page.get_by_label("Test target").select_option(key)
            assert (
                page.locator(".picked td").first.inner_text()
                == expected["models"][expected["chosen"]]
            )
            assert page.locator(".auditgrid tr").count() == len(expected["models"]) + 1
            assert page.locator(".picked td").last.inner_text() == format(
                expected["scores"][expected["chosen"]], ".2f"
            )
            page.locator("#validation summary").click()
            table = page.locator("#validation .ledger tbody tr")
            table.first.wait_for()
            if key in ("stock", "stock_size", "sector"):
                page.locator('#validation select[aria-label="Company"]').select_option(
                    index=1
                )
            assert table.count() == expected["dates"]
            assert table.first.locator("td").first.inner_text() == expected["end"]
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert "NaN" not in page.locator("main").inner_text()
    assert not errors, errors
    page.close()
    print("Five tabs verified at", width)


if __name__ == "__main__":
    with sync_playwright() as automation:
        browser = automation.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        for width in (1280, 390):
            check(browser, width)
        browser.close()
