# Electricity Price Forecasting

This project compares day-ahead electricity price forecasts on a historical German benchmark in 2017 and a later Germany–Luxembourg evaluation in 2022. It reports forecast accuracy, performance by price regime and the contribution of archived fundamental forecasts.

The dashboard combines the 2017 diagnostics and 2022 results in one offline page.

[Download the dashboard](Dashboard.html) and open the HTML file in a browser.

## Main results

| Evaluation | Best overall result in the comparison | Baseline | Scope |
|---|---:|---:|---|
| 2017 German benchmark | Conditional LEAR-style Lasso: **4.679 EUR/MWh MAE** | Compact Ridge with prices: **7.446 EUR/MWh MAE** | 8,760 hours; archived load and renewable forecasts have unverified publication times |
| 2022 Germany–Luxembourg | LEAR-style Lasso: **41.08 EUR/MWh MAE** | Daily persistence: **58.23 EUR/MWh MAE** | 8,760 hours; price-only model inputs |

In 2022, daily persistence had lower MAE than either fitted model on the 69 negative-price hours. In 2017, wide Ridge had lower negative-price and spike-hour MAE than conditional LEAR-style Lasso. Overall averages therefore do not describe every market condition.

See [research findings](docs/findings.md) for feature ablations, hourly and monthly error profiles, extreme-price results and interval coverage. The [2017 comparison](models/v1_1a/REPORT.md) includes all ten fixed experiments and recorded compute costs.

## Dashboard

The single offline dashboard combines:

- 2017 model errors by delivery hour, month and price regime.
- Compact Ridge feature ablation and matched model-family comparisons.
- 2022 comparisons against daily and weekly persistence.
- Pooled and delivery-hour-specific 90% interval coverage, width and score.

It uses aggregate published results and has no external runtime dependencies. The public repository does not include delivery-hour forecast ledgers or market source data.

## Methods and limits

The 2017 replay compares compact and wide Ridge, LEAR-style Lasso and LightGBM, with prices-only and archived-fundamental feature tracks. The 2022 evaluation carries the fixed price-only specifications to a later bidding zone and adds persistence and empirical intervals calibrated on 2021 errors.

The 2017 German benchmark is retrospective. The archived fundamentals do not have verified publication times or a fully verified matching geographic footprint. The 2022 evaluation uses a secondary SMARD-derived export without row-level imputation flags or publication vintages. These results are not a prospective test. No trading strategy, execution costs or profitability were evaluated.

- [Methodology and information boundaries](docs/methodology.md)
- [Validation and test scope](docs/validation.md)
- [Setup and reproduction](docs/setup.md)

## Project layout

```text
baseline/             Original V1 forecasting implementation
models/v1_1a/         Accepted V1.1A methods and aggregate evidence
results/2022/         2022 evaluation summary
src/                  Dashboard builder and reproducibility scripts
tests/                Public checks and browser verification
docs/                 Findings, methodology, validation and setup
```

See [setup](docs/setup.md) for the Python and Node.js requirements and instructions for obtaining each dataset. Raw data is not redistributed. Historical accuracy does not imply profitability, current market performance or verified operational availability.
