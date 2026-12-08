"""Fixed candidates on an earlier, disjoint market period. Run after V1.1A tests."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, Lasso
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from benchmark import ROOT, DATA_HASH, design, digest, metrics, read_data, schedule


def run(source):
    data, dates = read_data(source)
    first = dates.get_loc("2014-10-01")
    end = dates.get_loc("2014-12-25")
    # Exclude even the lagged feature history of the earliest 2017 training row.
    assert end <= schedule(dates)[0][0].start - 7
    assert first - 730 - 7 >= 0
    target = data[first:end, :, 0].ravel()
    grid = pd.date_range(dates[first], periods=len(target), freq="h")
    cuts = [first] + [i for i in range(first+1,end) if dates[i].weekday()==0] + [end]
    out = ROOT / "temporal"
    out.mkdir(exist_ok=True)
    for track in ("prices","both"):
        features = design(data, dates, track, True)[0]
        for model in ("ridge_wide","lear"):
            stem = out / f"{model}-{track}"
            pred = np.empty((end-first,24))
            for a,b in zip(cuts,cuts[1:]):
                for hour in range(24):
                    reg = Ridge(alpha=10) if model=="ridge_wide" else Lasso(alpha=.35,max_iter=10000,tol=.0001)
                    fit = make_pipeline(StandardScaler(),reg)
                    fit.fit(features[a-730:a],data[a-730:a,hour,0])
                    pred[a-first:b-first,hour] = fit.predict(features[a:b])
            table = pd.DataFrame(dict(delivery_fixed_CET=grid,actual=target,forecast=pred.ravel()))
            assert np.isfinite(pred).all() and len(table)==2040
            csv = stem.with_suffix(".csv")
            table.to_csv(stem.with_suffix(".tmp"), index=False)
            stem.with_suffix(".tmp").replace(csv)
            loaded = pd.read_csv(csv)
            scores = metrics(loaded.actual.to_numpy(),loaded.forecast.to_numpy())
            record = dict(overall=scores, data=DATA_HASH, ledger=digest(csv), code=digest(__file__),
                          benchmark=digest(ROOT/"benchmark.py"), first=str(grid[0]), last=str(grid[-1]))
            for label,mask in [("negative",target<0),("spike",target>np.quantile(data[:first,:,0],.99,method="inverted_cdf"))]:
                record[label]=metrics(target[mask],pred.ravel()[mask])
            record["spike_threshold"]=float(np.quantile(data[:first,:,0],.99,method="inverted_cdf"))
            stem.with_suffix(".tmp").write_text(json.dumps(record,indent=2))
            stem.with_suffix(".tmp").replace(stem.with_suffix(".json"))
            print(stem.name,scores,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    with threadpool_limits(1):
        run(parser.parse_args().source)
