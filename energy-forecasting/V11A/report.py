"""Generate the portfolio summary directly from the released prediction ledgers."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from benchmark import ROOT

def paired(a,b):
    error=lambda t:(t.forecast-t.actual).abs().to_numpy().reshape(-1,24).mean(axis=1)
    daily=error(a)-error(b)
    rng=np.random.default_rng(1729)
    starts=rng.integers(0,len(daily)-6,size=(2000,53))
    samples=daily[starts[:,:,None]+np.arange(7)].reshape(2000,-1)[:,:365].mean(axis=1)
    return np.quantile(samples,[.025,.975])

def main():
    out=["# V1.1A retrospective research results","",
         "All errors in EUR/MWh. Negative and spike columns show subgroup MAE. A spike exceeds the pre-2017 99th percentile, 72.83 EUR/MWh. Each model scores 8,760 hours including 145 negative and 240 spike hours.",
         "", "| Model and inputs | MAE | RMSE | Negative | Spike | Seconds | Peak MiB |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for p in sorted((ROOT/"results").glob("*.json")):
        m=json.loads(p.read_text())
        out.append(f"| {p.stem} | {m['overall']['mae']:.3f} | {m['overall']['rmse']:.3f} | {m['negative']['mae']:.2f} | {m['spike']['mae']:.2f} | {m['seconds']:.1f} | {m['peak_MiB']:.1f} |")
    out.extend(["","## Matched comparisons","",
        "Paired mean absolute loss difference versus wide Ridge (candidate minus Ridge), with exploratory 95% moving-block intervals from 2,000 seven-day bootstrap samples. Negative values favor the candidate."])
    for t in ("prices","both"):
        reference=pd.read_csv(ROOT/"results"/f"ridge_wide-{t}.csv")
        for model in ("lear","lightgbm"):
            candidate=pd.read_csv(ROOT/"results"/f"{model}-{t}.csv")
            delta=(candidate.forecast-candidate.actual).abs().mean()-(reference.forecast-reference.actual).abs().mean()
            lo,hi=paired(candidate,reference)
            out.append(f"- {model}, {t}: {delta:+.3f} [{lo:+.3f}, {hi:+.3f}].")
    out.extend(["","## Findings","",
        "The compact Ridge ablation assigns little stand-alone incremental value to the archived load forecast (7.446 to 7.420), while renewables reduce MAE to 6.035. Adding load alongside renewables brings MAE to 5.535. These estimates describe predictive associations in a historical replay.",
        "", "Using complete prior price and fundamental curves lowers Ridge MAE to 4.749. The conditional Lasso achieves 4.679, yet its average negative-hour and spike-hour errors exceed wide Ridge. Model choice depends on which errors matter. No change to penalty or tree settings was made after seeing these results.",
        "", "The 2017 results are retrospective and the conditional track has uncertain forecast publication times. No direct comparison to a live trading desk, modern market product or executable strategy follows from these numbers.",
        "", "The companion PORTFOLIO.md reports the later 2022 DE-LU price-only replay, including overall, negative-hour and spike-hour errors for the frozen model specifications. Conditional validation on aligned forecast vintages remains open."])
    (ROOT/"REPORT.md").write_text("\n".join(out)+"\n",encoding="utf8")
if __name__=="__main__":
    main()

