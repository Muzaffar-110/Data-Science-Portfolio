import json
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from benchmark import ROOT, digest, metrics

PROJECT = ROOT.parent.parent

class PortfolioAudit(unittest.TestCase):
    def test_temporal_ledgers(self):
        required = [ROOT / folder / f"{name}.csv" for folder, names in [
            ("external_2022", ["weekly_naive", "ridge_wide", "lear"]),
            ("temporal", ["ridge_wide-prices", "ridge_wide-both", "lear-prices", "lear-both"])
        ] for name in names]
        if not all(path.exists() for path in required):
            self.skipTest("Requires regenerated and complete hourly experiment ledgers")
        for folder, expected, n in [("external_2022", {"weekly_naive","ridge_wide","lear"},8760),
                                    ("temporal", {"ridge_wide-prices","ridge_wide-both","lear-prices","lear-both"},2040)]:
            files=list((ROOT/folder).glob("*.csv"))
            self.assertEqual({p.stem for p in files},expected)
            common=None
            for p in files:
                table=pd.read_csv(p,parse_dates=[0])
                saved=json.loads(p.with_suffix(".json").read_text())
                self.assertEqual(saved["ledger"],digest(p))
                self.assertEqual(n,len(table))
                start="2022-01-01" if folder=="external_2022" else "2014-10-01"
                self.assertTrue(pd.DatetimeIndex(table.iloc[:,0]).equals(pd.date_range(start,periods=n,freq="h")))
                self.assertTrue(np.isfinite(table[["actual","forecast"]]).all().all())
                if common is not None:
                    np.testing.assert_array_equal(table.actual,common)
                common=table.actual
                for k,v in metrics(table.actual,table.forecast).items():
                    self.assertAlmostEqual(v,saved["overall"][k])
                if folder=="external_2022" and p.stem=="weekly_naive":
                    local=pd.DatetimeIndex(table.iloc[:,0]).tz_localize("Etc/GMT-1").tz_convert("Europe/Berlin").tz_localize(None)
                    hourly=pd.DataFrame(dict(day=local.normalize(),hour=local.hour,actual=table.actual))
                    prior=hourly.pivot_table(index="day",columns="hour",values="actual").interpolate(axis=1).shift(7)
                    expected_values=prior.to_numpy()[prior.index.get_indexer(hourly.day),hourly.hour]
                    valid=np.isfinite(expected_values)
                    self.assertEqual(valid.sum(),len(table)-168)
                    np.testing.assert_allclose(table.forecast[valid],expected_values[valid])

    def test_dashboard_reconciles(self):
        table=pd.read_csv(ROOT/"diagnostics.csv")
        self.assertEqual(table.model.nunique(),10)
        for (model,_),group in table.groupby(["model","dimension"]):
            truth=json.loads((ROOT/"results"/(model+".json")).read_text())
            self.assertEqual(group.hours.sum(),8760)
            self.assertAlmostEqual(np.average(group.mae,weights=group.hours),truth["overall"]["mae"],delta=.00051)
        html=(PROJECT/"Dashboard.html").read_text(encoding="utf8")
        import re
        match=re.search(r"const DATA = (.*?);const fmt=",html,re.S)
        self.assertIsNotNone(match)
        embedded=json.loads(match.group(1))
        self.assertEqual(len(embedded["diagnostics"]),len(table))
        self.assertEqual(len(embedded["models2017"]),10)
