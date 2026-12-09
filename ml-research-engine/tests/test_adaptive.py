import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from sklearn.datasets import make_classification
from lab.advisor import choose,diagnose,hypotheses,validate_proposal
from lab.execution import check_job,supervised
from lab.metrics import decision,losses,paired,submission,validate
from lab.models import candidate_pool,recipe,build
from lab.portable import restore,snapshot
from lab.records import ROOT,Store,canonical,digest,fingerprint
from lab.study import run,validate_config,verify
from lab.tasks import admit,csv_task,partitions,profile,public_task


def cfg():
    return json.loads((ROOT/"config/benchmark.json").read_bytes())


def fixture(path, name="demo"):
    import csv
    X,y=make_classification(n_samples=160,n_features=5,n_informative=3,n_redundant=1,random_state=7)
    file=path/"reviewed.csv"
    cols=[f"f{i}" for i in range(5)]
    with file.open("w",newline="") as f:
        out=csv.writer(f);out.writerow(["id",*cols,"target"])
        for i,row in enumerate(X):
            values=list(row)
            if i%12==0:values[0]=""
            out.writerow([i,*values,y[i]])
    doc=dict(name=name,file=file.name,sha256=digest(file.read_bytes()),id="id",target="target",features=cols,unit="row",
             source="locally generated test fixture",licence="CC0",approval="reviewed-public-local-only",validation="IID",inference_features=cols)
    target=path/"task.json";target.write_text(json.dumps(doc))
    return target


