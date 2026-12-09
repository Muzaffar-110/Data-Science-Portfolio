# Research findings

## What carries forward to the later market?

| 2022 DE-LU forecast | MAE | RMSE | Signed bias | Negative MAE | Spike MAE |
|---|---:|---:|---:|---:|---:|
| Previous day | 58.23 | 82.66 | +0.04 | 51.86 | 66.91 |
| Previous week | 87.08 | 115.08 | +1.53 | 105.41 | 99.74 |
| Wide Ridge | 41.94 | 58.61 | +1.00 | 56.79 | 48.87 |
| LEAR-style Lasso | 41.08 | 57.51 | +1.49 | 55.27 | 47.90 |

All forecasts cover the same 8,760 physical hours. LEAR-style reduced MAE by 29.4% against daily persistence. Daily persistence's near-zero annual bias coexisted with large absolute errors. It beat both fitted models on the 69 negative-price hours. LEAR-style performed best on the 2,486 spike hours, defined by the pre-2022 price 99th percentile of 292.00. Such frequent exceedances indicate a substantial distribution shift. The original seven-day block bootstrap put the LEAR-style minus wide Ridge MAE difference at −0.86 [−1.37, −0.39]. This exploratory interval describes that historical year.

## Fundamentals and seasonality

In 2017, daily and weekly persistence recorded MAEs of 9.89 and 11.44 EUR/MWh. In the compact Ridge ablation, prices alone scored 7.446 MAE. Adding only the Amprion demand forecast gave 7.420, adding only forecast wind plus solar gave 6.035, and adding both gave 5.535. Demand improved MAE by 0.500 alongside renewables versus 0.026 alone. This measures incremental predictive information within this feature set. The data do not establish a causal price effect of renewable generation or demand. Realized generation was excluded.

With the same wide features and both archived fundamentals, Ridge scored 4.749, LEAR-style 4.679 and LightGBM 5.060. LEAR-style minus Ridge was −0.069 [−0.303, +0.107]. On 145 negative hours, Ridge scored 23.61 against LEAR-style's 25.01. On 240 spikes above 72.83, Ridge scored 17.09 against 19.84. LEAR-style overpredicted negative prices by 23.05 on average and underpredicted spikes by 19.63. LightGBM took the longest and did not lead this comparison.

Conditional LEAR-style's highest monthly MAE was January (9.25) and its lowest was June (2.60). October also had large errors (7.72). The hardest delivery slot averaged across the year was 13:00 fixed CET (5.80). These month and hour contrasts describe 2017. One annual cycle cannot distinguish recurring seasonality from exceptional market events. The earlier 85-day autumn 2014 check gave conditional Ridge/LEAR-style MAEs of 3.77/3.76. That period overlaps V1 penalty-development years, limiting its independence for model selection.

## How much uncertainty did the forecasts capture?

Symmetric intervals around the accepted 2022 wide Ridge forecasts used 2,209 out-of-sample errors from Berlin delivery days 1 October to 31 December 2021. For each calibration day, the model used past prices only. One radius pools all hours. The second estimates one radius for each Berlin clock hour. Within each pool of n errors, take sorted absolute error at rank min(n, ceil(0.90 × (n + 1))). Both endpoints are fixed offsets around the rolling point forecast throughout 2022.

| 90% method | Annual coverage | Mean width | Mean interval score | Negative coverage | Spike coverage |
|---|---:|---:|---:|---:|---:|
| Pooled | 89.83% | 188.04 | 270.52 | 73.91% | 86.65% |
| By delivery hour | 89.70% | 184.08 | 255.90 | 78.26% | 88.13% |

Interval score equals width plus 20 times the distance outside the interval, zero penalty inside. Lower is better. Hour-specific widths reduced the average score and covered more extremes, although both methods missed the nominal level in both tails. These are empirical coverage measurements under serial dependence and distribution shift. They provide no coverage guarantee. Both methods and all subgroup scores are retained in the [2022 summary](../results/2022/summary.json).

## Market interpretation and compute

The 2017 price series follows the historical German benchmark and its fixed 24-slot grid. The Amprion control-area load forecast covers only part of Germany. The wind-plus-solar series has no verified matching footprint in the recovered inputs. Subtracting these two series would not establish national residual demand. The historical price zone also differs from post-split DE-LU. Forecast issue timestamps and revisions were unavailable. The conditional results assume the archived values were available at forecast origin. Fuel prices, carbon, outages, congestion and cross-border flows could explain some misses but were not tested.

The ten 2017 experiments used 4.2–558.3 seconds each and 150.7–171.3 MiB peak working set. The final baseline and calibration stage used 2.00 seconds and 150.94 MiB, excluding interpreter startup and installation. No GPU or paid service was needed. Timings for the previously accepted external and autumn refits were not recorded separately. Full settings and per-model costs appear in the [2017 comparison](../models/v1_1a/REPORT.md).
