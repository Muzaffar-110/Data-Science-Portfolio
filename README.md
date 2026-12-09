# Data Science & Quantitative Research Portfolio

**Muzaffar Mahamood**  
Applied Data Science · Analytics · Forecasting · Business Intelligence

I build reproducible analytical projects that turn historical data into clear, testable findings. My work spans electricity market forecasting, e-commerce business intelligence and communicating results through research documentation and offline dashboards.

## Featured projects

### [Energy Market Intelligence & Quantitative Forecasting](energy-forecasting/)

A CPU-only study of hourly day-ahead electricity prices. It compares statistical and machine-learning forecasts with daily and weekly persistence, using chronological evaluation and documented information boundaries.

- **2022 Germany–Luxembourg evaluation:** LEAR-style Lasso achieved a mean absolute error (MAE) of **41.08 EUR/MWh**, compared with **58.23 EUR/MWh** for the previous-day forecast, across 8,760 delivery hours.
- **Tail behavior:** The previous-day forecast had the lowest MAE on the 69 negative-price hours, showing that the annual ranking does not describe every market condition.
- **2017 German benchmark:** With archived fundamentals, LEAR-style Lasso recorded 4.679 EUR/MWh MAE and wide Ridge recorded 4.749 EUR/MWh. Their difference was within the reported uncertainty interval; Ridge performed better on negative-price and spike-hour subsets.
- The reported results are historical forecast-accuracy measurements. They do not establish trading profitability or live operational performance.

**Explore the project:** [Project overview](energy-forecasting/README.md) · [Research findings](energy-forecasting/RESEARCH.md) · [Portfolio summary](energy-forecasting/SUMMARY.md) · [Evaluation audit](energy-forecasting/AUDIT.md) · [Reproduction guide](energy-forecasting/REPRODUCE.md) · [Open the offline dashboard](energy-forecasting/Dashboard.html)

### [Olist Commercial & Operational Intelligence](olist-business-intelligence/)

A reproducible analysis of 99,441 Brazilian marketplace orders using Power BI modeling assets, SQL reconciliation, customer RFM, seller/category performance and delivery-review analysis.

- Item-price merchandise GMV totals **R$13.59 million** across all statuses; delivered-order GMV is **R$13.22 million**.
- **8.1%** of delivered orders with delivery dates arrived after the estimate.
- Late deliveries averaged **2.57/5** in reviews versus **4.29/5** for on-time or early deliveries; this is descriptive association, not a causal result.
- Includes a four-page offline dashboard, study guide and reproducible scripts. Raw source data is excluded under its noncommercial share-alike license.
- No profitability claim is made because cost and margin data are not available. The [editable five-page Power BI report](olist-business-intelligence/powerbi/native/) opened and refreshed in Desktop. The four-page HTML dashboard is also available.

**Explore the project:** [Project overview](olist-business-intelligence/README.md) · [Verified findings](olist-business-intelligence/docs/FINDINGS.md) · [Data model](olist-business-intelligence/powerbi/MODEL.md) · [Offline dashboard](olist-business-intelligence/Dashboard.html) · [Study guide](olist-business-intelligence/docs/STUDY_GUIDE.md)

## Technical skills demonstrated

- **Programming and data:** Python, JavaScript/Node.js, pandas, NumPy
- **Analytics and BI:** SQL, Power BI, Power Query, DAX, data modeling
- **Forecasting and machine learning:** Ridge regression, Lasso, LightGBM, time-series backtesting
- **Evaluation:** MAE and RMSE analysis, subgroup diagnostics, moving-block bootstrap, empirical prediction intervals, key-grain reconciliation
- **Reproducible research:** chronological validation, leakage checks, documented assumptions, source and result hashes
- **Communication:** research reports, model comparison tables and standalone HTML dashboards

## Contact

For opportunities in data analytics, quantitative research and forecasting, connect through [GitHub](https://github.com/Muzaffar-110).
