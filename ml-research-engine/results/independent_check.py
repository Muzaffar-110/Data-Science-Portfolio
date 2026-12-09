"""Read-only reconstruction of all benchmark fit partitions, selection rules and scored endpoints."""
import json
from pathlib import Path
import sqlite3
import sys
import numpy as np
from sklearn.metrics import log_loss, accuracy_score
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.records import fingerprint,digest
from lab.tasks import public_task,partitions,signature

def main():
    w=Path(sys.argv[1]).resolve()
    db=sqlite3.connect((w/"evidence.sqlite").as_uri()+"?mode=ro",uri=True)
    def rows(kind):
        return {k:json.loads(v) for k,v in db.execute("select id,payload from evidence where kind=?",(kind,))}
    studies=rows("study");study,=studies
    config=studies[study]["config"]
    sealed=rows("freeze")[study];jobs=rows("job");receipts=rows("receipt")
    selection=rows("decision");evaluations=rows("evaluation");summary=rows("result")[study]
    max_delta=0.;checked=0;arms_verified=0;eligibility=[]
    default_differences=[];default_final_differences=[];rank_changes=0
    def reference(y,p,k):
        p=np.asarray(p,float)
        clipped=np.maximum(p,1e-15)
        return log_loss(y,clipped/clipped.sum(axis=1,keepdims=True),labels=np.arange(k))

    for name in config["tasks"]:
        d=public_task(name)
        dev,outer=partitions(d,config["seed"],config["estimate_fraction"])
        promotion_set=set(dev.promotion.ids)
        full=dev.all.part(np.array([i for i,k in enumerate(dev.all.ids) if k not in promotion_set]))
        using={"pilot":(dev.training,dev.screen),"screen":(dev.half,dev.screen),
               "promote":(full,dev.promotion),"locked_prediction":(dev.all,outer)}
        for key,job in jobs.items():
            if job["task"]!=name:continue
            a,q=using[job["stage"]]
            assert not set(a.ids)&set(q.ids)
            if job["stage"]!="locked_prediction":assert not (set(a.ids)|set(q.ids)) & set(outer.ids)
            assert job["train"]==signature(a) and job["query_ids"]==fingerprint(q.ids.tolist())
            assert job["query_data"]==digest(np.ascontiguousarray(q.X).tobytes()) and receipts[key]["ids"]==q.ids.tolist()
            checked+=1
        for arm in config["arms"]:
            plan=selection[sealed[name][arm]]
            ev=evaluations[f"{study}/{name}/{arm}"]
            assert ev["ids"]==outer.ids.tolist() and ev["y"]==outer.y.tolist()
            p=np.array(ev["p"])
            default_final_differences.append(abs(log_loss(outer.y,p,labels=np.arange(len(outer.classes)))-ev["metrics"]["loss"]))
            loss=reference(outer.y,p,len(d.classes))
            max_delta=max(max_delta,abs(loss-ev["metrics"]["loss"]))
            assert accuracy_score(outer.y,p.argmax(1))==ev["metrics"]["accuracy"]
            if arm in ("random","adaptive"):
                screen=sorted(plan["screened"],key=lambda row:(row["loss"],row["candidate"]["family"],row["candidate"]["value"]))
                promoted=plan["development_scores"]
                assert len(screen)==4 and len(promoted)==2
                assert {fingerprint(v["candidate"]) for v in screen[:2]}=={fingerprint(v["candidate"]) for v in promoted}
                native=[]
                for row in screen:
                    prob=receipts[row["job"]]["p"]
                    assert abs(reference(dev.screen.y,prob,len(d.classes))-row["loss"])<1e-12
                    ordinary=log_loss(dev.screen.y,prob,labels=np.arange(len(d.classes)))
                    default_differences.append(abs(ordinary-row["loss"]))
                    native.append((ordinary,row["job"]))
                rank_changes+=int({j for _,j in sorted(native)[:2]}!={v["job"] for v in screen[:2]})
                pred=[np.array(receipts[v["job"]]["p"]) for v in promoted]
                gain=promoted[0]["loss"]-reference(dev.promotion.y,np.mean(pred,axis=0),len(d.classes))
                blend=bool((pred[0].argmax(1)!=pred[1].argmax(1)).any() and gain>=config["blend_gain"])
                assert blend==plan["blend_test"]["accepted"] and len(plan["members"])==1+int(blend)
                eligibility.append(dict(task=name,arm=arm,screen=4,promote=2,blend=blend))
            arms_verified+=1
    assert checked==len(jobs)==len(receipts) and max_delta<1e-12
    print(json.dumps(dict(fit_partition_hashes_verified=checked,scored_arms=arms_verified,external_metric_max_abs_delta=max_delta,
                         reference="sklearn.metrics log_loss with engine numeric floor 1e-15 (renormalised) and accuracy; independent partitions",
                         native_sklearn_screen_max_delta=max(default_differences),native_sklearn_outer_max_delta=max(default_final_differences),
                         altered_top_two_screen_sets_under_native_floor=rank_changes,
                         approved_promotion_and_blend_decisions=eligibility),indent=2))
if __name__=="__main__":main()
