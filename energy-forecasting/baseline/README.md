# V1 baseline

This folder contains the original V1 forecasting engine and its numerical tests. The separate V1 archive and trained replay outputs are not included in the public repository.

With Node.js 24, run the tests:

```sh
node --test test.js
```

To reproduce the historical evaluation, acquire the German day-ahead benchmark from [Zenodo record 4624805](https://zenodo.org/records/4624805), verify its documented SHA-256 in the [setup guide](../docs/setup.md), then run:

```sh
node engine.js replay DE.csv results
```

The replay writes its model, per-hour predictions and metrics to the chosen results directory. The input archive’s original package metadata was not independently checksummed during this build; the accepted V1.1A research results and their historical checksums are documented under [models/v1_1a](../models/v1_1a/README.md).

The benchmark uses hourly German market data in fixed CET. It is a retrospective historical model, not a live-market adapter. Archived load and renewable forecasts have unverified publication timestamps and uncertain geographic alignment. Forecast scores do not establish trading profitability or operational availability.
