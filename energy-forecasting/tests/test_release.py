from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]

class Release(unittest.TestCase):
    def test_published_summary(self):
        stats = json.loads((ROOT/"results/2022/summary.json").read_text())
        self.assertEqual(stats["calibration_hours"], 2209)
        self.assertAlmostEqual(stats["intervals"]["pooled"]["all"]["coverage"], 0.8982876712, places=8)

    def test_regenerated_2022_metrics(self):
        out = ROOT/"results/2022"
        reference_path = ROOT/"models/v1_1a/external_2022/ridge_wide.csv"
        if not all(p.is_file() for p in (out/"evaluation.csv", out/"calibration.csv", reference_path)):
            self.skipTest("Requires regenerated 2021 calibration and 2022 forecast ledgers")
        import pandas as pd
        import numpy as np
        stats=json.loads((out/"summary.json").read_text())
        read=lambda p:pd.read_csv(p,index_col="delivery_fixed_CET",parse_dates=True)
        test=read(out/"evaluation.csv")
        cal=read(out/"calibration.csv")
        reference=read(reference_path)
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
