"""One supervised fit at a time. Atomic receipts, bounded retries, conservative lost-work accounting."""
import json
import multiprocessing as mp
import os
import tempfile
import time
import uuid
import warnings
from pathlib import Path
import numpy as np
import psutil
from threadpoolctl import threadpool_limits
from .models import build
from .metrics import validate
from .tasks import signature
from .records import canonical,digest,fingerprint,require


def _child(dest, candidate, seed, X, y, query, k):
    t0=time.perf_counter()
    cpu=time.process_time()
    try:
        with threadpool_limits(1), warnings.catch_warnings(record=True) as messages:
            warnings.simplefilter("always")
            estimator=build(candidate,seed,X.shape[1])
            estimator.fit(X,y)
            trained=time.perf_counter()
            require(np.array_equal(estimator.classes_,np.arange(k)),"Model class order mismatch")
            p=validate(estimator.predict_proba(query),len(query),k)
            predicted=time.perf_counter()
        content=dict(ok=True,p=p.tolist(),cpu_s=time.process_time()-cpu,fit_s=trained-t0,
                     inference_s=predicted-trained,warnings=sorted(set(str(w.message) for w in messages)))
    except Exception as exc:
        content=dict(ok=False,error=repr(exc))
    Path(dest).write_bytes(canonical(content))


def supervised(candidate,seed,train,query,k,seconds,mib):
    require(seconds>0,"Task/arm wall budget exhausted")
    ctx=mp.get_context("spawn" if os.name=="nt" else "fork")
    start=time.monotonic()
    peak=0
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/"out"
        proc=ctx.Process(target=_child,args=(dest,candidate,seed,train.X,train.y,query,k))
        proc.start()
        try:
            watched=psutil.Process(proc.pid)
            while proc.is_alive():
                try:
                    peak=max(peak,watched.memory_info().rss)
                except psutil.NoSuchProcess:
                    pass
                if peak>mib*1024**2 or time.monotonic()-start>=seconds:
                    raise RuntimeError("Worker memory/time limit exceeded")
                proc.join(.01)
            require(proc.exitcode==0 and dest.exists(),"Worker exited without a receipt")
            require(time.monotonic()-start<=seconds,"Worker exceeded wall deadline")
            result=json.loads(dest.read_bytes())
            require(result.pop("ok"),result.get("error","worker failed"))
            return dict(result,wall_s=time.monotonic()-start,peak_worker_mib=peak/1024**2)
        finally:
            if proc.is_alive():
                proc.terminate()
            proc.join()
            proc.close()


def check_job(store,key):
    meta=store.get("job",key)
    require(fingerprint(meta)==key,"Job fingerprint mismatch")
    out=store.get("receipt",key)
    require(out["job"]==key and fingerprint(out["ids"])==meta["query_ids"],"Receipt belongs to a different job or row order")
    require(len(out["ids"])==len(set(out["ids"])),"Duplicate output ID")
    validate(out["p"],len(out["ids"]),meta["classes"])
    end=store.get("attempt_end",out["attempt"])
    require(end["job"]==key and end["state"]=="completed" and end["receipt_hash"]==fingerprint(out),"Attempt/receipt mismatch")
    for par in meta["parents"]:
        require(store.has("receipt",par),"Missing job parent")
        parent=store.get("job",par)
        expected={"screen":"pilot","promote":"screen","locked_prediction":"promote"}
        require(parent["stage"]==expected.get(meta["stage"]),"Invalid job stage lineage")
        require(parent["study"]==meta["study"] and parent["task"]==meta["task"] and parent["arm"]==meta["arm"],"Crossed task or arm lineage")
    return out


def run_fit(ctx,task,arm,stage,candidate,train,Q,ids,parents=(),policy=None):
    s,b=ctx.store,ctx.config["budget"]
    ids=list(map(str,ids))
    require(len(ids)==len(set(ids))==len(Q) and not set(ids).intersection(train.ids),"Fit and prediction partitions overlap")
    meta=dict(study=ctx.study,task=task,arm=arm,stage=stage,candidate=candidate,train=signature(train),
              query_ids=fingerprint(ids),query_data=digest(np.ascontiguousarray(Q).tobytes()),classes=len(train.classes),
              parents=list(parents),policy=policy,seed=ctx.config["seed"])
    key=s.card("job",meta)
    if s.has("receipt",key):
        ctx.hits+=1
        return key,check_job(s,key)
    items=[(i,v) for i,v in s.list("attempt") if v["task"]==task and v["arm"]==arm and v["study"]==ctx.study]
    require(len(items)<b["fits"] and sum(v["job"]==key for _,v in items)<b["attempts_per_fit"],"Fit or retry cap exhausted")
    consumed=0.
    for i,v in items:
        consumed+=s.get("attempt_end",i)["charged_s"] if s.has("attempt_end",i) else v["max_seconds"]
    remaining=min(b["task_arm_wall_seconds"]-consumed,ctx.deadline-time.monotonic() if ctx.deadline is not None else b["task_arm_wall_seconds"])
    require(remaining>0,"Task/arm wall budget exhausted")
    attempt=uuid.uuid4().hex
    s.put("attempt",attempt,dict(task=task,arm=arm,study=ctx.study,job=key,max_seconds=remaining,utc=time.time()))
    start=time.monotonic()
    try:
        out=supervised(candidate,meta["seed"],train,Q,len(train.classes),remaining,b["worker_mib"])
        out.update(job=key,ids=ids,attempt=attempt)
        # The result and terminal receipt become visible together.
        end=dict(state="completed",job=key,charged_s=time.monotonic()-start,receipt_hash=fingerprint(out))
        with s.db:
            for kind,identifier,obj in [("receipt",key,out),("attempt_end",attempt,end)]:
                payload=canonical(obj)
                s.db.execute("INSERT INTO evidence VALUES (?,?,?,?)",(kind,identifier,payload,digest(payload)))
    except BaseException as exc:
        s.put("attempt_end",attempt,dict(state="failed",job=key,error=str(exc),charged_s=time.monotonic()-start))
        raise
    ctx.new+=1
    if ctx.stop and ctx.new==ctx.stop:
        raise InterruptedError("Controlled interruption after committed fit")
    return key,out


def reconcile(store):
    for key,a in store.list("attempt"):
        if not store.has("attempt_end",key):
            store.put("attempt_end",key,dict(state="abandoned",job=a["job"],charged_s=a["max_seconds"],
                      reason="unobserved worker expenditure conservatively charges reserved time"))


def resources(store,study,task,arm):
    attempts=[(i,r) for i,r in store.list("attempt") if (r["study"],r["task"],r["arm"])==(study,task,arm)]
    ends=[store.get("attempt_end",i) for i,_ in attempts]
    out=[store.get("receipt",e["job"]) for e in ends if e["state"]=="completed"]
    return dict(attempts=len(ends),completed_fits=len(out),failed=sum(e["state"]!="completed" for e in ends),
                charged_worker_wall_s=sum(e["charged_s"] for e in ends),worker_cpu_s=sum(r["cpu_s"] for r in out),
                inference_s=sum(r["inference_s"] for r in out),peak_sampled_worker_mib=max((r["peak_worker_mib"] for r in out),default=0),
                receipt_bytes=sum(len(canonical(r)) for r in out))
