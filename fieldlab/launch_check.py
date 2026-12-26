"""Verify the README entry points offline or against a published snapshot."""

import argparse
import os
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
TABS = ["factory", "oil", "paths", "clusters", "btc"]


def stress_check(page, route, title):
    """Compare JS jumps with independent calculations on saved chart data."""
    source = (
        "basis.json"
        if route in ("history", "expanding", "four-week")
        else "furnace.json"
    )
    studies = json.loads((ROOT / source).read_text())
    if isinstance(studies, dict):
        studies = [s for k in ("clusters", "paths", "btc") for s in studies[k]]
    study = next(s for s in studies if s["title"] == title)
    rows = study["series"]
    choices = page.get_by_label("Plotted model")
    period = page.get_by_label("Score period")
    for year, k in [("", 1), (rows[0][0][:4], 2)]:
        choices.select_option(index=k)
        period.select_option(value=year)
        high = 100
        risks = []
        for row in rows:
            v = row[k + 2]
            high = max(high, v)
            if not row[0].startswith(year):
                continue
            if route == "rebalance":
                risk = 1 - v / high
            elif route == "intervals":
                risk = 90 - v
            else:
                risk = abs(v - row[1])
            risks.append((row[0], risk))
        expected = max(risks, key=lambda pair: pair[1])[0]
        page.click("#extreme")
        expect(page.locator("#trace output strong")).to_have_text(expected)
    period.select_option(value="")


def check(browser, base, images):
    errors = []
    page = browser.new_page(
        viewport={"width": 1200, "height": 795}, offline=base.startswith("file:")
    )
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(10000)
    for name in ["report", "desk"]:
        url = f"{base}/{name}.html"
        for i, tab in enumerate(TABS):
            if i:
                page.goto("about:blank")
            response = page.goto(url + "#" + tab, timeout=60000)
            if response:
                assert response.ok, response.status
            expect(page.locator("nav button").nth(i)).to_have_attribute(
                "aria-pressed", "true"
            )
            if name == "report":
                expect(page.locator(".metrics b")).to_have_count(4)
                print(
                    tab,
                    page.locator(".metrics").inner_text().replace("\n", " "),
                    flush=True,
                )
                if images:
                    page.evaluate("document.fonts.ready")
                    bottom = page.locator("#note").evaluate(
                        "e => e.getBoundingClientRect().bottom"
                    )
                    page.screenshot(
                        path=str(images / (tab + ".png")),
                        full_page=True,
                        clip={
                            "x": 0,
                            "y": 0,
                            "width": 1200,
                            "height": int(bottom) + 12,
                        },
                    )
                page.click("#jump")
                assert page.evaluate("location.hash") == "#" + tab
                with page.expect_download() as download:
                    page.click("#save")
                assert download.value.path().stat().st_size > 100
            else:
                page.click("#prev")
                page.click("#outcome button")
                expect(page.locator("#outcome")).not_to_contain_text("No outcome")
        page.locator("nav button").nth(1).click()
        expect(page.locator("nav button").nth(1)).to_have_attribute(
            "aria-pressed", "true"
        )
        page.go_back()
        expect(page.locator("nav button").nth(4)).to_have_attribute(
            "aria-pressed", "true"
        )
    page.goto(base + "/report.html#port-talbot", timeout=60000)
    expect(page.locator("#sceneDay")).to_have_text("2024-10-17")
    if images:
        page.locator("#transfer").screenshot(path=str(images / "port-talbot.png"))
    page.get_by_label("Later image").click()
    expect(page.locator("#sceneDay")).to_have_text("2024-11-26")
    for route, title in [
        ("history", "Cushing 4-week history"),
        ("expanding", "Cushing 4-week expanding"),
        ("ashland", "2016-02-05"),
        ("redcar", "2016-01-29"),
        ("four-week", "Cushing 4-week spread"),
        ("cushing", "Cushing tail sensitivity"),
        ("intervals", "North America intervals"),
        ("rebalance", "North America rebalancing"),
        ("calendar", "Binance TRY calendar"),
    ]:
        page.goto("about:blank")
        page.goto(base + "/report.html#" + route, timeout=60000)
        expect(
            page.locator(
                "#sceneDay" if route in ("redcar", "ashland") else "#transfer h2"
            )
        ).to_have_text(title)
        if route == "ashland":
            expect(page.locator("#localScore")).to_contain_text(
                "15/15 operating and 19/28 idle"
            )
            page.locator("#contrast").press("End")
            expect(page.locator("#level")).to_contain_text("100%")
            page.click("#localReset")
            expect(page.locator("#level")).to_contain_text("50%")
        if route == "four-week":
            expect(page.locator("#transfer tbody tr")).to_have_count(3)
        if images and route in ("redcar", "four-week", "ashland"):
            page.locator("#transfer").screenshot(path=str(images / (route + ".png")))
        if route in (
            "intervals",
            "rebalance",
            "calendar",
            "four-week",
            "expanding",
            "history",
        ):
            stress_check(page, route, title)
    assert not errors, errors
    print("All 20 launch links and back navigation passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=ROOT.as_uri())
    parser.add_argument("--images", type=Path)
    args = parser.parse_args()
    if args.images:
        args.images.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        check(b, args.base.rstrip("/"), args.images)
        b.close()
