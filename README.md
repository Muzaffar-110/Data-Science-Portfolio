# Data Science & Quantitative Research Portfolio

**Muzaffar Mahamood**  
Applied Data Science · Analytics · Forecasting

I build reproducible analytical projects that turn historical data into clear, testable findings. My current work focuses on electricity market forecasting, model evaluation and communicating results through an offline dashboard and research documentation.

## Featured project

### [Energy Market Intelligence & Quantitative Forecasting](energy-forecasting/)

A CPU-only study of hourly day-ahead electricity prices. It compares statistical and machine-learning forecasts with daily and weekly persistence, using chronological evaluation and documented information boundaries.

- **2022 Germany–Luxembourg evaluation:** LEAR-style Lasso achieved a mean absolute error (MAE) of **41.08 EUR/MWh**, compared with **58.23 EUR/MWh** for the previous-day forecast, across 8,760 delivery hours.
- **Tail behavior:** The previous-day forecast had the lowest MAE on the 69 negative-price hours, showing that the annual ranking does not describe every market condition.
- **2017 German benchmark:** With archived fundamentals, LEAR-style Lasso recorded 4.679 EUR/MWh MAE and wide Ridge recorded 4.749 EUR/MWh. Their difference was within the reported uncertainty interval; Ridge performed better on negative-price and spike-hour subsets.
- The reported results are historical forecast-accuracy measurements. They do not establish trading profitability or live operational performance.

**Explore the project:** [Project overview](energy-forecasting/README.md) · [Research findings](energy-forecasting/RESEARCH.md) · [Portfolio summary](energy-forecasting/SUMMARY.md) · [Evaluation audit](energy-forecasting/AUDIT.md) · [Reproduction guide](energy-forecasting/REPRODUCE.md) · [Open the offline dashboard](energy-forecasting/Dashboard.html)

## Technical skills demonstrated

- **Programming and data:** Python, pandas, NumPy
- **Forecasting and machine learning:** Ridge regression, Lasso, LightGBM, time-series backtesting
- **Evaluation:** MAE and RMSE analysis, subgroup diagnostics, moving-block bootstrap, empirical prediction intervals
- **Reproducible research:** chronological validation, leakage checks, documented assumptions, source and result hashes
- **Communication:** research reports, model comparison tables and a standalone HTML dashboard

## Contact

For opportunities in data analytics, quantitative research and forecasting, connect through [GitHub](https://github.com/Muzaffar-110).
