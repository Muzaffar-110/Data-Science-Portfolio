# German day-ahead price forecasting model
## Start here

Extract the ZIP. In the extracted folder, open PowerShell. With Node.js 24 installed, run:

    node engine.js forecast results/model.json
    node --test test.js

The first command uses the included trained coefficients and last seven cleared days to produce 24 hourly forecasts for **1 January 2018**, immediately after the archive ends. It runs offline. The model is calibrated to the historical fixed-CET German benchmark. Contemporary European quarter-hour prices need a new product/calendar adapter, recent vintages and prospective validation. This release is a historical forecasting model.

## Reproduce the research run

    Invoke-WebRequest 'https://zenodo.org/records/4624805/files/DE.csv?download=1' -OutFile DE.csv
    node engine.js replay DE.csv my-results

The replay checks SHA-256 before fitting. Keep the original newline encoding. Source: Lago, Marcjasz, De Schutter and Weron, Applied Energy 293 (2021), 116983. [Archive](https://zenodo.org/records/4624805) · [Paper](https://doi.org/10.1016/j.apenergy.2021.116983). This build obtained DE.csv from [a pinned byte-identical-to-the-mirror-checksum copy](https://github.com/AdvancedSunshine/price1/tree/c01d3c0f986e78485c3a5e13d7d0ff9a4bc069b5/data/multi_market_energy_reserve/epf_de_benchmark). Original archive metadata was not independently checksummed during this build. The package ships derived results and the seven historical days needed by the model.

## What was trained

One standardized Ridge regression for each delivery hour, with prices at lags 1, 2 and 7 days, previous day's average price and weekday indicators. The conditional variant adds the same delivery hour's archived Amprion load forecast and combined wind/solar forecast. Each Monday the replay refits on the most recent 730 eligible days (also initializes on the first origin each evaluation year). Penalties 0.1, 1 and 10 competed on 2014 and 2015. Both tracks selected 10. Development used earlier chronological data; 2016 supplied prior forecast errors for interval calibration. The frozen specification was applied sequentially to every 2017 day. No 2017 outcome entered tuning. Cleared D−1 auction prices are treated as known by the assumed 10:00 fixed-CET issue time. F has no verified publication timestamps. The file uses a fixed 24-slot day through daylight-saving changes. Missing values and incomplete grids are rejected.

JavaScript with Node's standard library keeps this Windows distribution free of external package dependencies. The Ridge solver uses a Cholesky factorization of the small standardized penalized system. Models train on original signed prices. Nominal 90% intervals use the 82nd ordered absolute error of the last 90 archived predictions for the same hour. They are marginal hourly bands. The optional fundamentals inference command takes a JSON object with delivery_date equal to the next benchmark day and rows containing exactly 24 numeric [load forecast, combined PV and wind forecast] pairs in source units:

    node engine.js forecast results/model.json fundamentals.json

## Results and interpretation

Across 8,760 hourly prices in 2017, MAE was 9.89 for yesterday, 11.44 for last week, 7.45 for price-only Ridge and 5.53 EUR/MWh for conditional Ridge. Adding the archived forecasts reduced MAE by 1.91; the paired 95% interval for the reduction was 1.57–2.35 using 2,000 moving-block samples of seven consecutive delivery days. Results include 14- and 28-day sensitivity. The added information had predictive value in this period. Publication times and geographic scope limit operational and physical interpretation.

The conditional model covered 88.9% overall with its nominal 90% bands, but only 34.5% of 145 negative hours and 44.2% of 240 spike hours above the pre-2017 99th percentile (72.83 EUR/MWh). On negative hours it overpredicted by 26.28 EUR/MWh on average; during spikes it underpredicted by 22.27. An analyst relying on its bands would understate risk in both tails.

On the typical price-only error day, 21 February, MAE fell from 9.71 for yesterday to 5.47 for price-only Ridge and 4.47 with fundamentals. On the worst price-only day, 29 October, errors were 57.52, 51.52 and 46.71 respectively. The latter date is a clock-transition day; the normalized curve cannot resolve the original repeated settlement hour. These figures identify a failure worth investigating; they do not establish its physical cause. Test tail-specific intervals and exact-vintage covariates on a fresh period before making an operational claim.

## Files

- results/predictions.csv contains every 2017 point prediction plus Ridge intervals, actuals, dates and fixed-CET hourly positions.
- results/metrics.json contains MAE, RMSE, signed bias, interval score, coverage, width, tail and hourly breakdowns, paired bootstrap intervals and measured resources.
- results/frozen.json records development scores, selected penalties and input/code hashes. results/model.json is a separate post-evaluation fit using historical prices through 31 December 2017.
- engine.js implements training and forecasting. test.js checks numerical behavior, time isolation, interval rank, data validation, scoring and packaged inference.

The release records outputs atomically by file. An interrupted replay can be restarted from the beginning. Per-day checkpoint continuation, live ingestion, dispatch simulation and causal attribution are outside this model release.

