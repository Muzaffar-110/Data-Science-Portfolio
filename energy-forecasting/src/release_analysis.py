"""Release additions. Accepted forecast files are inputs only."""
import json
import sys
import time
from datetime import timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "v1_1a"
sys.path.insert(0, str(MODEL))
from benchmark import design, digest, metrics, peak_mb
from external import prices

def radius(errors):
    rank = min(len(errors), int(np.ceil(.9 * (len(errors) + 1))))
    return float(np.sort(errors)[rank - 1])

def main(source):
    started = time.perf_counter()
    out = ROOT / "results" / "2022"
    out.mkdir(exist_ok=True)
    series, fingerprint = prices(source)
    local = series.index.tz_localize(timezone(timedelta(hours=1))).tz_convert("Europe/Berlin")
    frame = pd.DataFrame(dict(day=local.tz_localize(None).normalize(), hour=local.hour, actual=series.values),index=series.index)
    curves = frame.pivot_table(index="day",columns="hour",values="actual").interpolate(axis=1)
    dates = curves.index
    data = curves.to_numpy()[:,:,None]
    features = design(data, dates, "prices", True)[0]
    start, stop = dates.get_loc("2021-10-01"), dates.get_loc("2022-01-01")
    cuts = [start]+[i for i in range(start+1,stop) if dates[i].weekday()==0]+[stop]
    forecasts = np.empty((stop-start,24))
    for a,b in zip(cuts,cuts[1:]):
        for h in range(24):
            estimator=make_pipeline(StandardScaler(),Ridge(alpha=10))
            estimator.fit(features[a-730:a],data[a-730:a,h,0])
            forecasts[a-start:b-start,h]=estimator.predict(features[a:b])
    cal=frame[(frame.day>=dates[start]) & (frame.day<dates[stop])].copy()
    cal["forecast"]=forecasts[dates.get_indexer(cal.day)-start,cal.hour]
    cal["error"]=(cal.actual-cal.forecast).abs()
    cal.to_csv(out/"calibration.csv",index_label="delivery_fixed_CET")
    pooled=radius(cal.error)
    hourly=cal.groupby("hour").error.apply(radius)
    test=frame.loc["2022"].copy()
    ridge=pd.read_csv(MODEL/"external_2022/ridge_wide.csv",index_col=0,parse_dates=True)
    assert ridge.index.equals(test.index)
    np.testing.assert_array_equal(test.actual,ridge.actual)
    test["ridge"]=ridge.forecast
    test["previous_day"]=data[dates.get_indexer(test.day)-1,test.hour,0]
    summary=dict(source=fingerprint,calibration_hours=len(cal),pooled_radius=pooled,hourly_radius=hourly.to_dict())
    for name in ("overall","negative","spike"):
        mask={"overall":test.actual.notna(),"negative":test.actual<0,"spike":test.actual>292}[name]
        summary.setdefault("daily_persistence",{})[name]=metrics(test.actual[mask],test.previous_day[mask])
    for method,width in [("pooled",pooled),("hourly",test.hour.map(hourly))]:
        lo,hi=test.ridge-width,test.ridge+width
        test[method+"_lo"],test[method+"_hi"]=lo,hi
        for key,mask in [("all",test.actual.notna()),("negative",test.actual<0),("spike",test.actual>292)]:
            y,l,u=test.actual[mask],lo[mask],hi[mask]
            score=(u-l)+20*((l-y).clip(lower=0)+(y-u).clip(lower=0))
            summary.setdefault("intervals",{}).setdefault(method,{})[key]=dict(n=len(y),coverage=float(((l<=y)&(y<=u)).mean()),width=float((u-l).mean()),interval_score=float(score.mean()))
    test.to_csv(out/"evaluation.csv",index_label="delivery_fixed_CET")
    summary.update(seconds=time.perf_counter()-started,peak_MiB=peak_mb())
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
if __name__=="__main__":
    with threadpool_limits(1):
        main(Path(sys.argv[1]))

