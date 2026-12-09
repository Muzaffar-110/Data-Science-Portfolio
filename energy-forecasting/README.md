# Electricity Price Forecasting

Can a fitted model beat yesterday’s electricity price across both ordinary and extreme hours? This study compares day-ahead forecasts on two datasets: the fixed-CET German benchmark in 2017 and a later Germany–Luxembourg price series in 2022. Each evaluation covers 8,760 hours.

## Model comparison

In 2022, LEAR-style Lasso reduced mean absolute error (MAE) by **29.4%** relative to daily persistence. Wide Ridge was close behind. Both fitted models used past prices and calendar features.

![2022 mean absolute forecast error for four forecasts](charts/model_comparison.png)

| 2022 forecast | MAE (EUR/MWh) | RMSE (EUR/MWh) |
|---|---:|---:|
| Previous day | 58.23 | 82.66 |
| Previous week | 87.08 | 115.08 |
| Wide Ridge | 41.94 | 58.61 |
| LEAR-style Lasso | 41.08 | 57.51 |

## What the annual average misses

On the **69 negative-price hours**, yesterday’s price had the lowest MAE at **51.86 EUR/MWh**, ahead of Lasso (55.27) and Ridge (56.79). Lasso performed best on the 2,486 spike hours.

![Forecast errors across all hours, negative prices and spikes](charts/error_by_regime.png)

Wide Ridge’s nominal 90% intervals covered about 90% of prices over the full year. Coverage on negative-price hours fell to **73.9%** with pooled calibration and **78.3%** with calibration by delivery hour. Historical coverage does not guarantee future coverage.

![Empirical coverage against the 90 percent target](charts/interval_coverage.png)

**Actual versus predicted prices.** The [plotting script](src/plot_results.py) can draw the accepted wide Ridge forecast, observed prices and pooled interval for 3–9 January 2022. The window is the first complete Monday–Sunday of the evaluation year, selected independently of accuracy. The observed-price trace stays local because redistribution rights for the secondary wholesale-price export could not be confirmed.

## What helped in 2017?

Adding archived renewable forecasts to compact Ridge reduced MAE from **7.446 to 6.035 EUR/MWh**. Adding load forecasts alone reduced it to **7.420**. Using both gave **5.535**. These comparisons are conditional on access to the archived inputs. Their publication times are unverified.

![Compact Ridge with four input sets](charts/feature_ablation.png)

Conditional LEAR-style Lasso had the lowest annual MAE across the ten 2017 specifications (**4.679**). January had its highest monthly error, and 13:00 fixed CET had its highest average error by delivery hour. A single year cannot establish recurring seasonality.

![Monthly and hourly errors of conditional Lasso](charts/error_by_month_and_hour.png)

## Research process

```mermaid
flowchart LR
    A[Historical market data] --> B[Prepare delivery dates and hours]
    B --> C[Build lagged and calendar features]
    C --> D[Train on preceding days]
    D --> E[Evaluate forecasts chronologically]
    E --> F[Analyze errors and interval coverage]
    F --> G[Report findings and limitations]
```

The 2017 comparison includes compact and wide Ridge, LEAR-style Lasso and LightGBM. The 2022 replay refitted fixed price-only specifications on rolling two-year windows. The bidding zones and input sets differ between years. Neither evaluation measures trading returns or live forecast availability.

[Detailed findings](docs/findings.md) · [Methodology](docs/methodology.md) · [Model settings and compute costs](models/v1_1a/REPORT.md) · [Validation](docs/validation.md)

## Reproduce

Run `python -m pip install matplotlib==3.11.2` and `python src/plot_results.py` from this directory to regenerate the five public charts. The [setup guide](docs/setup.md) describes data acquisition, the Node.js V1 baseline and the Python research environment (NumPy, pandas, scikit-learn and LightGBM).
