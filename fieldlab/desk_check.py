"""Exercise the standalone file with networking disabled."""

import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(page, width):
    page.goto(Path("desk.html").resolve().as_uri())
    page.set_default_timeout(7000)

    def save(selector="#save"):
        with page.expect_download() as event:
            page.click(selector)
        raw = event.value.path().read_text()
        return json.loads(raw) if selector == "#save" else raw

    def upload(text, ok):
        page.locator("#upload").set_input_files(
            {"name": "check.csv", "mimeType": "text/csv", "buffer": text.encode()}
        )
        expect(page.locator("#status")).to_contain_text("updated" if ok else "kept")

    for i in range(5):
        page.locator("nav button").nth(i).click()
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        expect(page.locator("#next")).to_be_disabled()
        expect(page.locator("#outcome")).to_contain_text("No outcome")
        if width == 1280 and i == 2 and os.getenv("DESK_PREVIEW"):
            page.evaluate("scrollTo(0,0)")
            page.screenshot(path="desk.png")
        if i in [0, 2]:
            page.select_option("#ticker", index=1)
        page.select_option("#method", index=0)
        page.select_option("#method", index=2)
        if i in (1, 2, 3, 4):
            label = {
                1: "Clipped ridge",
                2: "50/50 range",
                3: "Gradual",
                4: "Split weekend",
            }[i]
            page.select_option("#method", label=label)
            assert save()["selected"] == label
            assert "NaN" not in page.locator("body").inner_text()
        if i == 3:
            page.select_option("#fee", "50")
            assert save()["cost_bps"] == 50
            page.select_option("#fee", "10")
        page.locator("#time").press("Home")
        expect(page.locator("#prev")).to_be_disabled()
        page.click("#resetTime")
        page.click("#prev")
        before = save()
        assert "observed" not in before and not {"net", "filed", "y"}.intersection(
            before["point"]
        )
        page.click("#outcome button")
        assert save()["observed"] is not None
        page.click("#load")
        if width == 1280:
            sample = save("#sample").splitlines()
            upload("\n".join([*sample, sample[-1]]), False)
            assert save()["point"] == before["point"]
            cut = before["point"]["cut"]
            short = [sample[0]] + [
                line
                for line in sample[1:]
                if line.split(",")[2 if i == 0 else 0] <= cut
            ]
            upload("\n".join(short), True)
            after = save()
            assert after["input"] == "local" and after["point"]["cut"] == cut
            for field in ("p", "w", "turnover", "level", "bands"):
                assert after["point"].get(field) == before["point"].get(field), (
                    i,
                    field,
                )
            page.click("#reset")
            assert save()["input"] == "bundled"
        if i == 3:
            page.click("#sectors", timeout=30000)
            expect(page.locator("#method")).to_have_value(
                "Sector limits", timeout=30000
            )
            fixed = save()
            assert len(fixed["symbols"]) == 40 and len(set(fixed["sectors"])) == 5
            for group in set(fixed["sectors"]):
                assert (
                    abs(
                        sum(
                            w
                            for w, g in zip(
                                fixed["point"]["w"][3], fixed["sectors"], strict=True
                            )
                            if g == group
                        )
                        - 0.2
                    )
                    < 1e-8
                )
            assert max(fixed["point"]["w"][3]) < 0.037501
            page.click("#holdings summary")
            assert page.locator("#sectorTotals tbody tr").count() == 5
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            sample = save("#sample")
            assert sample.startswith("month,symbol,return_pct,vol_pct,sector")
            upload(sample.replace(",Chips", ",Other", 1), False)
            assert save()["point"] == fixed["point"]
            page.click("#reset")
        page.click("#load")
        print(width, before["project"], "passed")


if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        errors = []
        for width in (1280, 390):
            page = b.new_page(viewport={"width": width, "height": 900}, offline=True)
            page.on("pageerror", lambda e: errors.append(str(e)))
            check(page, width)
            page.close()
        b.close()
        assert not errors, errors
