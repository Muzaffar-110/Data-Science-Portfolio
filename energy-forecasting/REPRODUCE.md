# Reproduce and inspect the release

## Architecture

```mermaid
flowchart TD
  H["Lago et al. archive · prices and archived forecasts"] --> V["V1 compact Ridge · frozen reference"]
  V --> M["V1.1A matched chronological experiments"]
  S["SMARD derivative · verify blob or price-vector hash"] --> B["Berlin delivery days · DST normalization"]
  B --> C["Oct–Dec 2021 rolling calibration errors"]
  B --> T["2022 rolling point forecasts and persistence"]
  C --> I["Fixed pooled and hourly radii"]
  I --> E["2022 same-hour scoring"]
  T --> E
  M --> D["Aggregate diagnostics and offline dashboard"]
  E --> D
```

## Inputs and environment

Use 64-bit Python 3.12 and the pinned NumPy, pandas, SciPy, scikit-learn and LightGBM versions in V11A/requirements.txt. threadpoolctl limits the fit to one CPU thread. Node 24 runs the V1 reproduction. Chrome and Playwright run the browser checks. Streamlit is optional. The final release environment did not contain it; the accepted Streamlit source and its smoke test remain available. The offline HTML dashboard is the tested release interface.

1. Download the original DE.csv from [Zenodo record 4624805](https://zenodo.org/records/4624805). Keep its bytes unchanged.
2. Obtain the pinned 2022 source export with the command below. It downloads the [SMARD derivative](https://github.com/NamanSantoki/smard-price-analysis) by immutable Git blob ID. Matching timestamp grid and price-vector hash are required.
3. From the project directory, in a Python environment with the dependencies installed, run:

```text
python -m pip install -r V11A/requirements.txt
python V11A/fetch_external.py later-source.csv
python V11A/external.py later-source.csv
python release_analysis.py later-source.csv
python build_dashboard.py
python -m unittest -v test_release.Release.test_release_metrics
```

Use a fresh checkout for refits. The public folder includes aggregates, source and offline HTML. The commands above regenerate the external and calibration ledgers locally. The following rebuilds the historical reference with Node, verifies the exact V1 prediction ledger hash, refits all ten candidates and checks their scores against the published metrics:

```text
python rebuild_public.py DE.csv
```

The complete local release includes the sealed V1 ZIP and V1.1A ledgers. To verify them without refitting, run the following from the project root:

```text
python -m unittest discover -s V11A -v
python -m unittest -v test_release
node test_browser.cjs
```

The browser test requires Playwright available to Node and Google Chrome installed. The accepted V11A/REPRODUCE.md documents the optional Streamlit command. The public checkout excludes hourly ledgers, market source files and raw observations. Local release_results/evaluation.csv records each observed price, previous-day forecast, accepted Ridge forecast and interval endpoints. calibration.csv retains the 2021 residuals. Release-level timing and working set appear in summary.json. Historical per-experiment JSON records include model settings, checksums, metrics and cost.

## Study and interview notes

Be prepared to reconstruct the previous-day comparator around a clock change, explain why scalers fit inside each training window, and distinguish an independent **period** from independent hourly errors. Work through the quantile rank and interval score for a missed endpoint. Use the demand-only and renewables-only ablations to explain the difference between incremental predictive information and a causal market effect.
