# Can a steel mill’s nighttime heat help predict earnings?

**A pilot study of Steel Dynamics (NASDAQ STLD) and its Butler, Indiana mill**

## Abstract

A mill can run hot while its owner earns less. Higher throughput may raise both surface temperature and shipments, yet a narrowing spread between steel prices and scrap costs can erase the gain in profit. This study asks whether satellite observations at one mill improve a simple estimate of quarterly diluted earnings per share (EPS). In two winter samples, the median nighttime temperature difference between the mill pixel and nearby land fell by 0.33 °C. Company EPS fell by three cents. Two observations cannot establish a predictive relationship. The pilot demonstrates how to measure the proposed signal and defines a test for a longer series.

## What did the satellite observe?

| Calendar quarter | Usable eight-day periods | Median local contrast | Reported diluted EPS |
|---|---:|---:|---:|
| 2023 Q1 | 7 of 10 | +1.09 °C | $3.70 |
| 2024 Q1 | 8 of 10 | +0.76 °C | $3.67 |

The [individual observations](heat.csv) show why the choice of statistic matters. In the period beginning February 10, 2024, the mill pixel was 9.03 °C warmer than the local comparison area. Sixteen days later the difference was 0.71 °C. A production surge is one possible explanation. Snow cover, different clear nights across pixels, or a change in surface conditions could produce a similar pattern. The median limits the influence of that single observation.

Even the direction depends on the comparison. EPS declined slightly year over year but rose sharply from $2.61 in the preceding quarter. The table compares winters to reduce seasonal differences. The forecast test below asks a separate question about sequential earnings changes.

## Measurement

The [Butler plant coordinates](https://www.gem.wiki/Steel_Dynamics_Butler_plant) are 41.37064° N, 84.917454° W. We request a 9 × 9 grid around that point from the [ORNL DAAC subset service](https://modis.ornl.gov/rst/api/v1/). Terra MODIS [MOD11A2](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2) provides eight-day land surface temperatures at roughly one kilometre resolution. A pixel includes roofs, roads and surrounding ground. Furnace temperature and tonnes produced remain unobserved.

1. For each nighttime grid, discard raw values below 7500. Retain mandatory quality codes 0 or 1 and estimated error classes 0 or 1 (up to 2 K). Composite quality summarizes the contributing days. Individual nights can still be poor.
2. Subtract the median of the outer two rings from the center pixel, leaving a two-pixel buffer. Require a valid center and at least 28 of 56 controls. Multiply the raw difference by 0.02 to obtain degrees Celsius.
3. Take the first ten complete eight-day windows starting within each quarter. Require all ten records and at least six valid contrasts. Missing temperatures stay blank. The quarterly feature is the median valid contrast.

The buffer reduces spillover from nearby industrial land. It also introduces a potential bias if the outer area is predominantly farmland. A persistent urban heat difference could survive this adjustment even during a shutdown.

## How would we test predictive value?

On the 28th of the quarter’s final month, use the preceding quarter’s reported EPS as the benchmark, provided it has been released. Fit the following regression on earlier quarters whose earnings were already public by that date.

    EPS(t) − EPS(t−1) = α + β × thermal contrast(t) + error(t)

Add the fitted change to the benchmark. Refit each quarter using an expanding history. After at least 12 eligible training quarters with variation in heat, compare mean absolute errors in dollars per share on identical held-out quarters. The minimum is a design choice, not a guarantee of statistical power. The [pilot output](quarterly.csv) has **zero scored forecasts**. Blank model estimates are intentional.

Historical satellite composites can be processed or revised after the proposed cutoff. This exercise uses observation dates and earnings release dates. A real-time evaluation would also need archived publication timestamps for each satellite input. Before attributing any improvement to heat, compare against an intercept-only change model, add seasonal and steel-margin controls, and repeat the analysis at nearby nonindustrial sites. A similar gain at those sites would weaken the production explanation.

## Reproduce the pilot

From the repository root, use Python 3.10 or newer. The two cached subsets allow offline replication with the standard library.

```sh
python3 -m unittest -v
python3 study.py
```

To extend the sample, use curl and request complete calendar years. Downloads are sequential and cached. Rerun the command after a service interruption.

```sh
python3 fetch.py 2020 2021 2022 2023 2024
python3 study.py
```

Extend [earnings.csv](earnings.csv) with one row per calendar quarter, the original release date in YYYY-MM-DD format and GAAP diluted EPS in USD. Include the quarter preceding the study. A missing prior release prevents estimation for that quarter. Running the study replaces both output CSVs.

The pilot uses Steel Dynamics’ [Q1 2023](https://ir.steeldynamics.com/steel-dynamics-reports-first-quarter-2023-results/), [Q4 2023 and full-year](https://ir.steeldynamics.com/steel-dynamics-reports-fourth-quarter-and-annual-2023-results/) and [Q1 2024](https://ir.steeldynamics.com/steel-dynamics-reports-first-quarter-2024-results/) disclosures. The last release reports all three EPS figures and discusses shipments, selling prices and contributions from recycling and fabrication. Those businesses illustrate the main limitation of a single-site study. Even an accurate estimate of Butler’s activity captures only part of the company’s earnings.
