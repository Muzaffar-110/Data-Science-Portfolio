"""Plot accepted aggregate scores. An optional verified Ridge ledger stays local."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/v1_1a"
OUT = ROOT / "charts"
COLORS = ["#87939d", "#af783d", "#32777b", "#294868"]
NAMES = ["Previous day", "Previous week", "Wide Ridge", "LEAR-style Lasso"]

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def figure(title, subtitle):
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.subplots_adjust(left=.16, right=.96, top=.78, bottom=.16)
    fig.text(.055, .92, title, fontsize=18, weight="bold", color="#203444")
    fig.text(.055, .845, subtitle, fontsize=10, color="#465b68")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e2e7ea")
    return fig, ax

def save(fig, name):
    fig.savefig(OUT / (name+".png"), dpi=180, metadata={"Software":"Matplotlib"})
    plt.close(fig)

def bars(title, subtitle, values, labels, name):
    fig, ax = figure(title, subtitle)
    bars = ax.bar(labels, values, color=COLORS)
    ax.bar_label(bars, fmt="%.2f", padding=4)
    ax.set_ylim(0, max(values)*1.19)
    ax.set_ylabel("MAE (EUR/MWh)")
    save(fig, name)

def main(ledger=None):
    OUT.mkdir(exist_ok=True)
    summary = load(ROOT/"results/2022/summary.json")
    records = [summary["daily_persistence"]] + [load(MODEL/"external_2022"/(k+".json")) for k in ("weekly_naive","ridge_wide","lear")]
    bars("Day-ahead forecast accuracy", "Germany–Luxembourg · 2022 · 8,760 hourly prices", [r["overall"]["mae"] for r in records], NAMES, "model_comparison")
    scores = [load(MODEL/"results"/("ridge-"+k+".json"))["overall"]["mae"] for k in ("prices","load","renewables","both")]
    bars("What did archived fundamentals add?", "German benchmark · 2017 · compact Ridge with identical training windows", scores, ["Prices + calendar","+ load","+ renewables","+ both"], "feature_ablation")
    fig, ax = figure("Forecast errors by price regime", "Germany–Luxembourg · 2022 · spikes above 292 EUR/MWh")
    x = np.arange(3)
    for i,(r,label,color) in enumerate(zip(records,NAMES,COLORS)):
        ax.bar(x+(i-1.5)*.19,[r[g]["mae"] for g in ("overall","negative","spike")],.18,label=label,color=color)
    ax.set_xticks(x,["All hours (8,760)","Negative (69)","Spikes (2,486)"])
    ax.set_ylabel("MAE (EUR/MWh)")
    ax.legend(ncols=2,frameon=False,fontsize=9)
    save(fig,"error_by_regime")
    fig, ax = figure("How often did the intervals cover the price?", "Wide Ridge · 2022 · calibration on October–December 2021 errors")
    for i,(key,label) in enumerate([("pooled","Pooled calibration"),("hourly","By delivery hour")]):
        vals = [100*summary["intervals"][key][g]["coverage"] for g in ("all","negative","spike")]
        b=ax.bar(x+(i-.5)*.32,vals,.31,color=COLORS[i+2],label=label)
        ax.bar_label(b,fmt="%.1f",padding=3)
    ax.axhline(90,color="#a36329",ls="--",lw=1,label="90% target")
    ax.set(ylim=(0,108),ylabel="Empirical coverage (%)")
    ax.set_xticks(x,["All hours","Negative prices","Price spikes"])
    ax.legend(ncols=3,loc="lower center",facecolor="white",framealpha=1,fontsize=9)
    save(fig,"interval_coverage")
    with (MODEL/"diagnostics.csv").open() as f:
        rows=[r for r in csv.DictReader(f) if r["model"]=="lear-both"]
    fig, a = figure("When were the largest errors?", "Conditional LEAR-style Lasso · 2017 German benchmark · fixed CET")
    a.remove()
    axes = fig.subplots(1,2,sharey=True)
    for ax,dim,label in zip(axes,["month","hour"],["Month in 2017","Delivery hour"]):
        group=sorted((r for r in rows if r["dimension"]==dim),key=lambda r:int(r["segment"].split("-")[-1]))
        xx=[int(r["segment"].split("-")[-1]) for r in group]
        ax.plot(xx,[float(r["mae"]) for r in group],color=COLORS[2],marker="o",ms=3)
        ax.set(xlabel=label,ylim=(0,10))
        ax.set_xticks([1,3,6,9,12] if dim=="month" else [0,6,12,18,23])
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
    axes[0].set_ylabel("MAE (EUR/MWh)")
    save(fig,"error_by_month_and_hour")
    if ledger:
        import pandas as pd
        if hashlib.sha256(ledger.read_bytes()).hexdigest()!=records[2]["ledger"]:
            raise ValueError("Expected the accepted 2022 wide Ridge ledger")
        df=pd.read_csv(ledger,parse_dates=[0]).set_index("delivery_fixed_CET")
        # First complete Monday–Sunday of 2022 on the fixed CET ledger clock.
        week=df.loc["2022-01-03":"2022-01-09"]
        assert len(week)==168
        fig,ax=figure("Actual and forecast day-ahead prices","Wide Ridge · 3–9 January 2022 · first complete Monday–Sunday · fixed CET")
        q=summary["pooled_radius"]
        ax.fill_between(week.index,week.forecast-q,week.forecast+q,color="#dce9ed",label="Nominal 90% interval")
        ax.plot(week.index,week.actual,color=COLORS[3],label="Observed")
        ax.plot(week.index,week.forecast,color=COLORS[1],label="Forecast")
        import matplotlib.dates as md
        ax.xaxis.set_major_formatter(md.DateFormatter("%d %b"))
        ax.set_ylabel("Price (EUR/MWh)")
        ax.legend(fontsize=9,ncols=3)
        save(fig,"actual_vs_predicted")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ridge-ledger",type=Path)
    main(parser.parse_args().ridge_ledger)
