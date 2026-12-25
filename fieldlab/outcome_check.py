"""Cross-check browser imports against Python. Fixtures never enter the report."""

import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from check_release import equivalent
from settle import score

ROOT = Path(__file__).resolve().parent


def fixture(folder, book):
    for j, s in enumerate(book["paths"]["values"]):
        (folder / (s + ".csv")).write_text(
            f"timestamp,adjusted_close\n2026-12-31,100\n2027-01-29,{90 + j}\n"
        )
    coin = folder / "CBBTCUSD"
    coin.write_text(
        "observation_date,CBBTCUSD\n"
        + "\n".join(
            f"{date(2026, 12, 27) + timedelta(days=i)},{120 + i}" for i in range(8)
        )
    )
    (folder / "DCOILBRENTEU").write_text(
        "observation_date,DCOILBRENTEU\n"
        + "\n".join(f"2026-12-{d},{60 + d}" for d in [24, 29, 30, 31])
    )
    rows = [
        {
            "form": "10-Q",
            "start": "2027-01-01",
            "end": "2027-03-31",
            "filed": "2027-04-29",
            "val": 1.84,
            "accn": "test",
        }
    ]
    (folder / "0001675149").write_text(
        json.dumps(
            {
                "cik": 1675149,
                "facts": {
                    "us-gaap": {
                        "EarningsPerShareDiluted": {"units": {"USD/shares": rows}}
                    }
                },
            }
        )
    )


def check(browser, folder):
    book = json.loads((ROOT / "forecasts.json").read_text())
    fixture(folder, book)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e))
    page.clock.set_fixed_time(datetime(2026, 12, 25, 12, tzinfo=timezone.utc))
    page.goto((ROOT / "report.html").as_uri())
    page.locator("#outcomes summary").click()
    picker = page.locator("#files")

    def send(files):
        picker.set_input_files(files)
        page.wait_for_function(
            "document.querySelector('#files').value==='' && !document.querySelector('#files').disabled"
        )
        return page.locator("#message").inner_text()

    assert "0 of 1" in send([folder / "AMD.csv"])
    page.clock.set_fixed_time(datetime(2027, 5, 1, 12, tzinfo=timezone.utc))
    bad = folder / "bad.csv"
    bad.write_text("timestamp,adjusted_close\n2026-12-31,20\n")
    assert "No changes" in send([folder / "AMD.csv", bad])
    assert "0/24" in page.locator("#counts").inner_text()
    bad.unlink()
    assert "1 of 1" in send([folder / "AMD.csv"])
    assert "1/24" in page.locator("#counts").inner_text()
    assert "27 of 27" in send(sorted(folder.iterdir()))
    expected = score(book, folder, date(2027, 5, 1))
    for i, k in enumerate(["factory", "oil", "paths", "clusters", "btc"]):
        page.locator("nav button").nth(i).click()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        with page.expect_download() as download:
            page.locator("#save").click()
        received = json.loads(download.value.path().read_text())["results"][
            "settlement"
        ]
        assert received.pop("source") == "Local files"
        equivalent(expected[k], received)
    page.locator("#resetScores").click()
    assert "0/24" in page.locator("#counts").inner_text()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        check(browser, Path(temp))
        browser.close()
        print("Browser and Python scores agree on all five studies")
