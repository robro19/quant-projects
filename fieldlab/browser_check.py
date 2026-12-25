"""Optional Chromium acceptance test. Run after generating the default report."""

import json
import os
from pathlib import Path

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
        if i == 3:
            assert page.locator("#chart tr").count() == 8
            assert page.locator("#detail tr").count() == 3
        else:
            assert page.locator("#chart svg").count() == 1
            page.locator("#play").click()
            page.wait_for_function("Number(document.querySelector('input').value)>0")
            page.locator("#play").click()
            page.locator("input").press("End")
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
