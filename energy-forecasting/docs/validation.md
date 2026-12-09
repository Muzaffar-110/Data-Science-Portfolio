# Validation and limitations

## Public project checks

The public tests verify the current dashboard data against the published aggregate JSON, verify the public checksum manifest and check local Markdown links. Run them from the project directory:

```sh
python -m unittest discover -s tests -v
```

The browser test checks the actual offline dashboard in Chrome. It exercises section navigation, model and period filters, row counts and page errors; it captures three dashboard states. It requires Playwright and Chrome:

```sh
node tests/test_browser.cjs
```

Synthetic leakage and chronological schedule tests are in `models/v1_1a/test_benchmark.py` and `test_origin.py`. They can run from the public checkout after installing the pinned model dependencies. Tests that compare against accepted hourly ledgers or the original V1 ZIP require the complete local research bundle; see [setup](setup.md).

The 2022 metric test runs only after `src/release_analysis.py` has regenerated the local calibration and evaluation CSVs. The aggregate score JSON remains available in the public repository.

## Checks for this release

The public checksum, dashboard metric, Markdown link and release-summary checks ran locally, along with the seven V1 numerical tests. Two V1 checks and the 2022 ledger test require local outputs. The original ZIP and accepted hourly ledgers were unavailable for the full-bundle tests.

The pinned Python packages could not be installed because PyPI was unreachable. The V1.1A model tests stopped at the scikit-learn import. The dashboard overview rendered in Chrome, and a separate JavaScript check exercised the navigation and filters. The Playwright test did not complete in this environment because access to the local dashboard URL was restricted.

## Scientific limits

- The 2017 benchmark is retrospective. The archived load and renewable forecasts have unverified issue timestamps; their geography is not sufficient to establish national residual demand.
- The 2022 study is a historical DE-LU replay with rolling refits. It is not a prospective holdout and uses a secondary source without row-level imputation flags or publication-vintage history.
- Hourly errors are serially dependent. Block-bootstrap intervals are exploratory and do not establish generalization.
- Empirical 90% intervals approached nominal annual coverage but under-covered negative and spike hours. They do not provide a coverage guarantee.
- The project does not evaluate trading positions, transaction costs, profitability or live forecast availability.

The dashboard uses published aggregate evidence. It does not imply access to withheld hourly ledgers or raw market data.
