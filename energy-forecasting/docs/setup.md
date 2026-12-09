# Setup and reproduction

## Requirements

- Node.js 24 for the V1 baseline checks, dashboard builder and optional browser test.
- Python 3.12 with the pinned packages in `models/v1_1a/requirements.txt` for model analysis.
- Playwright for Node and Chrome only for the interactive browser test and screenshot capture.

From the project directory, rebuild the offline dashboard and run the V1 baseline tests:

```sh
node src/build_dashboard.mjs
node --test baseline/test.js
```

The public V1 test run checks seven data-independent behaviors and skips two checks that require the separate packaged model and prediction ledger, which are not published.

## Public-checkout checks

The public repository includes aggregate results and source code. It omits raw market observations, the original V1 archive and accepted per-hour prediction ledgers. The checks that need only published files are:

```sh
python -m unittest discover -s tests -v
```

For real browser interaction checks and fresh screenshots, install Playwright for Node with Chrome available, then run:

```sh
npm install --no-save --package-lock=false playwright
node tests/test_browser.cjs
```

This test checks navigation, model and time-period filters, 2022 comparisons, interval summaries and browser errors. It writes captures to `screenshots/`.

The synthetic chronological and leakage checks use the pinned model dependencies. Run them from `models/v1_1a/`:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_benchmark.Audit.test_future_mutation test_benchmark.Audit.test_schedule test_benchmark.Audit.test_metrics_fixture test_origin
```

## Rebuild the 2017 benchmark

Download `DE.csv` from [Zenodo](https://zenodo.org/records/4624805). The accepted file has SHA-256 `e421cf4eb160cecfec6c7c8222e7168b3c751d0dd6771ba21401784f3f2a4565`. With the model dependencies installed, run `python src/rebuild_public.py DE.csv` from the project directory to reconstruct the V1 ledger and compare all ten 2017 specifications with the published scores. Outputs go to `results/rebuilt/`.

## Rebuild the 2022 evaluation

Use a disposable checkout for this replay. The original scripts regenerate the local JSON summaries alongside the hourly ledgers. Recorded runtime can differ. From the project directory with the model dependencies installed, run

```sh
python models/v1_1a/fetch_external.py later-source.csv
python models/v1_1a/external.py later-source.csv
python src/release_analysis.py later-source.csv
node src/build_dashboard.mjs
python -m unittest -v tests.test_release.Release.test_regenerated_2022_metrics
```

The analysis writes local calibration and evaluation ledgers under `results/2022/`. The metric test skips when those ledgers have not been generated.

## Complete local research bundle

The public checkout does not contain `models/v1_1a/benchmark/Energy_Forecasting_Model_V1.zip` or the accepted hourly CSV ledgers. The full original checksum inventory is preserved in `models/v1_1a/original_bundle_manifest.json`. Tests that read those files require the complete local research bundle:

- `test_benchmark.Audit.test_immutable_reference` and `test_benchmark.Audit.test_experiments_and_slices`
- `test_portfolio.PortfolioAudit.test_temporal_ledgers`
- Byte-for-byte checks of the original packaged V1 archive

The temporal ledger check can also run after regenerating both sets of hourly forecasts.

## Sources and licensing

The 2017 benchmark is attributed to Lago, Marcjasz, De Schutter and Weron, *Applied Energy* 293 (2021), 116983 ([paper](https://doi.org/10.1016/j.apenergy.2021.116983); [Zenodo record 4624805](https://zenodo.org/records/4624805)). The Zenodo record uses an “Other (Open)” designation for a benchmark compiled from external market sources. This project does not redistribute the raw benchmark; acquire it from the record and follow the terms of its original sources. Verify the documented SHA-256 before use. The original V1 implementation and its data-validation notes are in [baseline](../baseline/README.md).

The 2022 DE-LU price series is the pinned [SMARD-derived export](https://github.com/NamanSantoki/smard-price-analysis), not an official SMARD feed. SMARD requests attribution as “Bundesnetzagentur | SMARD.de” for its CC BY 4.0 downloadable data and notes that wholesale-price licensing is under review ([SMARD data-use terms](https://www.smard.de/en/datennutzung)). The project does not redistribute raw prices. Check the official terms and the secondary source before any further redistribution. The export describes short-gap interpolation but provides no row-level imputation flags or publication vintages.

Model settings and accepted scores are unchanged by this cleanup.
