"""Build a portable offline view of all 2017 candidate ledgers."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

def summarize(path):
    frame = pd.read_csv(path, parse_dates=[0])
    date = frame.iloc[:,0]
    frame["error"] = frame.forecast-frame.actual
    frame["absolute"] = frame.error.abs()
    frame["hour"] = date.dt.hour
    frame["month"] = date.dt.strftime("%Y-%m")
    frame["regime"] = "Ordinary"
    frame.loc[frame.actual<0,"regime"]="Negative"
    frame.loc[frame.actual>72.83,"regime"]="Spike"
    sections = []
    for field in ("hour","month","regime"):
        group = frame.groupby(field).agg(hours=("actual","size"),mae=("absolute","mean"),bias=("error","mean")).round(3).reset_index(names="segment")
        group.insert(0,"dimension",field)
        sections.append(group)
    return pd.concat(sections,ignore_index=True)

def main():
    tables = []
    for path in sorted((ROOT/"results").glob("*.csv")):
        table = summarize(path)
        table.insert(0,"model",path.stem)
        tables.append(table)
    data = pd.concat(tables)
    data.to_csv(ROOT/"diagnostics.csv",index=False)
    template = (ROOT/"dashboard.template").read_text(encoding="utf8")
    (ROOT/"Dashboard.html").write_text(template.replace("__DATA__",data.to_json(orient="records")),encoding="utf8")

if __name__=="__main__":
    main()
