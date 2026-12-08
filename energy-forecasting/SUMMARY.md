# Portfolio summary

I compared hourly day-ahead price forecasts on a historical German benchmark and a later Germany–Luxembourg evaluation. I reproduced compact Ridge, evaluated a wider linear model, a LEAR-style Lasso and shallow boosted trees, and tested the information boundary at each rolling forecast origin.

On all 8,760 delivery hours in 2022, LEAR-style reduced mean absolute error from 58.23 to 41.08 EUR/MWh against yesterday's curve. Its advantage over wide Ridge was 0.86 EUR/MWh. Yesterday's curve still beat both models on negative-price hours. Two uncertainty intervals calibrated on 2021 residuals achieved near-90% annual coverage and materially lower coverage during negative prices.

In 2017, archived wind and solar forecasts improved compact Ridge more than the load forecast alone. The demand series represented Amprion and the renewable footprint and historical issue times were not verified. The conditional result describes a historical feature comparison. It cannot establish national residual demand, trading profit or live operational performance.

Artifacts include forecast ledgers in the complete local release, an offline dashboard, source hashes, chronological leakage tests and a reproducible CPU workflow.
