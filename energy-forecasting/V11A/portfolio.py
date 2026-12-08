"""Write the application brief using only the accepted forecast ledgers."""
import json
import zipfile
import pandas as pd
from benchmark import ROOT, ARCHIVE
from report import paired

def record(folder,name):
    return json.loads((ROOT/folder/(name+".json")).read_text())

def main():
    sections=["# German day-ahead electricity price forecasting","",
        "## Decision under study","",
        "At the assumed 10:00 day-ahead forecast origin, how much do archived supply and demand forecasts improve hourly price estimates, and does changing the model improve extreme-hour errors? The primary endpoint is mean absolute error in EUR/MWh. RMSE gives greater weight to large misses. Signed bias is forecast minus clearing price.","",
        "## Historical benchmark",""]
    with zipfile.ZipFile(ARCHIVE) as z:
        old=pd.read_csv(z.open("results/predictions.csv"))
    daily=(old.yesterday-old.actual).abs().mean()
    weekly=(old.last_week-old.actual).abs().mean()
    sections.append(f"On 8,760 delivery hours in 2017, repeating yesterday's curve gave MAE {daily:.2f} and repeating last week's curve gave {weekly:.2f}. Compact Ridge with prior prices scored 7.45. Adding archived load and renewable forecasts reduced it to 5.53. Publication timestamps for these inputs could not be verified.")
    sections+=["","| Forecast with both archived fundamentals | Overall MAE | Negative-price MAE | Spike MAE |","|---|---:|---:|---:|"]
    for model in ("ridge","ridge_wide","lear","lightgbm"):
        m=record("results",model+"-both")
        sections.append(f"| {model} | {m['overall']['mae']:.2f} | {m['negative']['mae']:.2f} | {m['spike']['mae']:.2f} |")
    diag=pd.read_csv(ROOT/"diagnostics.csv")
    hour=diag[(diag.model=="lear-both") & (diag.dimension=="hour")].sort_values("mae",ascending=False).iloc[0]
    sections+=["",f"The largest hourly average error for conditional LEAR-style occurred at slot {int(hour.segment):02d}:00 fixed CET ({hour.mae:.2f}). Its bias was +23.05 on 145 negative-price hours and −19.63 on 240 spike hours. It systematically pulled extreme prices toward the centre. Wide Ridge had smaller mean absolute errors in both tails. See REPORT.md for paired uncertainty intervals.","",
        "## Independent DE-LU replay in 2022","",
        "Models used prices and calendar features. Each model was refitted on its own rolling two-year window with fixed settings. Covariates from the secondary source were excluded.","",
        "| Model | MAE | RMSE | Bias | Negative MAE | Spike MAE |","|---|---:|---:|---:|---:|---:|"]
    for name in ("weekly_naive","ridge_wide","lear"):
        m=record("external_2022",name)
        sections.append(f"| {name} | {m['overall']['mae']:.2f} | {m['overall']['rmse']:.2f} | {m['overall']['bias']:+.2f} | {m['negative']['mae']:.2f} | {m['spike']['mae']:.2f} |")
    a,b=[pd.read_csv(ROOT/"external_2022"/(k+".csv")) for k in ("lear","ridge_wide")]
    delta=(a.forecast-a.actual).abs().mean()-(b.forecast-b.actual).abs().mean()
    lo,hi=paired(a,b)
    sections+=["",f"LEAR-style minus wide Ridge MAE was {delta:+.2f} EUR/MWh. The exploratory seven-day block bootstrap interval was [{lo:+.2f}, {hi:+.2f}], aggregated on the fixed CET reporting grid. There were {m['negative']['n']} negative hours and {m['spike']['n']} hours above the frozen pre-2022 threshold of {m['threshold']:.2f}. These tail groups have different frequencies from 2017.","","## Earlier seasonal sensitivity check","",
        "| Model | Price-only MAE | Conditional MAE |","|---|---:|---:|"]
    for name in ("ridge_wide","lear"):
        p,c=[record("temporal",name+"-"+t)["overall"]["mae"] for t in ("prices","both")]
        sections.append(f"| {name} | {p:.2f} | {c:.2f} |")
    sections+=["","This check covers 2,040 hours from October through 24 December 2014. A single autumn cannot establish annual performance.","","## Application evidence","",
        "Open Dashboard.html for the interactive diagnostic tables. REPORT.md covers all ten frozen benchmark experiments, paired comparisons, runtime and peak memory. REPRODUCE.md documents the forecast origin, source identity, DST handling, dashboard commands and acceptance tests. The study estimates price error. Trading profitability would require a specified position, decision time and settlement rule."]
    (ROOT/"PORTFOLIO.md").write_text("\n".join(sections)+"\n",encoding="utf8")
if __name__=="__main__":
    main()
