"""Optional local inference on new reviewed numeric rows after a sealed CSV experiment."""
import argparse
import csv
import io
import json
import time
from pathlib import Path
import numpy as np
from lab.execution import supervised
from lab.metrics import submission
from lab.records import Store,canonical,digest,environment,fingerprint,require,writer
from lab.study import verify
from lab.tasks import csv_task,partitions,signature

def local_path(base,name):
    path=(base/name).resolve()
    require(path.parent==base and path.is_file(),"File must be in the reviewed manifest folder")
    return path


def predict(store,manifest,destination):
    m=json.loads(manifest.read_bytes())
    require(set(m)=={"scope","source","licence","task_manifest","file","sha256","study","id","features"} and
            m["scope"]=="approved-local-unlabelled-prediction" and m["source"] and m["licence"] in ("CC0","CC BY 4.0","public domain"),
            "Invalid inference approval")
    study=m["study"]
    meta=store.get("study",study)
    require(meta["environment"]==environment() and store.has("result",study),"Require completed, matching environment")
    verify(store)
    trainfile=local_path(manifest.resolve().parent,m["task_manifest"])
    tr_doc=json.loads(trainfile.read_bytes())
    data=csv_task(trainfile)
    name=data.task["name"]
    require(meta["config"]["approval"]=="reviewed-public-local-only" and meta["datasets"].get(name)==signature(data),"Training provenance mismatch")
    require(m["id"]==tr_doc["id"] and list(data.columns)==m["features"],"Training/inference schema mismatch")
    infile=local_path(manifest.resolve().parent,m["file"])
    require(infile.stat().st_size<=4*1024**2 and digest(infile.read_bytes())==m["sha256"],"Inference CSV size or hash mismatch")
    with infile.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        require(reader.fieldnames==[m["id"],*m["features"]],"Input column order or potential target leak")
        values=[];ids=[]
        for row in reader:
            require(len(ids)<5000 and None not in row,"Invalid inference row or size")
            ids.append(row[m["id"]])
            values.append([float(row[c]) if row[c] not in ("","NA") else np.nan for c in m["features"]])
    require(ids and all(ids) and len(set(ids))==len(ids) and not set(ids).intersection(data.ids),"Duplicate or previously seen inference IDs")
    x=np.asarray(values)
    require(not np.isinf(x).any(),"Nonfinite inference value")
    config=meta["config"]
    dev,_=partitions(data,config["seed"],config["estimate_fraction"])
    plan_id=store.get("freeze",study)[name]["adaptive"]
    decision=store.get("decision",plan_id)
    key=store.card("inference_spec",dict(study=study,decision=plan_id,manifest=m,train=signature(dev.all),
            implementation=digest(Path(__file__).read_bytes()),output_classes=data.classes))
    results=[]
    budget=config["budget"]
    for n,candidate in enumerate(decision["members"]):
        member=f"{key}/{n}"
        if not store.has("inference_receipt",member):
            attempts=[(i,v) for i,v in store.list("inference_attempt") if v["batch"]==key]
            require(sum(a["member"]==member for _,a in attempts)<budget["attempts_per_fit"] and len(attempts)<budget["fits"],"Inference retry/fit cap")
            spent=sum(store.get("inference_end",i)["charged_s"] if store.has("inference_end",i) else a["reserve_s"] for i,a in attempts)
            remain=budget["task_arm_wall_seconds"]-spent
            require(remain>0,"Inference wall budget exhausted")
            attempt=store.event("inference_attempt",member=member,batch=key,reserve_s=remain)
            t0=time.monotonic()
            try:
                out=supervised(candidate,config["seed"],dev.all,x,len(data.classes),remain,budget["worker_mib"])
                store.put("inference_receipt",member,dict(batch=key,decision=plan_id,ids=ids,candidate=candidate,**out))
            finally:
                store.put("inference_end",attempt,dict(charged_s=time.monotonic()-t0))
        receipt=store.get("inference_receipt",member)
        require(receipt["ids"]==ids and receipt["candidate"]==candidate and receipt["decision"]==plan_id and receipt["batch"]==key,"Wrong inference checkpoint")
        results.append(np.asarray(receipt["p"]))
    p=sum(w*r for w,r in zip(decision["weights"],results,strict=True))
    submission(ids,data.classes,[dict(id=i,p=v.tolist()) for i,v in zip(ids,p,strict=True)])
    text=io.StringIO(newline="")
    output=csv.writer(text)
    output.writerow([m["id"],*("prob_"+str(label) for label in data.classes)])
    output.writerows([[i,*r.tolist()] for i,r in zip(ids,p,strict=True)])
    payload=text.getvalue().encode("utf-8")
    if destination.exists():
        require(destination.read_bytes()==payload,"Refusing to replace another output")
    else:
        from lab.records import atomic
        atomic(destination,payload)
    result=dict(batch=key,decision=plan_id,rows=len(ids),class_order=data.classes,sha256=digest(payload))
    store.put("inference_output",key,result)
    return result


def command(args):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work",required=True,type=Path)
    p.add_argument("--file",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args(args)
    require((a.work/"evidence.sqlite").exists(),"Missing fitted-study evidence")
    with writer(a.work):
        s=Store(a.work)
        try:print(json.dumps(predict(s,a.file,a.output),indent=2))
        finally:s.close()
