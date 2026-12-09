"""Orchestrate a preregistered experiment. Workers and planners never receive evaluation truth."""
import json
from contextlib import contextmanager
import uuid
import time
from dataclasses import dataclass,field
import numpy as np
from .advisor import choose,diagnose,hypotheses,research_cards,validate_proposal
from .execution import check_job,reconcile,resources,run_fit
from .metrics import comparison,decision,losses,measure,paired,submission
from .models import candidate_pool,recipe
from .records import ROOT,atomic,canonical,digest,environment,fingerprint,require
from .tasks import PUBLIC,Data,csv_task,partitions,profile,public_task,signature

ARMS=["prior","direct","boost","random","adaptive"]
FIXED={"prior":recipe("prior",0),"direct":recipe("linear",1.),"boost":recipe("boost",15)}


@dataclass
class Context:
    store: object
    config: dict
    study: str
    stop: int|None=None
    new: int=0
    hits: int=0
    deadline: float|None=None


@contextmanager
def active(ctx,task,arm):
    s=ctx.store
    cap=ctx.config["budget"]["task_arm_wall_seconds"]
    spent=0.
    for session,r in s.list("active_start"):
        if (r["study"],r["task"],r["arm"])==(ctx.study,task,arm):
            spent+=s.get("active_end",session)["wall_s"] if s.has("active_end",session) else r["remaining"]
    require(spent<cap,"Active task/arm wall budget exhausted")
    session=uuid.uuid4().hex
    s.put("active_start",session,dict(study=ctx.study,task=task,arm=arm,remaining=cap-spent))
    start=time.monotonic()
    ctx.deadline=start+cap-spent
    try:
        yield
        require(time.monotonic()<=ctx.deadline,"Coordinator exceeded active time allowance")
    finally:
        s.put("active_end",session,dict(wall_s=time.monotonic()-start))
        ctx.deadline=None


def validate_config(c):
    canonical_config=json.loads((ROOT/"config/benchmark.json").read_bytes())
    require(set(c)==set(canonical_config) and c["schema"]==1 and c["arms"]==ARMS,"Invalid study schema or arm list")
    require(c["approval"] in ("local-public-benchmark","reviewed-public-local-only") and type(c["seed"]) is int and 0<=c["seed"]<2**31,
            "Invalid scope or seed")
    require(type(c["tasks"]) is list and 1<=len(c["tasks"])<=8 and len(set(c["tasks"]))==len(c["tasks"]),"Unbounded or duplicate tasks")
    require(c["screen_draws"]==4 and c["promote"]==2 and .15<=c["estimate_fraction"]<=.35,"Unreviewed search/split design")
    require(all(type(c[k]) in (float,int) and 0<c[k]<1 for k in ("estimated_gain_margin","maximum_task_harm","blend_gain")),"Invalid threshold")
    b=c["budget"]
    require(set(b)=={"fits","attempts_per_fit","thread_count","task_arm_wall_seconds","worker_mib"} and
            all(type(v) is int for v in b.values()) and 1<=b["fits"]<=15 and 1<=b["attempts_per_fit"]<=3 and
            1<=b["task_arm_wall_seconds"]<=300 and 32<=b["worker_mib"]<=1500 and b["thread_count"]==1,"Resource policy out of bounds")


def protocol_check():
    for line in (ROOT/"config/protocol.sha256").read_text().splitlines():
        sha,name=line.split("  ",1)
        require(digest((ROOT/name).read_bytes())==sha,"Frozen protocol changed")


def remember(s,study,task,family,gain,parent):
    doc=dict(study=study,task=task,family=family,development_gain=gain,parent=parent,
             scope="public-method, development only; revalidate on each task",measure="promotion loss relative to empirical class prior")
    return s.card("lesson",doc)


