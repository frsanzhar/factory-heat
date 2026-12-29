# Factory Heat · Can satellite observations improve earnings forecasts?

**Steel Dynamics (NASDAQ STLD) · Three US steel mills · 2016–2025**

## Abstract

Can nighttime temperature at a steel mill tell us anything about quarterly earnings once we know how steel and scrap prices have moved? We compare 26 forecasts of diluted earnings per share (EPS) on the same dates as the [original Butler study](BUTLER.md). The expanded model correctly predicted the direction of earnings changes in **22 of 26 quarters (84.6%)**, up from **14 of 26 (53.8%)**. Its mean absolute error fell by **29.6%**, from $0.680 to $0.479 per share.

The distinction between direction and magnitude matters. **Prices alone gave the smallest dollar error**, $0.454 per share. Adding three satellite measurements to the price model yielded two more correct directions but raised average error by 2.5 cents. This sample provides little evidence of a consistent advantage from satellite heat once prices are known.

![Mean absolute error and directional accuracy across six forecasts](metrics.png)

## Results on the same 26 quarters

The input history covers ten complete years. The first 12 eligible quarters train the initial model. The evaluation runs from 2019 Q2 through 2025 Q4, excluding 2022 Q4. Each row uses the same training dates, EPS releases and test dates. Direction means the sign of the change from the preceding quarter's EPS. MAE measures the average absolute miss in dollars per share. RMSE gives larger misses more weight.

| Forecast | MAE | RMSE | Within $0.50 | Correct direction |
|---|---:|---:|---:|---:|
| Repeat previous EPS | $0.683 | $0.816 | 9/26 | Predicts no change |
| Average historical change | $0.679 | $0.829 | 12/26 | 15/26 (57.7%) |
| Original Butler model | $0.680 | $0.835 | 12/26 | 14/26 (53.8%) |
| Three mills | $0.746 | $0.869 | 11/26 | 13/26 (50.0%) |
| Steel and scrap prices | **$0.454** | **$0.546** | 12/26 | 20/26 (76.9%) |
| Three mills plus prices | $0.479 | $0.555 | **14/26** | **22/26 (84.6%)** |

[Quarterly forecasts](comparison.csv) · [Scores](comparison_scores.csv) · [Paired error differences](paired.csv)

![Reported EPS, original and expanded forecasts, and quarterly reductions in absolute error](comparison.png)

The expanded forecast came closer than the original in 18 quarters. The biggest improvement occurred in **2022 Q3**. EPS fell from $6.44 to $5.03. Butler alone predicted $6.75, while the combined forecast was $5.52. In **2022 Q1**, the opposite happened. EPS rose to $5.71. Butler predicted $5.63 and the combined model predicted $4.86.

### What did heat add beyond prices?

The combined model beat prices alone on absolute error in exactly 13 of 26 quarters. Adding heat corrected four direction calls (2019 Q2, 2019 Q3, 2024 Q4 and 2025 Q4) and lost two (2020 Q2 and Q3). The distinction is particularly clear in 2025 Q4. The combined model correctly anticipated a fall from $2.74, but it predicted $2.64 while reported EPS was $1.82.

We resampled paired absolute errors in circular blocks of four consecutive scored observations, with 10,000 draws and seed 2025. The estimated average reduction relative to Butler was $0.201 per share, with an approximate 95% percentile interval of $0.060 to $0.346. Relative to prices alone the reduction was **−$0.025**, with an interval of **−$0.083 to +$0.033**. These descriptive intervals depend on the block length and reuse the fitted forecasts. They cannot account for research decisions made after studying the original sample.

## Data and measurement

![Thermal contrast at all three mills and estimated movements in steel and scrap prices](signals.png)

### Plant observations

We collected 459 eight-day Terra MODIS composites per location, or **1,377 site observations**. The same satellite dates recur across sites. Each plant has 400 intended measurement windows, ten per quarter. The counts below show how many passed pixel quality checks and how many quarters met the aggregation rule.

