# V1.1A benchmark

This directory contains the accepted model implementations, fixed settings, aggregate score records, diagnostics and checksum metadata for the 2017 German benchmark and later temporal checks.

Open the project-level [Electricity Price Forecasting dashboard](../../Dashboard.html), [research findings](../../docs/findings.md), and the detailed [2017 model comparison](REPORT.md). Reproduction instructions and test availability are in the project-level [setup guide](../../docs/setup.md).

The benchmark compares compact Ridge, wide Ridge, LEAR-style Lasso and LightGBM with price-only and archived-fundamental input tracks. Settings were fixed before the 2017 results were compared. Aggregate JSON records preserve input/code checksums, scores, model settings and measured resource use. The original full-bundle hashes remain in [original_bundle_manifest.json](original_bundle_manifest.json); the current [manifest.json](manifest.json) covers the unchanged artifacts published in this folder.

The public repository excludes the original V1 ZIP and hourly prediction ledgers. Do not infer that the complete local-bundle tests can run from this public folder alone.