def research_plan(ctx,name,dev,arm,proposal):
    s,c=ctx.store,ctx.config
    index=f"{ctx.study}/{name}/{arm}"
    if s.has("selected",index):
        return s.get("selected",index)["decision"]
    started=time.monotonic()
    if arm in FIXED:
        meta=dict(study=ctx.study,task=name,arm=arm,members=[FIXED[arm]],jobs=[],weights=[1.],parent=None,
                  reason="preregistered fixed control",development_scores=[])
    else:
        p=profile(dev.training)
        eligible,probes=candidate_pool(p,c["budget"]["worker_mib"])
        pilot_key,pilot=run_fit(ctx,name,arm,"pilot",FIXED["direct"],dev.training,dev.screen.X,dev.screen.ids)
        diagnosis=diagnose(dev.training,dev.screen,np.array(pilot["p"]),p)
        prior=[dict(v,id=i) for i,v in s.list("lesson") if v["study"]==ctx.study and v["task"]!=name]
        if c["approval"]=="reviewed-public-local-only":
            prior.extend(dict(v,id=k) for k,v in s.list("imported_lesson") if v["task"]!=name)
        ranking=hypotheses(diagnosis,prior,proposal if arm=="adaptive" else None)
        source_ids=[s.card("source",card) for card in research_cards().values()]
        gap=s.card("gap",dict(study=ctx.study,task=name,arm=arm,pilot=pilot_key,observations=diagnosis,
                              rival_hypotheses=ranking,constraints=probes,scope="training and screening partitions only",
                              sources=source_ids,proposal=proposal if arm=="adaptive" else None))
        picked=choose(arm,eligible,ranking,c["screen_draws"],c["seed"])
        screened=[]
        for candidate in picked:
            key,out=run_fit(ctx,name,arm,"screen",candidate,dev.half,dev.screen.X,dev.screen.ids,[pilot_key],gap)
            screened.append(dict(job=key,candidate=candidate,loss=measure(dev.screen.y,out["p"])["loss"]))
        promoted=sorted(screened,key=lambda r:(r["loss"],r["candidate"]["family"],r["candidate"]["value"]))[:c["promote"]]
        train_ids=set(dev.promotion.ids)
        full=dev.all.part(np.asarray([i for i,x in enumerate(dev.all.ids) if x not in train_ids]))
        finalists=[]
        for row in promoted:
            key,out=run_fit(ctx,name,arm,"promote",row["candidate"],full,dev.promotion.X,dev.promotion.ids,[row["job"]],gap)
            finalists.append(dict(job=key,candidate=row["candidate"],loss=measure(dev.promotion.y,out["p"])["loss"]))
        finalists.sort(key=lambda r:(r["loss"],r["candidate"]["family"],r["candidate"]["value"]))
        a,b=(np.asarray(s.get("receipt",r["job"])["p"]) for r in finalists)
        blend_loss=measure(dev.promotion.y,(a+b)/2)["loss"]
        diverse=comparison(dev.promotion.y,a,b)
        both=diverse["disagreement"]>0 and finalists[0]["loss"]-blend_loss>=c["blend_gain"]
        members=finalists if both else finalists[:1]
        meta=dict(study=ctx.study,task=name,arm=arm,parent=gap,members=[r["candidate"] for r in members],
                  jobs=[r["job"] for r in finalists],weights=[.5,.5] if both else [1.],screened=screened,development_scores=finalists,
                  blend_test=dict(disagreement=diverse,gain=finalists[0]["loss"]-blend_loss,accepted=bool(both)),
                  reason="screen four; promote two; choose single or diversity-gated blend on disjoint promotion rows")
    key=s.card("decision",meta)
    if arm=="adaptive":
        counts=np.bincount(dev.training.y)/len(dev.training.y)
        base=measure(dev.promotion.y,np.tile(counts,(len(dev.promotion.y),1)))["loss"]
        for r in meta["development_scores"]:
            remember(s,ctx.study,name,r["candidate"]["family"],base-r["loss"],key)
    timing=dict(study=ctx.study,task=name,arm=arm,selection_wall_s=time.monotonic()-started)
    if not s.has("selection_time",index):
        s.put("selection_time",index,timing)
    s.put("selected",index,dict(decision=key))
    return key


def make_study(s,c,data,proposal):
    cards=digest((ROOT/"config/cards.json").read_bytes())
    meta=dict(imported_lessons=[key for key,_ in s.list("imported_lesson")] if c["approval"]=="reviewed-public-local-only" else [],schema=1,environment=environment(),config=c,cards=cards,proposal=proposal,
              datasets={d.task["name"]:signature(d) for d in data},protocol=digest((ROOT/"docs/PREREGISTRATION.md").read_bytes()))
    key=fingerprint(meta)
    s.put("guard","active",dict(study=key))
    s.put("study",key,meta)
    return key