| Mill and coordinate source | Latitude | Longitude | Usable windows | Eligible quarters |
|---|---:|---:|---:|---:|
| [Butler, Indiana](https://www.gem.wiki/Steel_Dynamics_Butler_plant) | 41.370640 | −84.917454 | 330 | 38 |
| [Columbia City, Indiana](https://www.gem.wiki/Steel_Dynamics_Columbia_City_plant) | 41.121613 | −85.348602 | 341 | 37 |
| [Columbus, Mississippi](https://www.gem.wiki/Steel_Dynamics_Columbus_plant) | 33.447580 | −88.572683 | 338 | 37 |

The [ORNL DAAC subset service](https://doi.org/10.3334/ORNLDAAC/1600) supplies [MOD11A2 nighttime land surface temperatures and quality flags](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2). We apply the original measurement rule independently at each site.

1. Use a 9 × 9 grid at roughly 1 km resolution. Retain temperatures with raw value at least 7,500, mandatory quality code 0 or 1 and estimated error class 0 or 1.
2. Subtract the median of the outer two rings from the center pixel, requiring a valid center and at least 28 of 56 controls. Multiply the difference by 0.02 to express it in °C.
3. Take the median contrast in the first ten complete windows starting in the quarter. Require all ten records and at least six valid contrasts. A gap in the chart means that the site failed this rule.

The original Butler calendar excludes 2018 Q1 and 2022 Q4. Butler had only five valid windows in each. A [Terra outage](https://modis.gsfc.nasa.gov/sci_team/meetings/202305/presentations/cal/01_Schwenger_MODISVIIRSInstOps.pdf#page=4) also removed the October 16, 2022 composite at all three sites. Missing values at an added site are replaced by that site's training mean for the relevant fit. A one-kilometre pixel includes buildings, roads and open land. Snow, clouds and local land cover can change the measurement independently of production.

[Satellite grids](raw/) · [Plant coverage and processing dates](plant_coverage.csv) · [Quarterly inputs](features.csv)

### Steel selling prices and raw material costs

We extracted the steel segment's average selling price per ton and average ferrous scrap cost per ton melted from [Steel Dynamics’ original earnings releases](earnings.csv). The [company price table](unit_prices.csv) includes 2015 Q4 for the first lag. Only the **preceding quarter's** company prices enter a forecast. Using the current quarter's realized selling price would give the model information released with the target.

To estimate price changes within the quarter, we retrieve the US Bureau of Labor Statistics producer price indexes for [steel mill products (WPU1017)](https://fred.stlouisfed.org/series/WPU1017) and [iron and steel scrap (WPU1012)](https://fred.stlouisfed.org/series/WPU1012) from [ALFRED](https://alfred.stlouisfed.org/). Each forecast uses the [archived values available on its own cutoff date](ppi.csv). For each series separately, we calculate

    estimated change per ton = previous company price × (quarter-to-date mean index / previous quarter mean index − 1)

The two preceding months within the current quarter were available at 39 of 40 cutoffs. For December 28, 2025, the latest observation was September because [BLS delayed October and November data until January](https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm). We carried forward the prior price levels, setting both estimated changes to zero. These national indexes approximate movements in company prices. Contracts, inventories, product mix and scrap grades can cause actual costs to diverge.

## Forecast design and timing

Each estimate is made as of the 28th of the quarter's final month. This is a **near-quarter-end estimate** of earnings that will be reported later. At each cutoff we refit on earlier eligible quarters with public EPS releases. The response is the change in diluted EPS, which is added to the previous EPS to obtain the dollar forecast.

The original model uses ordinary least squares on Butler heat. The three new models use ridge regression with an unpenalized intercept and a fixed penalty of 4 on the sum-of-squares scale. Training means and standard deviations are recomputed at every step. The combined model uses five predictors, one thermal contrast for each mill and two estimated price changes. The price and heat comparisons use the same fitting procedure with the other group omitted. The comparison with the original model changes both inputs and estimation method.

### Were the satellite grids available in time?

Some archived grids were reprocessed years after observation. Restricting the comparison to forecasts where all training and current grids had processing dates by the cutoff leaves ten quarters. Both price-based models got nine directions right.

| Model | MAE | RMSE | Direction |
|---|---:|---:|---:|
| Original Butler model | $0.788 | $0.938 | 6/10 |
| Prices alone | $0.534 | $0.607 | 9/10 |
| Three mills plus prices | $0.527 | $0.598 | 9/10 |

Processing dates do not establish the exact public release time. This is a retrospective study of one company, and the evaluation period was already examined in the original project. The next useful test is to freeze the models and record their predictions and available inputs before future earnings releases.

## Reproduce the study

The committed data support offline replication. Use Python 3.14 and install the pinned numerical and plotting dependencies once.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python study.py
.venv/bin/python evaluate.py
.venv/bin/python expanded.py
.venv/bin/python charts.py
.venv/bin/python -m unittest -v
```

The tests verify the grid dates and bands, vintage cutoffs, missing-value handling and exact reproduction of the earlier Butler predictions. They also perturb future information to check that earlier predictions remain unchanged.

Optional online refreshes use curl. Run `python3 prices.py` for ALFRED vintages, `python3 mills.py` for missing Columbia City and Columbus batches, and `python3 fetch.py 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025` for missing Butler batches. Satellite downloads skip existing files and can be resumed. The company EPS and unit prices are transcribed from the releases linked in each earnings row.
