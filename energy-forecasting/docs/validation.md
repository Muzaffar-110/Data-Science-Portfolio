# Validation

The public checks verify published checksums, the release summary, local Markdown links and seven numerical properties of the original V1 implementation. With the model dependencies installed, the synthetic tests check the rolling training schedule and whether unavailable observations can affect forecasts. See [setup](setup.md) for commands.

The ledger checks reconcile 2017 model scores and temporal results with their hourly predictions. The 2022 release test checks date alignment, prior-day forecasts, calibration chronology, interval endpoints and subgroup metrics. The full benchmark comparison also requires the original V1 ZIP. These inputs are excluded from Git.

All 21 Python and Node.js checks passed with the original local research bundle, including chronological isolation, file integrity and independent recomputation from hourly ledgers. No models were refitted.

## Scientific limits

- The 2017 benchmark is retrospective. The archived load and renewable forecasts have unverified issue timestamps; their geography is not sufficient to establish national residual demand.
- The 2022 study is a historical DE-LU replay with rolling refits. It is not a prospective holdout and uses a secondary source without row-level imputation flags or publication-vintage history.
- Hourly errors are serially dependent. Block-bootstrap intervals are exploratory and do not establish generalization.
- Empirical 90% intervals approached nominal annual coverage but under-covered negative and spike hours. They do not provide a coverage guarantee.
- The project does not evaluate trading positions, transaction costs, profitability or live forecast availability.