def evaluate(ctx,data,splits,sealed):
    s,c=ctx.store,ctx.config
    results={}
    for d,(dev,estimate) in zip(data,splits,strict=True):
        name=d.task["name"]
        table={}
        probabilities={}
        for arm in c["arms"]:
            with active(ctx,name,arm):
                decision_id=sealed[name][arm]
                plan=s.get("decision",decision_id)
                require(plan["task"]==name and plan["arm"]==arm and plan["study"]==ctx.study,"Frozen plan lineage mismatch")
                t0=time.monotonic()
                final=[]
                for candidate in plan["members"]:
                    key,out=run_fit(ctx,name,arm,"locked_prediction",candidate,dev.all,estimate.X,estimate.ids,plan["jobs"],decision_id)
                    final.append((key,np.array(out["p"])))
                p=sum(v*w for (_,v),w in zip(final,plan["weights"],strict=True))
                probabilities[arm]=p
                rows=[dict(id=str(i),p=r.tolist()) for i,r in zip(estimate.ids,p,strict=True)]
                submission(estimate.ids,estimate.classes,rows)
                metric=measure(estimate.y,p)
                k=f"{ctx.study}/{name}/{arm}"
                obs=dict(study=ctx.study,task=name,arm=arm,decision=decision_id,jobs=[i for i,_ in final],
                         ids=estimate.ids.tolist(),y=estimate.y.tolist(),classes=list(estimate.classes),p=p.tolist(),
                         per_example_loss=losses(estimate.y,p).tolist(),metrics=metric)
                s.put("evaluation",k,obs)
                if not s.has("evaluation_time",k):
                    s.put("evaluation_time",k,dict(wall_s=time.monotonic()-t0))
                table[arm]=dict(metrics=metric,members=plan["members"],weights=plan["weights"],resources=resources(s,ctx.study,name,arm),
                                selection_wall_s=s.get("selection_time",k)["selection_wall_s"],evaluation_wall_s=s.get("evaluation_time",k)["wall_s"])
        pair=paired(estimate.y,probabilities["random"],probabilities["adaptive"])
        pair["status"]=decision(pair["gain"],c["estimated_gain_margin"])
        plan=s.get("decision",sealed[name]["adaptive"])
        gaps=s.get("gap",plan["parent"])
        slices=[]
        for rule in gaps["observations"]["slices"]:
            mask=estimate.X[:,rule["feature"]]>rule["cutoff"]
            if mask.any() and (~mask).any():
                delta=losses(estimate.y,probabilities["direct"])-losses(estimate.y,probabilities["adaptive"])
                slices.append(dict(column=rule["column"],cutoff=rule["cutoff"],n=int(mask.sum()),complement_n=int((~mask).sum()),
                                   gain=float(delta[mask].mean()),complement_gain=float(delta[~mask].mean())))
        results[name]=dict(task=d.task,n=len(d.y),n_estimate=len(estimate.y),classes=list(d.classes),arms=table,paired=pair,
                           errors=comparison(estimate.y,probabilities["random"],probabilities["adaptive"]),slices=slices,
                           gap=plan["parent"],screened=plan["screened"],promoted=plan["development_scores"],blend=plan["blend_test"],
                           transfer_links=sorted({k for h in gaps["rival_hypotheses"] for k in h["previous"]}),
                           skipped_full_promotions=len(plan["screened"])-len(plan["development_scores"]))
    gains=[r["paired"]["gain"] for r in results.values()]
    mean=float(np.mean(gains))
    return dict(study=ctx.study,tasks=results,macro_gain=mean,utility_gate=mean>=c["estimated_gain_margin"] and min(gains)>=-c["maximum_task_harm"],
                human_minutes=None,reviewer_diagnostic_usefulness=None,scope="one sealed IID row estimate per task; no causal or deployment conclusion")


def mobile(result,task_order):
    lines=["# Research results","",f"Mean log-loss gain vs equal-budget random: {result['macro_gain']:+.4f}",
           f"Prespecified predictive gate: {'passed' if result['utility_gate'] else 'not met'}",""]
    for name in task_order:
        r=result["tasks"][name]
        arms=r["arms"]
        lines+= [f"## {name}","",f"{r['n_estimate']} reserved rows. Adaptive {arms['adaptive']['metrics']['loss']:.4f}, random {arms['random']['metrics']['loss']:.4f}.",
                 f"Paired gain {r['paired']['gain']:+.4f}. {r['paired']['status']}.",
                 "Selected: "+", ".join(v["family"] for v in arms["adaptive"]["members"])+".",""]
    lines+=["Actual human review time and real-device verification remain pending.",""]
    return "\n".join(lines).encode()