class ScientificContracts(unittest.TestCase):
    def test_sealed_role_before_data_read(self):
        with self.assertRaisesRegex(ValueError,"role"):
            public_task("wine","original_final_holdout")
        with self.assertRaises(ValueError):
            public_task("legacy")

    def test_csv_unknown_schema_roles_and_rights(self):
        with tempfile.TemporaryDirectory() as tmp:
            mf=fixture(Path(tmp));doc=json.loads(mf.read_bytes())
            data=csv_task(mf);self.assertEqual(data.X.shape,(160,5))
            self.assertGreater(profile(data)["missing"],0)
            for change in [dict(licence="unknown"),dict(approval=None),dict(inference_features=["late"]),
                           dict(sha256="wrong"),dict(file="../other.csv"),dict(target="f1"),dict(validation="group"),dict(hidden=True)]:
                mf.write_text(json.dumps(dict(doc,**change)))
                with self.assertRaises((ValueError,OSError)):csv_task(mf)

    def test_split_integrity_dedup_and_proxy(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=csv_task(fixture(Path(tmp)))
            d,e=partitions(data,21,.25)
            ids=[set(x.ids) for x in [d.training,d.screen,d.promotion,e]]
            self.assertEqual(sum(map(len,ids)),len(set.union(*ids)))
            self.assertLess(set(d.half.ids),set(d.training.ids))
            self.assertEqual(set(d.all.ids),set.union(*ids[:3]))
            data.X[:,1]=data.y
            with self.assertRaisesRegex(ValueError,"proxy"):profile(data)
            data.X[1]=data.X[0];data.y[1]=data.y[0]
            a=admit(data.X,data.y,data.ids,data.columns,data.classes,data.task)
            self.assertEqual(a.task["duplicate_rows_removed"],1)
            data.y[1]=1-data.y[0]
            with self.assertRaisesRegex(ValueError,"Conflicting"):admit(data.X,data.y,data.ids,data.columns,data.classes,data.task)

    def test_config_budget_rejections(self):
        c=cfg()
        for change in [dict(seed=-1),dict(tasks=["same","same"]),dict(arms=["adaptive"]),dict(promote=8),dict(approval="submit")]:
            with self.assertRaises(ValueError):validate_config(dict(c,**change))
        for k,v in [("thread_count",8),("fits",1000),("task_arm_wall_seconds",0),("worker_mib",4096)]:
            with self.assertRaises(ValueError):validate_config(dict(c,budget=dict(c["budget"],**{k:v})))

    def test_report_order_survives_canonical_storage(self):
        from lab.study import mobile
        arm=dict(metrics={"loss":.5},members=[{"family":"linear"}])
        task=dict(n_estimate=4,paired={"gain":0.,"status":"not supported"},arms={"adaptive":arm,"random":arm})
        result=dict(tasks={"z":task,"a":task},macro_gain=0.,utility_gate=False)
        self.assertEqual(mobile(result,["z","a"]),mobile(json.loads(canonical(result)),["z","a"]))

    def test_multiclass_scoring_and_offline_submission(self):
        y=np.array([0,1,2]);p=np.array([[.8,.1,.1],[.2,.6,.2],[.1,.2,.7]])
        np.testing.assert_allclose(losses(y,p),-np.log([.8,.6,.7]))
        self.assertAlmostEqual(paired(y,p,p)["gain"],0)
        rows=[dict(id=str(i),p=v.tolist()) for i,v in enumerate(p)]
        submission(["0","1","2"],["x","y","z"],rows)
        for vals in [p*2,np.full_like(p,np.nan),p[:,:2]]:
            with self.assertRaises(ValueError):validate(vals,3,3)
        with self.assertRaises(ValueError):submission(["1","0","2"],["x","y","z"],rows)
        self.assertEqual([decision(x,.01) for x in (.02,.005,-.02,np.nan)],["supported within scope","inconclusive","not supported","invalid"])

    def test_different_hypotheses_and_reviewed_interventions(self):
        a=dict(profile=dict(width=5,rows=300,high_correlation_pairs=0,classes=2),pilot={"accuracy":.95},interaction_proxy=[.6],local_purity=.25)
        b=copy.deepcopy(a);b["profile"].update(width=36,high_correlation_pairs=65);b.update(interaction_proxy=[.01],local_purity=.7)
        ra,rb=hypotheses(a,[]),hypotheses(b,[])
        self.assertNotEqual(ra[0]["family"],rb[0]["family"])
        p,_=candidate_pool(a["profile"],900)
        self.assertEqual(len(choose("adaptive",p,ra,4,10)),4)
        self.assertEqual(choose("random",p,ra,4,10),choose("random",p,rb,4,10))
        card={"task":"demo","family":"forest","source":"https://example.org/fixture","scope":"public-method",
              "question":"Can a tree improve prediction?","counterevidence":"small task"}
        validate_proposal(card)
        self.assertIn("forest",[x["family"] for x in choose("adaptive",p,hypotheses(a,[],card),4,10)])
        with self.assertRaises(ValueError):validate_proposal(dict(card,code="arbitrary"))
        learned=hypotheses(a,[dict(id="k",family="forest",development_gain=.4)])
        self.assertGreater(next(h["transfer_adjustment"] for h in learned if h["family"]=="forest"),0)

    def test_bounded_candidates_and_worker_limits(self):
        p,probes=candidate_pool({"rows":10000,"width":80},1)
        self.assertFalse(probes["pair"]["eligible"])
        p,_=candidate_pool({"rows":120,"width":4},900)
        self.assertGreaterEqual(len({v["family"] for v in p}),6)
        with tempfile.TemporaryDirectory() as tmp:
            d,e=partitions(csv_task(fixture(Path(tmp))),21,.25)
            for seconds,mib in [(.000001,900),(20,.00001)]:
                with self.assertRaises((RuntimeError,ValueError)):
                    supervised(recipe("linear",1),15,d.training,e.X,2,seconds,mib)


class Integration(unittest.TestCase):
    def test_frozen_recovery_lineage_and_no_repeated_fits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);mf=fixture(root)
            c=cfg();c.update(tasks=["demo"],approval="reviewed-public-local-only")
            s=Store(root/"work")
            try:
                with self.assertRaises(InterruptedError):run(s,c,2,mf)
                self.assertEqual(len(s.list("receipt")),2)
            finally:s.close()
            snapshot(root/"work",root/"backup.zip");restore(root/"backup.zip",root/"next")
            s=Store(root/"next")
            try:
                plan,_=run(s,c,external=mf,plan_only=True)
                self.assertFalse(plan["scored"]);self.assertFalse(s.list("evaluation"))
                result,usage=run(s,c,external=mf)
                before=len(s.list("attempt"))
                again,dupe=run(s,c,external=mf)
                self.assertEqual(dupe["new_fits"],0);self.assertEqual(before,len(s.list("attempt")))
                self.assertEqual(result,again)
                self.assertTrue(s.list("gap"));self.assertTrue(s.list("improvement"))
                self.assertEqual(len(s.list("evaluation")),5)
                adaptive=s.get("decision",s.get("freeze",result["study"])["demo"]["adaptive"])
                self.assertEqual([len(adaptive[k]) for k in ("screened","development_scores")],[4,2])
                for key,row in s.list("receipt"):check_job(s,key)
                with self.assertRaisesRegex(ValueError,"Conflicting"):
                    run(s,dict(c,seed=c["seed"]+1),external=mf)
                j,receipt=s.list("receipt")[0]
                altered=canonical(dict(receipt,job="foreign"))
                with s.db:s.db.execute("UPDATE evidence SET payload=?,sha=? WHERE kind='receipt' AND id=?",(altered,digest(altered),j))
                with self.assertRaisesRegex(ValueError,"different job"):verify(s)
            finally:s.close()

    def test_fit_budget_and_unsupported_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);mf=fixture(root);s=Store(root/"work")
            try:
                c=cfg();c.update(tasks=["demo"],approval="reviewed-public-local-only");c["budget"]["fits"]=1
                with self.assertRaisesRegex(ValueError,"Fit or retry cap"):run(s,c,external=mf)
                self.assertFalse(s.list("evaluation"))
            finally: s.close()

if __name__=="__main__": unittest.main()
