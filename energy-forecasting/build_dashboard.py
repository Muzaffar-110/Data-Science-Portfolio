"""Render the offline release dashboard using aggregate files only."""
import json
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent
def fmt(x):
    return f"{x:,.2f}"
def table(headers,rows):
    return "<table><thead><tr>"+"".join("<th>"+escape(h)+"</th>" for h in headers)+"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+escape(str(v))+"</td>" for v in row)+"</tr>" for row in rows)+"</tbody></table>"
def main():
    summary=json.loads((ROOT/"release_results/summary.json").read_text())
    points=[]
    for label,stem in [("Previous week","weekly_naive"),("Previous day",None),("Wide Ridge","ridge_wide"),("LEAR-style","lear")]:
        record=json.loads((ROOT/f"V11A/external_2022/{stem}.json").read_text()) if stem else summary["daily_persistence"]
        points.append([label]+[fmt(record[group][metric]) for group,metric in [("overall","mae"),("overall","rmse"),("overall","bias"),("negative","mae"),("spike","mae")]])
    section=table(["Forecast","MAE","RMSE","Bias","Negative MAE","Spike MAE"],points)
    intervals=[]
    for method,groups in summary["intervals"].items():
        for group,m in groups.items():
            intervals.append([method,group,m["n"],f"{m['coverage']:.1%}",fmt(m["width"]),fmt(m["interval_score"])])
    other=table(["Calibration","Hours selected","Count","Coverage","Mean width","Interval score"],intervals)
    text="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Day-ahead electricity price forecasts</title>
<style>body{max-width:960px;margin:5vh auto;padding:0 20px 50px;font:16px/1.55 system-ui;color:#183539;background:#f7f6f2}h1{font:clamp(32px,6vw,58px)/1 Georgia;max-width:700px}h2{font:30px Georgia}nav{display:flex;gap:1em;flex-wrap:wrap}a{color:#005e63}section{overflow:auto;padding:12px 0}table{border-collapse:collapse;background:white;width:100%}td,th{padding:9px;text-align:right;border-bottom:1px solid #d5dedc}td:first-child,th:first-child{text-align:left}small{letter-spacing:.1em}</style>
<small>QUANTITATIVE ENERGY RESEARCH</small><h1>German day-ahead electricity prices</h1><nav><a href="#points">2022 forecasts</a><a href="#intervals">Uncertainty</a><a href="V11A/Dashboard.html">Explore 2017 by hour, month and regime →</a></nav>
<section id="points"><h2>How much did the models improve on persistence?</h2><p>8,760 DE-LU delivery hours in 2022. All errors in EUR/MWh. Positive bias means overprediction. The previous day uses the same Berlin delivery slot.</p>POINTS<p>Negative prices fell below zero (69 hours). Spikes exceeded the pre-2022 threshold of €292/MWh (2,486 hours).</p></section>
<section id="intervals"><h2>How often did a 90% range contain the clearing price?</h2><p>Symmetric ranges around wide Ridge use only 2021 calibration errors. A lower interval score rewards narrow ranges and penalizes missed prices.</p>INTERVALS<p>Coverage fell below the nominal level during negative-price hours. The small sample and dependence between adjacent hours limit precision.</p></section></html>"""
    (ROOT/"Dashboard.html").write_text(text.replace("POINTS",section).replace("INTERVALS",other),encoding="utf8")
if __name__=="__main__":
    main()