def run(s,c,stop=None,external=None,proposal=None,plan_only=False):
    validate_config(c)
    protocol_check()
    if external is None:
        require(c==json.loads((ROOT/"config/benchmark.json").read_bytes()) and proposal is None,"The benchmark is frozen")
        data=[public_task(name) for name in c["tasks"]]
    else:
        require(c["approval"]=="reviewed-public-local-only","CSV execution requires reviewed local scope")
        data=[csv_task(external)]
        require(c["tasks"]==[data[0].task["name"]],"CSV task mismatch")
        if proposal:
            validate_proposal(proposal)
            require(proposal["task"]==c["tasks"][0],"Proposal task mismatch")
    study=make_study(s,c,data,proposal)
    reconcile(s)
    if s.has("result",study):
        verify(s)
        return s.get("result",study),dict(new_fits=0,verified_cached_study=True)
    ctx=Context(s,c,study,stop)
    splits=[partitions(d,c["seed"],c["estimate_fraction"]) for d in data]
    frozen={}
    for i,(d,(development,_)) in enumerate(zip(data,splits,strict=True)):
        profile(development.training)
        name=d.task["name"]
        # Fixed rotation prevents always running the adaptive arm last.
        order=c["arms"][i:]+c["arms"][:i]
        ids={part:getattr(development,part).ids.tolist() for part in ("training","screen","promotion","all","half")}
        s.put("partition",f"{study}/{name}",dict(development=ids,estimate_id_hash=fingerprint(splits[i][1].ids.tolist())))
        frozen[name]={}
        for arm in order:
            if s.has("selected",f"{study}/{name}/{arm}"):
                frozen[name][arm]=s.get("selected",f"{study}/{name}/{arm}")["decision"]
            else:
                with active(ctx,name,arm):
                    frozen[name][arm]=research_plan(ctx,name,development,arm,proposal)
    s.put("freeze",study,frozen)
    if plan_only:
        return dict(study=study,frozen=frozen,scored=False),dict(new_fits=ctx.new,cache_hits=ctx.hits)
    result=evaluate(ctx,data,splits,s.get("freeze",study))
    for name,r in result["tasks"].items():
        s.card("improvement",dict(study=study,task=name,evidence=r["gap"],status="proposed",requires="human approval and fresh rows",
               question="Can improved screening preserve random-search diversity?" if r["paired"]["gain"]<=0 else "Does this advantage replicate across independent tasks?",
               falsifier="paired preregistered random comparison on new dataset",measured_gain=r["paired"]["gain"]))
    report=mobile(result,c["tasks"])
    atomic(s.root/"summary.md",report)
    s.put("report",study,dict(sha=digest(report)))
    s.put("result",study,result)
    verify(s)
    return result,dict(new_fits=ctx.new,cache_hits=ctx.hits)


def verify(s):
    kinds=[r[0] for r in s.db.execute("SELECT DISTINCT kind FROM evidence")]
    counts={k:len(s.list(k)) for k in kinds}
    for key,meta in s.list("study"):
        require(fingerprint(meta)==key and s.get("guard","active")["study"]==key,"Study provenance mismatch")
    for kind in ("source","decision","gap","lesson","improvement"):
        for key,doc in s.list(kind):
            require(fingerprint(doc)==key,"Content-addressed record mismatch")
            if kind=="decision" and doc["parent"]:
                gap=s.get("gap",doc["parent"])
                require((gap["study"],gap["task"],gap["arm"])==(doc["study"],doc["task"],doc["arm"]),"Decision/gap lineage mismatch")
            if kind=="gap":
                require(s.get("job",doc["pilot"])["stage"]=="pilot","Invalid baseline parent")
                for source in doc["sources"]:s.get("source",source)
            if kind=="lesson":
                parent=s.get("decision",doc["parent"])
                require(parent["task"]==doc["task"] and parent["arm"]=="adaptive","Lesson from wrong task or policy")
    for key,_ in s.list("receipt"):
        check_job(s,key)
    for key,doc in s.list("evaluation"):
        frozen=s.get("freeze",doc["study"])
        require(frozen[doc["task"]][doc["arm"]]==doc["decision"],"Evaluation outside freeze")
        plan=s.get("decision",doc["decision"])
        pieces=[check_job(s,i) for i in doc["jobs"]]
        for j,piece in zip(doc["jobs"],pieces,strict=True):
            require(piece["ids"]==doc["ids"] and s.get("job",j)["policy"]==doc["decision"],"Wrong final job or row order")
        p=sum(np.array(x["p"])*w for x,w in zip(pieces,plan["weights"],strict=True))
        require(np.allclose(doc["p"],p,atol=1e-12,rtol=0) and measure(doc["y"],p)==doc["metrics"],"Prediction or metric mismatch")
    for key,result in s.list("result"):
        gains=[]
        config=s.get("study",key)["config"]
        require(set(result["tasks"])==set(config["tasks"]),"Missing task in aggregate")
        for name,task in result["tasks"].items():
            evals={arm:s.get("evaluation",f"{key}/{name}/{arm}") for arm in config["arms"]}
            ref=evals["random"]
            for arm,e in evals.items():
                require(e["ids"]==ref["ids"] and e["y"]==ref["y"] and task["arms"][arm]["metrics"]==e["metrics"],"Aggregate/row evidence mismatch")
                require(fingerprint(e["ids"])==s.get("partition",f"{key}/{name}")["estimate_id_hash"],"Wrong estimate IDs")
            gain=evals["random"]["metrics"]["loss"]-evals["adaptive"]["metrics"]["loss"]
            require(abs(gain-task["paired"]["gain"])<=1e-12,"Paired effect mismatch")
            gains.append(gain)
        require(abs(float(np.mean(gains))-result["macro_gain"])<=1e-12,"Mean effect mismatch")
        require(result["study"]==key and digest((s.root/"summary.md").read_bytes())==s.get("report",key)["sha"]==digest(mobile(result,config["tasks"])),"Mobile report mismatch")
    return counts
