# Reproducing the portfolio release

The core benchmark uses the pinned packages in requirements.txt. See README.md for the DE.csv download and environment setup. Execute commands below from the extracted V11A directory after activating that environment.

    python run_all.py DE.csv
    python -m unittest -v test_benchmark test_origin
    python report.py
    python diagnostics.py
    python fetch_external.py later-source.csv
    python external.py later-source.csv
    python temporal_validation.py DE.csv
    python -m unittest -v

Open Dashboard.html locally to inspect model errors by month, delivery hour or price regime. For the Streamlit version and its interaction test:

    python -m pip install "streamlit>=1.45,<2"
    python smoke_streamlit.py
    python -m streamlit run dashboard.py

## How to interpret the two temporal checks

The external replay fixes calendar 2022 in the DE-LU bidding zone. Only prior auction prices and calendar indicators enter the two fitted models. Each Monday, each model refits on the preceding 730 days. The first delivery day also triggers a refit. For each daily forecast, all 24 prices in the previous auction curve are assumed known. The weekly naive forecast repeats the corresponding hour from seven days earlier. The spike cutoff uses the observed pre-2022 price history and remains fixed. The independent period evaluates the model specification with local refits. Price levels and zone geography differ from the 2017 benchmark.

Source: Bundesnetzagentur SMARD, distributed in the [smard-price-analysis data export](https://github.com/NamanSantoki/smard-price-analysis/blob/main/powerbi/dashboard_data.csv). fetch_external.py retrieves the exact Git blob by its object ID. external.py verifies the byte hash for the full source or the numeric hash for the two-column projection used here. The raw input stays outside the deliverables. The source describes short-gap interpolation. Its export does not flag imputed prices or preserve publication vintages. The DST conversion uses both occurrences of the repeated Berlin hour and maps the series to a continuous fixed UTC+1 grid. The model then groups observations by Berlin delivery day. It averages the repeated hour for training and fills the absent spring hour by interpolating within the already cleared curve. Scoring retains every real hour, with the same forecast for both autumn occurrences. Saved timestamps use fixed UTC+1. The results describe historical hourly forecasting accuracy.

The earlier replay tests 1 October through 24 December 2014. Even its final target precedes the earliest feature date used for the 2017 model fits. This is an 85-day seasonal sensitivity check from the same archive. Archived load and renewable forecasts remain conditional on their availability. For all replays the errors are forecast minus actual and MAE and RMSE are in EUR/MWh. The model-selection exercise uses no 2022 outcomes to change the features or hyperparameters.

## Evidence and recovery

Each experiment has a forecast ledger and a JSON record. Verification recalculates scores from the ledgers. run_all.py resumes only checksum-matching core experiments. Source and inputs for each experiment are identified by hash. The extra temporal scripts deterministically regenerate their outputs. refit_evidence.json is from a fresh compact conditional Ridge fit after recovery. Its forecast ledger hash equals results/ridge-both.json. acceptance.txt records the ten-ledger acceptance run. The V1 ZIP is retained verbatim under benchmark/.

Dashboard.html runs offline. The Streamlit source was syntax checked here. Package-index DNS failed during installation, so its interactive smoke test requires an environment with Streamlit installed.


After the full suite, run python portfolio.py to regenerate PORTFOLIO.md. Browser verification ran with Node 24, Playwright and Chrome using node test_dashboard.cjs. verification.txt and browser-verification.txt record the final checks. The bundle manifest records SHA-256 values of the included files. The package excludes the source market data downloads.
