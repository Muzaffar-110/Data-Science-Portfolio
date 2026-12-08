# German day-ahead electricity price forecasting

## Decision under study

At the assumed 10:00 day-ahead forecast origin, how much do archived supply and demand forecasts improve hourly price estimates, and does changing the model improve extreme-hour errors? The primary endpoint is mean absolute error in EUR/MWh. RMSE gives greater weight to large misses. Signed bias is forecast minus clearing price.

## Historical benchmark

On 8,760 delivery hours in 2017, repeating yesterday's curve gave MAE 9.89 and repeating last week's curve gave 11.44. Compact Ridge with prior prices scored 7.45. Adding archived load and renewable forecasts reduced it to 5.53. Publication timestamps for these inputs could not be verified.

| Forecast with both archived fundamentals | Overall MAE | Negative-price MAE | Spike MAE |
|---|---:|---:|---:|
| ridge | 5.53 | 27.03 | 22.39 |
| ridge_wide | 4.75 | 23.61 | 17.09 |
| lear | 4.68 | 25.01 | 19.84 |
| lightgbm | 5.06 | 28.05 | 26.27 |

The largest hourly average error for conditional LEAR-style occurred at slot 13:00 fixed CET (5.80). Its bias was +23.05 on 145 negative-price hours and −19.63 on 240 spike hours. It systematically pulled extreme prices toward the centre. Wide Ridge had smaller mean absolute errors in both tails. See REPORT.md for paired uncertainty intervals.

## Independent DE-LU replay in 2022

Models used prices and calendar features. Each model was refitted on its own rolling two-year window with fixed settings. Covariates from the secondary source were excluded.

| Model | MAE | RMSE | Bias | Negative MAE | Spike MAE |
|---|---:|---:|---:|---:|---:|
| weekly_naive | 87.08 | 115.08 | +1.53 | 105.41 | 99.74 |
| ridge_wide | 41.94 | 58.61 | +1.00 | 56.79 | 48.87 |
| lear | 41.08 | 57.51 | +1.49 | 55.27 | 47.90 |

LEAR-style minus wide Ridge MAE was -0.86 EUR/MWh. The exploratory seven-day block bootstrap interval was [-1.37, -0.39], aggregated on the fixed CET reporting grid. There were 69 negative hours and 2486 hours above the frozen pre-2022 threshold of 292.00. These tail groups have different frequencies from 2017.

## Earlier seasonal sensitivity check

| Model | Price-only MAE | Conditional MAE |
|---|---:|---:|
| ridge_wide | 5.48 | 3.77 |
| lear | 5.56 | 3.76 |

This check covers 2,040 hours from October through 24 December 2014. A single autumn cannot establish annual performance.

## Application evidence

Open Dashboard.html for the interactive diagnostic tables. REPORT.md covers all ten frozen benchmark experiments, paired comparisons, runtime and peak memory. REPRODUCE.md documents the forecast origin, source identity, DST handling, dashboard commands and acceptance tests. The study estimates price error. Trading profitability would require a specified position, decision time and settlement rule.
