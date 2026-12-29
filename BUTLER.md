# Can a steel mill’s nighttime heat help predict earnings?

**Steel Dynamics (NASDAQ STLD) · Butler, Indiana · 2016–2025**

## Abstract

Adding satellite heat measurements from the Butler mill gave little evidence of better company-level earnings forecasts. Across 26 walk-forward estimates, the thermal model missed quarterly diluted earnings per share (EPS) by **$0.680 on average**. Repeating the previous quarter’s EPS missed by $0.683. A model using only the historical average change in EPS did slightly better at $0.679. Heat reduced the error in exactly half the comparisons with the previous quarter. The small sample and retrospective satellite archive limit what we can infer about real-time performance.

![Reported EPS and two forecasts by quarter](forecasts.png)

## How accurate was the model?

Each forecast uses earlier earnings releases for training. The table compares the same 26 quarters from 2019 Q2 through 2025 Q4, with a gap in 2022 Q4. Errors are in dollars per diluted share. Lower values are better for both mean absolute error (MAE) and root mean squared error (RMSE). RMSE gives larger misses more weight.

| Forecast | MAE | RMSE | Within $0.50 | Correct direction |
|---|---:|---:|---:|---:|
| Previous EPS | $0.6827 | **$0.8165** | 9/26 | No change predicted |
| Previous EPS + average historical change | **$0.6794** | $0.8294 | 12/26 | 15/26 (57.7%) |
| Previous EPS + change estimated from heat | $0.6804 | $0.8348 | 12/26 | 14/26 (53.8%) |

The thermal model predicted an increase in **25 of 26 quarters**. Earnings actually rose 15 times. Simply predicting an increase every time would have beaten its directional score. The only predicted decline came in 2025 Q3, when EPS rose from $2.01 to $2.74.

![Quarterly reduction in absolute error relative to previous EPS](errors.png)

The largest improvement and the largest deterioration came in consecutive quarters. In 2022 Q2, the model reduced absolute error by $0.307. In Q3, it increased error by $0.308 as earnings fell. The apparent 0.33% reduction in MAE versus repeating EPS is small enough that removing the best quarter reverses the ranking. The comparison with average historical change is especially informative because both models allow for a trend, while only one uses heat.

[Quarterly forecasts](backtest.csv) · [All scores](scores.csv) · [Company releases and EPS](earnings.csv)

## From satellite observations to a quarterly measure

![Quarterly nighttime surface temperature contrast at Butler](heat.png)

The ten complete calendar years contain 460 scheduled eight-day windows. The [ORNL catalog](https://modis.ornl.gov/rst/api/v1/MOD11A2/dates?latitude=41.37064&longitude=-84.917454) lists 459. The window beginning October 16, 2022 coincided with [Terra’s science outage](https://modis.gsfc.nasa.gov/sci_team/meetings/202305/presentations/cal/01_Schwenger_MODISVIIRSInstOps.pdf#page=4). Of 400 intended feature windows, 330 passed the quality checks. Two quarters fell short of the six usable windows required by the pilot. Both 2018 Q1 and 2022 Q4 had five, and 2022 Q4 also lacked one scheduled record. The first 12 of the remaining 38 quarters formed the initial training sample.

The [Butler plant coordinates](https://www.gem.wiki/Steel_Dynamics_Butler_plant) are 41.37064° N, 84.917454° W. We request a 9 × 9 grid around that point from the [ORNL DAAC subset service](https://modis.ornl.gov/rst/api/v1/). Terra MODIS [MOD11A2](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2) provides eight-day land surface temperatures at roughly one kilometre resolution. A pixel includes roofs, roads and surrounding ground. Furnace temperature and tonnes produced remain unobserved.

1. For each nighttime grid, discard raw values below 7500. Retain mandatory quality codes 0 or 1 and estimated error classes 0 or 1 (up to 2 K). Composite quality summarizes the contributing days. Individual nights can still be poor.
2. Subtract the median of the outer two rings from the center pixel, leaving a two-pixel buffer. Require a valid center and at least 28 of 56 controls. Multiply the raw difference by 0.02 to obtain degrees Celsius.
3. Take the first ten complete eight-day windows starting within each quarter. Require all ten records and at least six valid contrasts. Missing temperatures stay blank. The quarterly feature is the median valid contrast.

The buffer reduces spillover from nearby industrial land. It also introduces a potential bias if the outer area is predominantly farmland. A persistent urban heat difference could survive this adjustment even during a shutdown.

[Coverage by quarter](coverage.csv) · [Within-quarter observations](heat.csv) · [Quarterly features](quarterly.csv) · [Cached satellite grids](raw/)

## Forecast design and timing

We retain the pilot specification. On the 28th of the quarter’s final month, take the most recent prior-quarter diluted EPS and estimate the following relation by ordinary least squares.

    EPS(t) − EPS(t−1) = α + β × thermal contrast(t) + error(t)

The predicted change is added to previous EPS. Each quarter we refit using all eligible earlier quarters whose earnings were public by the cutoff. The average-change benchmark uses the same training observations with the heat term removed. The starting value comes from 2015 Q4. Each row of the earnings file links to the original company release, using the consolidated diluted EPS line including losses. Forecasts are rounded to four decimals before scoring.

**Could these estimates have been made in real time?** Some older satellite grids were reprocessed years after observation. The main test uses historical observation dates, so it cannot establish what an investor could have downloaded then. A second test keeps only dates when the archived grids for the forecast and its entire training set had processing dates on or before the cutoff.

| Processing-date check | Quarters | MAE | RMSE |
|---|---:|---:|---:|
| Previous EPS | 10 | $0.7790 | $0.8941 |
| Average change | 10 | $0.7605 | $0.9260 |
| Thermal model | 10 | $0.7876 | $0.9376 |

Here the thermal model has the highest error by both measures. Processing dates cannot confirm the time of public release. This small subset is a sensitivity check, and the original pilot already examined two winters in the broader sample. A prospective test would need timestamped snapshots.

## Discussion

A mill can run hot while its owner earns less. Higher throughput may raise both surface temperature and shipments, yet a narrowing spread between steel prices and scrap costs can erase the gain in profit. Steel Dynamics also earns income from fabrication and recycling, as its [first-quarter 2024 discussion](https://ir.steeldynamics.com/steel-dynamics-reports-first-quarter-2024-results/) illustrates. Snow cover and different clear nights across pixels further complicate the thermal comparison.

The next useful test would compare heat with plant-level output or documented shutdowns. That would help distinguish a weak measure of production from a weak connection between local production and consolidated profit. With one site and 26 sequential forecast errors, the present findings do not establish a repeatable advantage.

## Reproduction

The cached study runs offline with Python 3.10 or later. The archive test checks the fixed 2016–2025 sample, both satellite bands, the known outage and the earnings calendar.

```sh
python3 -m unittest -v
python3 study.py
python3 evaluate.py
```

To regenerate the three figures, install the plotting dependency in a virtual environment with Python 3.14.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python figures.py
```

To restore missing satellite cache files, run `python3 fetch.py 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025` with curl installed. Existing files are skipped. ORNL requests can time out, so restart the command if interrupted. A later data revision may change the results.
