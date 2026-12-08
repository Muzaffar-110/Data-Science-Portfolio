# Energy Market Intelligence Engine V1.1A

A CPU-only comparison of day-ahead hourly price models on the previously examined 2017 historical EPEX German benchmark. Open PORTFOLIO.md for the findings, Dashboard.html for interactive error diagnostics, and REPRODUCE.md for the full workflow. REPORT.md contains the original 2017 model comparison. Each results CSV is a complete prediction ledger; its adjacent JSON contains model settings, hashes, fixed event threshold, metrics and resource measurements.

## Reproduce on Windows (64-bit Python 3.12)

Extract the ZIP. From its directory in PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    Invoke-WebRequest https://zenodo.org/records/4624805/files/DE.csv -OutFile DE.csv
    .\.venv\Scripts\python run_all.py DE.csv
    .\.venv\Scripts\python -m unittest -v

The archive includes completed checkpoints. run_all verifies and skips matching experiments. To independently refit one without altering the release outputs:

    .\.venv\Scripts\python benchmark.py DE.csv ridge both --out independent

For a complete fresh run, use a new checkout and rename results to results_reference before running run_all. Each completed ledger and JSON is written atomically. After interruption only experiments without a valid matching checkpoint need rerunning. Keep the specified environment for comparable outcomes. The original V1 archive is included byte-for-byte in benchmark/ and checked by SHA-256. The original data are fetched separately.

## Frozen comparison

Daily 24-slot vectors in the historical fixed CET grid. At assumed 10:00 D−1, past auction-cleared prices and weekday indicators support the price track. Historical release logs are unavailable. The conditional track adds archived Amprion load and combined wind/solar forecasts. Their exact publication times are unknown. Geographic footprints prevent identifying German residual demand from their difference. No future realized loads or renewable outputs enter any fit.

Each output hour has its own model, with a trailing 730 days, first 2017 origin then Monday refits. All 365 target days use identical origins. Compact Ridge exactly reconstructs V1. Matched wide Ridge, LEAR-style and LightGBM all receive the same design: complete 24-hour price curves lagged 1, 2, 3 and 7 days, six weekday indicators and, for the conditional track, complete archived fundamental curves at lags 0, 1 and 7. Lags count benchmark days. Wide Ridge separates extra information from learner choice. LEAR-style is a standardized hourly autoregressive Lasso on these curves with a fixed penalty of 0.35; it is a variant without the original LEAR paper's variance-stabilizing transform or information-criterion penalty selection. Ridge uses alpha 10. LightGBM uses 60 shallow boosting rounds, seven leaves, learning rate 0.05 and minimum 25 samples per leaf. All settings were fixed before comparing V1.1A outputs; no 2017 tuning. Weekly training includes only previously cleared target days. The sealed V1 2017 reference is consulted after fitting.

Measured resources are per fresh process, Windows peak working set and wall time from data loading through ledger creation. Memory includes Python and imported libraries. Startup and package installation are excluded. Wall time varies with other processes. Point forecasts are scored by MAE, RMSE and signed bias. Extreme cases are selected by actual price for retrospective diagnosis only. Raw EUR/MWh units are preserved. The portfolio dashboard presents the accepted 2017 ledgers. The separate 2022 replay evaluates price-only models in a later bidding zone.

Data source: Lago et al., Applied Energy 293 (2021), 116983, Zenodo record 4624805. Tested data SHA-256 e421cf4eb160cecfec6c7c8222e7168b3c751d0dd6771ba21401784f3f2a4565.

