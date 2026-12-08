# V1.1A retrospective research results

All errors in EUR/MWh. Negative and spike columns show subgroup MAE. A spike exceeds the pre-2017 99th percentile, 72.83 EUR/MWh. Each model scores 8,760 hours including 145 negative and 240 spike hours.

| Model and inputs | MAE | RMSE | Negative | Spike | Seconds | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| lear-both | 4.679 | 8.076 | 25.01 | 19.84 | 69.7 | 150.7 |
| lear-prices | 6.634 | 10.701 | 32.05 | 22.03 | 9.3 | 150.9 |
| lightgbm-both | 5.060 | 9.063 | 28.05 | 26.27 | 558.3 | 171.3 |
| lightgbm-prices | 7.025 | 11.937 | 38.58 | 33.70 | 209.3 | 164.3 |
| ridge-both | 5.535 | 9.064 | 27.03 | 22.39 | 4.2 | 152.3 |
| ridge-load | 7.420 | 11.554 | 37.35 | 24.04 | 4.7 | 151.0 |
| ridge-prices | 7.446 | 11.664 | 38.28 | 24.21 | 4.2 | 151.4 |
| ridge-renewables | 6.035 | 9.644 | 28.77 | 22.80 | 4.9 | 151.0 |
| ridge_wide-both | 4.749 | 8.126 | 23.61 | 17.09 | 15.2 | 153.0 |
| ridge_wide-prices | 6.863 | 11.118 | 29.55 | 21.83 | 8.1 | 150.7 |

## Matched comparisons

Paired mean absolute loss difference versus wide Ridge (candidate minus Ridge), with exploratory 95% moving-block intervals from 2,000 seven-day bootstrap samples. Negative values favor the candidate.
- lear, prices: -0.229 [-0.435, -0.059].
- lightgbm, prices: +0.162 [-0.290, +0.676].
- lear, both: -0.069 [-0.303, +0.107].
- lightgbm, both: +0.311 [-0.129, +0.758].

## Findings

The compact Ridge ablation assigns little stand-alone incremental value to the archived load forecast (7.446 to 7.420), while renewables reduce MAE to 6.035. Adding load alongside renewables brings MAE to 5.535. These estimates describe predictive associations in a historical replay.

Using complete prior price and fundamental curves lowers Ridge MAE to 4.749. The conditional Lasso achieves 4.679, yet its average negative-hour and spike-hour errors exceed wide Ridge. Model choice depends on which errors matter. No change to penalty or tree settings was made after seeing these results.

The 2017 results are retrospective and the conditional track has uncertain forecast publication times. No direct comparison to a live trading desk, modern market product or executable strategy follows from these numbers.

The companion PORTFOLIO.md reports the later 2022 DE-LU price-only replay, including overall, negative-hour and spike-hour errors for the frozen model specifications. Conditional validation on aligned forecast vintages remains open.
