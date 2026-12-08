# Energy Market Intelligence and Quantitative Forecasting Engine

How well can yesterday's auction prices predict tomorrow's electricity prices, and when do those forecasts miss most? This CPU-only study compares hourly forecasts against daily and weekly persistence in the historical German market and the later Germany–Luxembourg bidding zone. All monetary errors are EUR/MWh.

**2022 result.** Across the same 8,760 delivery hours, yesterday's curve had MAE 58.23, wide Ridge 41.94 and LEAR-style Lasso 41.08. On the 69 negative-price hours, yesterday's curve had the lowest MAE of the four forecasts. A model's annual ranking can conceal a material tail weakness.

**Start here.** Download the project folder and open [Dashboard.html](Dashboard.html) in a browser. It needs no server, sign-in or network. The 2017 explorer filters ten experiments by month, hour and price regime.

| For | Open |
|---|---|
| Findings, ablations and uncertainty | [Research report](RESEARCH.md) |
| Chronology, decisions and information boundaries | [Evaluation audit](AUDIT.md) |
| Data flow and reproducibility | [Reproduction guide](REPRODUCE.md) |
| All measured historical model costs | [Frozen comparison](V11A/REPORT.md) |
| Interview preparation | [Portfolio brief](SUMMARY.md) |

The public checkout contains the source, aggregate evidence and dashboard. The complete local bundle also retains the byte-identical V1 archive, accepted V1.1A forecast ledgers and release-level audit ledgers. Outcomes measure historical price accuracy. Portfolio returns, execution costs and live forecast availability were outside the evaluation.
