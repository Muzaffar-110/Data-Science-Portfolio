"""External 2022 price-only rolling validation. Accept the source CSV or its two-column projection."""
import argparse
import hashlib
import json
from datetime import timezone, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from benchmark import ROOT, design, digest, metrics

BLOB = "2d22a6c2c7e78c6fb2512d83c9f56e18e790dc29"

def prices(path):
    df = pd.read_csv(path)
    if "datetime_berlin" in df:
        raw = path.read_bytes()
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOB
        df = df.rename(columns={"datetime_berlin":"local","price_eur_mwh":"price"})
    local = pd.DatetimeIndex(pd.to_datetime(df.local))
    grid = local.tz_localize("Europe/Berlin",ambiguous="infer").tz_convert(timezone(timedelta(hours=1))).tz_localize(None)
    series = pd.Series(df.price.to_numpy(), index=grid).loc["2019-01-02":"2022-12-31"]
    expected = pd.date_range("2019-01-02","2022-12-31 23:00",freq="h")
    assert series.index.equals(expected) and np.isfinite(series).all()
    fingerprint=hashlib.sha256(series.to_numpy(dtype="<f8").tobytes()).hexdigest()
    assert fingerprint==PRICE_HASH
    return series, fingerprint

PRICE_HASH="24d60b43e830ec9381a58ba15f01c2ad7f66b9da83afc00127e9dafc31813f77"

def main(path):
    series, fingerprint=prices(path)
    berlin=series.index.tz_localize(timezone(timedelta(hours=1))).tz_convert("Europe/Berlin").tz_localize(None)
    prices_by_slot=pd.DataFrame({"price":series.to_numpy(),"day":berlin.normalize(),"hour":berlin.hour})
    curves=prices_by_slot.pivot_table(index="day",columns="hour",values="price",aggfunc="mean")
    gaps=curves.isna()
    assert not gaps.drop(columns=2).any().any() and gaps[2].sum()==4
    curves=curves.interpolate(axis=1)
    days=curves.index
    data=curves.to_numpy().reshape(-1,24,1)
    x=design(data,days,"prices",True)[0]
    first=days.get_loc("2022-01-01")
    ends=[first]+[i for i in range(first+1,len(days)) if days[i].weekday()==0]+[len(days)]
    rows=prices_by_slot[prices_by_slot.day>=days[first]]
    actual=rows.price.to_numpy()
    cap=float(np.quantile(prices_by_slot.loc[prices_by_slot.day<days[first],"price"],.99,method="inverted_cdf"))
    out=ROOT/"external_2022"
    out.mkdir(exist_ok=True)
    for name in ("weekly_naive","ridge_wide","lear"):
        forecast=data[first-7:-7,:,0].copy()
        if name!="weekly_naive":
            for a,b in zip(ends,ends[1:]):
                assert a-730>=7 and days[a-1]<days[a]
                for h in range(24):
                    estimator=Ridge(alpha=10) if name=="ridge_wide" else Lasso(alpha=.35,max_iter=10000,tol=.0001)
                    fit=make_pipeline(StandardScaler(),estimator)
                    fit.fit(x[a-730:a],data[a-730:a,h,0])
                    forecast[a-first:b-first,h]=fit.predict(x[a:b])
        pred=forecast[days.get_indexer(rows.day)-first,rows.hour.to_numpy()]
        assert len(pred)==8760 and np.isfinite(pred).all()
        ledger=out/(name+".csv")
        pd.DataFrame(dict(delivery_fixed_CET=series.index[first*24:],actual=actual,forecast=pred)).to_csv(ledger.with_suffix(".tmp"),index=False)
        ledger.with_suffix(".tmp").replace(ledger)
        record={"overall":metrics(actual,pred),"threshold":cap,"prices_sha256":fingerprint,"ledger":digest(ledger),"code":digest(__file__),"source_blob":BLOB}
        for label,mask in [("negative",actual<0),("spike",actual>cap)]:
            record[label]=metrics(actual[mask],pred[mask])
        ledger.with_suffix(".tmp").write_text(json.dumps(record,indent=2))
        ledger.with_suffix(".tmp").replace(ledger.with_suffix(".json"))
        print(name,record["overall"],flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("csv",type=Path)
    with threadpool_limits(1):
        main(parser.parse_args().csv)


