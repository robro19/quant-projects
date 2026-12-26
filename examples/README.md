# Field Lab examples

[Back to the project list](../README.md) · [Open the forecast desk](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/desk.html#btc)

Select an image or heading to run that example in your browser. If prompted, select **Open the page**. GitHack serves the [same version](https://github.com/robro19/quant-projects/tree/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab) used to capture these screenshots.

## [Factory heat and earnings](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#factory)

The Burns Harbor study compares seven held-out earnings reports with estimates from satellite heat measurements. The sample is too small to establish a reliable earnings advantage.

[![Factory heat and earnings dashboard](./factory.png)](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#factory)

## [Port Talbot shutdown](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#port-talbot)

On October 17, 2024 the single-image detector flagged cooling. The two-reading rule still showed operating. Select the right arrow to see the second observation confirm the change on November 26.

[![Port Talbot shutdown dashboard](./port-talbot.png)](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#port-talbot)

## [Oil storage](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#oil)

The brightness cutoff changes the measured shadow widths. The separate monthly price test uses inventory data from the EIA. Two photographed roofs cannot establish national inventories.

[![Oil storage dashboard](./oil.png)](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#oil)

## [Stock paths](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#paths)

The default run simulates 100,000 paths using historical MSFT calibration. The 4.96% loss frequency describes this simulation only.

[![Stock paths dashboard](./paths.png)](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#paths)

## [Equity clusters](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#clusters)

In the 61-month holdout, annualized volatility was 20.58% for the clustered portfolio and 19.70% for equal weighting. Clustering offered no risk reduction here.

[![Equity clusters dashboard](./clusters.png)](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#clusters)

## [Bitcoin options](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#btc)

The August 2024 replay puts hourly BTC perpetual closes alongside implied and realized volatility. The two volatility series use different horizons.

[![Bitcoin options dashboard](./btc.png)](https://rawcdn.githack.com/robro19/quant-projects/4f6ea8e3b8321d84f35db908bb8e31492692e12f/fieldlab/report.html#btc)

## Reproduce the examples

From the repository root, with Python, Playwright and Chromium installed, run `python fieldlab/launch_check.py --images examples`. Omit `--images examples` to test the links without replacing the screenshots. The test opens each standalone report and forecast tool, exercises the controls and verifies back navigation.
