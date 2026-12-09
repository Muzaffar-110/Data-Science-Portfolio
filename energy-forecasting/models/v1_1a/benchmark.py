"""Retrospective hourly electricity price benchmark. Run each experiment in a fresh process."""
import argparse
import hashlib
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, Lasso
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "benchmark/Energy_Forecasting_Model_V1.zip"
DATA_HASH = "e421cf4eb160cecfec6c7c8222e7168b3c751d0dd6771ba21401784f3f2a4565"
ARCHIVE_HASH = "bec55275e6d0ef437cf1361d6e0f5308d9ed8b760624942226cd512c6eb864c2"
TOL = 1e-8
EXPECTED = {"prices": 7.446021894661275, "load": 7.419609612886356,
            "renewables": 6.035131614793628, "both": 5.534869255116818}
def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read_data(file):
    if digest(file) != DATA_HASH or digest(ARCHIVE) != ARCHIVE_HASH:
        raise ValueError("Unexpected data or V1 archive checksum")
    df = pd.read_csv(file, index_col=0, parse_dates=True)
    expected = pd.date_range("2012-01-09", "2017-12-31 23:00", freq="h")
    if not df.index.equals(expected) or not np.isfinite(df.to_numpy()).all():
        raise ValueError("Incomplete benchmark grid")
    return df.to_numpy().reshape(-1, 24, 3), expected[::24]

def design(data, dates, track, rich):
    """One feature matrix per output hour. Missing past days stay NaN until excluded."""
    def lag(a, k):
        return np.concatenate((np.full_like(a[:k], np.nan), a[:-k]))
    price = data[:, :, 0]
    previous = [lag(price, k) for k in (1, 2, 7)]
    weekday = (dates.day_of_week.to_numpy()+1) % 7
    calendar = np.column_stack([weekday == k for k in range(1,7)])
    cov = [i for i, label in [(1,'load'),(2,'renewables')] if track in (label,'both')]
    if rich:
        blocks = previous + [lag(price,3), calendar]
        for i in cov:
            factors = data[:,:,i]
            blocks.extend([factors,lag(factors,1),lag(factors,7)])
        matrix = np.column_stack(blocks)
        return [matrix]*24
    return [np.column_stack([*(p[:,h] for p in previous),previous[0].mean(axis=1),
                             calendar,*(data[:,h,i] for i in cov)]) for h in range(24)]

def schedule(dates):
    start = dates.searchsorted("2017-01-01")
    stops = [start]+[i for i in range(start+1,len(dates)) if dates[i].weekday()==0]+[len(dates)]
    return [(slice(a-730,a),slice(a,b)) for a,b in zip(stops,stops[1:])]

def metrics(y,p):
    e = p-y
    return dict(n=len(e),mae=float(np.abs(e).mean()),rmse=float(np.sqrt(np.mean(e**2))),bias=float(e.mean()))

def peak_mb():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[("cb",wintypes.DWORD),("faults",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in
                 ("peak","working","peak_paged","paged","peak_nonpaged","nonpaged","pagefile","peak_pagefile")]
        c=Counters()
        c.cb=ctypes.sizeof(c)
        if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(c),c.cb):
            raise OSError("Process memory query failed")
        return c.peak/2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(2**20 if sys.platform=="darwin" else 1024)

def experiment(file,model,track,out):
    start=time.perf_counter()
    data,dates=read_data(file)
    # A common wide design isolates model-family differences for the LEAR/GBM/head-to-head Ridge.
    rich=model!="ridge"
    xs=design(data,dates,track,rich)
    predictions=np.full(data.shape[:2],np.nan)
    for train,test in schedule(dates):
        for h,x in enumerate(xs):
            if model in ("ridge","ridge_wide"):
                estimator=make_pipeline(StandardScaler(),Ridge(alpha=10))
            elif model=="lear":
                estimator=make_pipeline(StandardScaler(),Lasso(alpha=0.35,max_iter=10000,tol=0.0001))
            else:
                from lightgbm import LGBMRegressor
                estimator=LGBMRegressor(n_estimators=60,num_leaves=7,learning_rate=0.05,
                        min_child_samples=25,n_jobs=1,verbosity=-1,random_state=1729,deterministic=True,force_col_wise=True)
            estimator.fit(x[train],data[train,h,0])
            predictions[test,h]=estimator.predict(x[test])
    period=dates.year==2017
    y=data[period,:,0].ravel()
    p=predictions[period].ravel()
    t=pd.date_range("2017-01-01",period.sum()*24*pd.Timedelta(hours=1)+pd.Timestamp("2017-01-01"),freq="h",inclusive="left")
    ledger=pd.DataFrame({"delivery_fixed_CET":t,"actual":y,"forecast":p})
    cutoff=np.quantile(data[~period,:,0],.99,method="inverted_cdf")
    result={key:metrics(y[mask],p[mask]) for key,mask in
            {"overall":np.ones(len(y),bool),"negative":y<0,"spike":y>cutoff}.items()}
    if model=="ridge":
        assert abs(result["overall"]["mae"]-EXPECTED[track])<TOL
        if track in ("prices","both"):
            with zipfile.ZipFile(ARCHIVE) as z:
                reference=pd.read_csv(io.BytesIO(z.read("results/predictions.csv")))
            np.testing.assert_allclose(reference.actual,y,rtol=0,atol=TOL)
            column="ridge_prices" if track=="prices" else "ridge_fundamentals"
            result["max_difference"]=float(np.max(np.abs(reference[column]-p)))
            assert result["max_difference"]<TOL
    out.mkdir(exist_ok=True,parents=True)
    dest=out/f"{model}-{track}.csv"
    ledger.to_csv(dest.with_suffix(".tmp"),index=False)
    dest.with_suffix(".tmp").replace(dest)
    result.update(model=model,track=track,seconds=time.perf_counter()-start,peak_MiB=peak_mb(),
                  spike_threshold=cutoff,sha256=digest(dest),code=digest(__file__),data=DATA_HASH,
                  window_days=730,refit="first day of year and Mondays",period="2017 retrospective",
                  parameters=({k:str(v) for k,v in estimator.get_params().items()}))
    dest.with_suffix(".tmp").write_text(json.dumps(result,indent=2))
    dest.with_suffix(".tmp").replace(dest.with_suffix(".json"))
    print(model,track,result["overall"],flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("csv",type=Path)
    parser.add_argument("model",choices=["ridge","ridge_wide","lear","lightgbm"])
    parser.add_argument("track",choices=list(EXPECTED))
    parser.add_argument("--out",type=Path,default=ROOT/"results")
    args=parser.parse_args()
    with threadpool_limits(1):
        experiment(args.csv,args.model,args.track,args.out)

