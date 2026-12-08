from pathlib import Path
import hashlib
import json
import unittest
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

class Release(unittest.TestCase):
    def test_accepted_files(self):
        root=ROOT/"V11A"
        self.assertEqual(sha(root/"benchmark/Energy_Forecasting_Model_V1.zip"),"bec55275e6d0ef437cf1361d6e0f5308d9ed8b760624942226cd512c6eb864c2")
        for path,h in json.loads((root/"manifest.json").read_text()).items():
            self.assertEqual(sha(root/path),h,path)

    def test_release_metrics(self):
        out=ROOT/"release_results"
        stats=json.loads((out/"summary.json").read_text())
        read=lambda p:pd.read_csv(p,index_col="delivery_fixed_CET",parse_dates=True)
        test=read(out/"evaluation.csv")
        cal=read(out/"calibration.csv")
        reference=read(ROOT/"V11A/external_2022/ridge_wide.csv")
        pd.testing.assert_index_equal(test.index,reference.index)
        np.testing.assert_allclose(test.actual,reference.actual)
        np.testing.assert_allclose(test.ridge,reference.forecast)
        self.assertEqual(len(cal),2209)
        self.assertLess(cal.index.max(),test.index.min())
        self.assertEqual(len(test),8760)
        self.assertEqual(test.index.nunique(),8760)
        # Independently look up yesterday's civil slot in the combined observed prices.
        observed=pd.concat([cal,test])
        days=pd.to_datetime(observed.day)
        curves=observed.pivot_table(index=days,columns="hour",values="actual").interpolate(axis=1)
        expected=[curves.loc[pd.Timestamp(d)-pd.Timedelta(days=1),h] for d,h in zip(test.day,test.hour)]
        np.testing.assert_allclose(test.previous_day,expected)
        for method in ["hourly","pooled"]:
            for name,g in [("all",test),("negative",test[test.actual<0]),("spike",test[test.actual>292])]:
                lo,hi=g[method+"_lo"],g[method+"_hi"]
                scores=stats["intervals"][method][name]
                self.assertAlmostEqual(scores["coverage"],((g.actual>=lo)&(g.actual<=hi)).mean())
                self.assertAlmostEqual(scores["width"],(hi-lo).mean())
                self.assertAlmostEqual(scores["interval_score"],((hi-lo)+20*(np.maximum(lo-g.actual,0)+np.maximum(g.actual-hi,0))).mean())
                err=g.previous_day-g.actual
                point=stats["daily_persistence"]["overall" if name=="all" else name]
                self.assertAlmostEqual(point["mae"],err.abs().mean())
                self.assertAlmostEqual(point["rmse"],np.sqrt(np.mean(err**2)))
                self.assertAlmostEqual(point["bias"],err.mean())
            for h,g in test.groupby("hour"):
                src=cal if method=="pooled" else cal[cal.hour==h]
                errors=np.sort(abs(src.forecast-src.actual))
                q=errors[int(np.ceil(.9*(len(src)+1)))-1]
                np.testing.assert_allclose(g[method+"_hi"],g.ridge+q)
                np.testing.assert_allclose(g[method+"_lo"],g.ridge-q)
