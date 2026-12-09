import io
import json
import unittest
import zipfile
import numpy as np
import pandas as pd
from benchmark import ROOT, ARCHIVE, ARCHIVE_HASH, TOL, EXPECTED, design, digest, metrics, schedule

class Audit(unittest.TestCase):
    def test_immutable_reference(self):
        self.assertEqual(digest(ARCHIVE),ARCHIVE_HASH)

    def test_future_mutation(self):
        rng=np.random.default_rng(71)
        data=rng.normal(size=(100,24,3))
        dates=pd.date_range("2016-01-01",periods=len(data))
        for rich in (False,True):
            for track in EXPECTED:
                original=design(data,dates,track,rich)
                changed=data.copy()
                changed[51:]+=100
                changed[50,:,0]+=100
                if track=="prices":
                    changed[:,:,1:]+=99
                alternative=design(changed,dates,track,rich)
                for a,b in zip(original,alternative):
                    np.testing.assert_equal(a[50],b[50])

    def test_schedule(self):
        dates=pd.date_range("2012-01-09","2017-12-31")
        seen=[]
        for train,test in schedule(dates):
            self.assertEqual(train.stop-train.start,730)
            self.assertEqual(train.stop,test.start)
            self.assertTrue(dates[test.start].weekday()==0 or dates[test.start]==pd.Timestamp("2017-01-01"))
            seen.extend(dates[test])
        self.assertEqual(seen,list(pd.date_range("2017-01-01","2017-12-31")))

    def test_metrics_fixture(self):
        m=metrics(np.array([-1,4]),np.array([0,2]))
        self.assertEqual(m["mae"],1.5)
        self.assertAlmostEqual(m["rmse"],np.sqrt(2.5))
        self.assertEqual(m["bias"],-0.5)

    def test_experiments_and_slices(self):
        with zipfile.ZipFile(ARCHIVE) as z:
            v1=pd.read_csv(io.BytesIO(z.read("results/predictions.csv")))
        for model in ("ridge","ridge_wide","lear","lightgbm"):
            for track in EXPECTED if model=="ridge" else ("prices","both"):
                with self.subTest(model=model,track=track):
                    stem=ROOT/"results"/f"{model}-{track}"
                    table=pd.read_csv(stem.with_suffix(".csv"),parse_dates=[0])
                    m=json.loads(stem.with_suffix(".json").read_text())
                    self.assertEqual(m["sha256"],digest(stem.with_suffix(".csv")))
                    self.assertEqual(m["code"],digest(ROOT/"benchmark.py"))
                    np.testing.assert_array_equal(table.iloc[:,0],pd.date_range("2017-01-01",periods=8760,freq="h"))
                    np.testing.assert_allclose(table.actual,v1.actual)
                    for key,part in (("overall",table),("negative",table[table.actual<0]),("spike",table[table.actual>72.83])):
                        errors=part.forecast-part.actual
                        self.assertEqual(m[key]["n"],len(part))
                        self.assertAlmostEqual(m[key]["mae"],sum(abs(errors))/len(errors))
                        self.assertAlmostEqual(m[key]["rmse"],(sum(errors**2)/len(errors))**0.5)
                    if model=="ridge":
                        self.assertAlmostEqual(m["overall"]["mae"],EXPECTED[track])
                        if track in ("prices","both"):
                            col="ridge_prices" if track=="prices" else "ridge_fundamentals"
                            np.testing.assert_allclose(table.forecast,v1[col],atol=TOL,rtol=0)
