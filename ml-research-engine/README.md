# ML Research Engine

Can development-set diagnostics help choose a classifier under a small training budget? This offline Python project compares a rule-based selector with random search and fixed baselines. It records the data split, candidate decisions, predictions and completed fits in SQLite. The portfolio edition uses the original V1.0 RC1 engine.

## Results

Fixed logistic regression achieved the **lowest mean log loss with three fits**. Adaptive selection beat equal-budget random search on all three datasets. Its largest gain came on Wine, where it blended nearest neighbours with a logistic model using pairwise features.

| Approach | Mean log loss ↓ | Fits |
|---|---:|---:|
| Fixed logistic regression | **0.07202** | 3 |
| Adaptive selection | 0.07477 | 25 |
| Fixed histogram boosting | 0.07755 | 3 |
| Equal-budget random search | 0.09652 | 24 |
| Class prior | 1.34899 | 3 |

![Held-out loss on Wine, WDBC and Digits and total fits for three approaches](results/benchmark.svg)

Each dataset counts equally in the mean. Search methods had identical caps and promotion rules. The adaptive Wine blend required one extra final fit. The mean gain of 0.02175 over random search cleared the registered 0.01 threshold. All three paired 95% bootstrap intervals included zero. These estimates describe one seed and one stratified split per dataset. They do not establish performance on new competitions, a Kaggle medal advantage or production readiness.

## How it works

```mermaid
flowchart TD
    A[Numeric data and configuration] --> B[Stratified split]
    B --> C[Development rows]
    C --> D[Diagnostic fit and candidate screening]
    C --> E[Fixed baselines]
    D --> F[Promote two and test a blend]
    F --> G[Freeze choices]
    E --> G
    B --> H[Reserved rows]
    G --> I[Score predictions]
    H --> I
    I --> J[SQLite evidence and summary]
```

The six candidate families cover regularised logistic regression, PCA, pairwise features, nearest neighbours, random forests and histogram boosting. Both searches screen four candidates and promote two. The adaptive selector uses measured diagnostics and reviewed method cards stored locally. It performs no online research.

## Run the benchmark

From `ml-research-engine`, create a Python 3.12 environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux or macOS. Then run:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python research.py benchmark --work work
python research.py verify --work work
python results/plot.py
```

The benchmark loads Wine, Wisconsin Diagnostic and Digits from scikit-learn. No data download or account is needed after installation. [Configuration](config/benchmark.json) fixes seed 52019, reserves 25% of rows, and caps each dataset and approach at 11 fits, one thread, 180 seconds and 900 MiB of sampled worker memory. Keep it unchanged for comparisons with RC1. A completed run writes `work/summary.md` and `work/evidence.sqlite`. Repeating the same command in the same environment reuses verified fits.

## Try a local CSV

Run `python examples/rehearse.py demo` with a fresh destination. The example generates labelled numeric training rows, a separate inference CSV and their manifests. It runs model selection and writes class probabilities to `demo/probabilities.csv`. Use [the fixture](examples/make_fixture.py) for the exact input format, including row IDs, ordered features, target, source, licence and file hashes. Use only data you have permission to process. Grouped observations and time series require a different validation design.

## Evidence and scope

[Benchmark data](results/benchmark.csv) contains scores independently recalculated from RC1's saved probabilities and fit counts from its resource records. [The verification script](results/independent_check.py) checks row alignment, fit partitions, promotion decisions and log loss against a benchmark evidence store. Run `python results/independent_check.py work` after the benchmark. See the [frozen protocol](docs/PREREGISTRATION.md) and [dataset and method credits](docs/SOURCES.md).

The original release archive has SHA-256 `a784b2b7f4ad553db9f218476ef84d70ef9096616aac9c22cd536d6eed2730c0`. This edition preserves the runtime source and corrects SQLite cleanup timing in one Windows test. Historical replay commands require the separate V0.6 archive, which is outside this project's scope.

