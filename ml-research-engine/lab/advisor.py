"""Deterministic research suggestions. Only development evidence is accepted."""
import json
import numpy as np
from .models import SPACE
from .metrics import measure,losses
from .records import ROOT,require

def research_cards():
    return {c["method"]:c for c in json.loads((ROOT/"config/cards.json").read_bytes())}


def validate_proposal(card):
    require(set(card)=={"task","family","question","source","counterevidence","scope"} and card["scope"]=="public-method"
            and card["family"] in SPACE and card["family"]!="prior" and all(isinstance(v,str) and 0<len(v)<=1200 for v in card.values())
            and card["source"].startswith("https://"),"Unreviewed proposal schema or intervention")
    return card


def diagnose(train,screen,probabilities,profile):
    stats=measure(screen.y,probabilities)
    median=np.nanmedian(train.X,axis=0)
    scale=np.nanstd(train.X,axis=0)
    def scale_rows(x):
        return np.clip((np.where(np.isnan(x),median,x)-median)/np.where(scale<1e-9,1.,scale),-8,8)
    a=scale_rows(train.X)
    b=scale_rows(screen.X)
    # Bounded geometry probe independent of the model registry; reference rows are training-only.
    ar=a[:160]
    dist=((b[:120,None,:]-ar[None,:,:])**2).mean(2)
    local=float(np.mean(train.y[dist.argmin(1)]==screen.y[:len(dist)]))
    loss=losses(screen.y,probabilities)
    slices=[]
    for j,column in enumerate(train.columns):
        threshold=float(np.nanquantile(train.X[:,j],.75))
        mask=screen.X[:,j]>threshold
        if min(mask.sum(),(~mask).sum())>=5:
            slices.append(dict(column=str(column),feature=j,cutoff=threshold,n=int(mask.sum()),other=int((~mask).sum()),
                               excess=float(loss[mask].mean()-loss[~mask].mean())))
    pairs=[]
    resid=np.eye(len(train.classes))[screen.y]-probabilities
    for i in range(min(b.shape[1],12)):
        for j in range(i):
            term=b[:,i]*b[:,j]
            signal=float(np.max(abs((term-term.mean())@resid))/(len(b)*(term.std()+1e-8)))
            pairs.append((signal,i,j))
    return dict(pilot=stats,local_purity=local,interaction_proxy=max(pairs,default=(0,None,None)),
                slices=sorted(slices,key=lambda s:-s["excess"])[:3],profile=profile,
                interpretation="Exploratory associations; repeated slice/pair comparisons can exaggerate effects")


def hypotheses(d,prior,proposal=None):
    p=d["profile"]
    err=1-d["pilot"]["accuracy"]
    corr=min(1.,p["high_correlation_pairs"]/max(1,p["width"]*.3))
    signal=min(1.,4*d["interaction_proxy"][0])
    local=d["local_purity"]
    cards=research_cards()
    scores={"linear":.65+(.25 if p["rows"]<150 else 0),
            "pca":.35+.75*corr,"knn":.20+.88*local+(.12 if p["classes"]>3 else 0),
            "pair":.30+.65*signal+.13*(p["width"]<20),"forest":.37+.7*err+.16*(p["width"]>20),
            "boost":.50+.75*err+.20*(p["rows"]>250)}
    signals={"pca":["correlated_pairs",p["high_correlation_pairs"]],"knn":["local_purity",local],
             "pair":["residual_product_proxy",d["interaction_proxy"][0]],"linear":["training_rows",p["rows"]],
             "forest":["pilot_error",err],"boost":["pilot_error",err]}
    result=[]
    for name,score in scores.items():
        related=[r for r in prior if r["family"]==name]
        transfer=0.0 if not related else float(.12*np.tanh(np.mean([r["development_gain"] for r in related])*5))
        boost=.6 if proposal and proposal["family"]==name else 0
        result.append(dict(family=name,priority=float(score+transfer+boost),observed=signals[name],
                           question=proposal["question"] if boost else cards[name]["test"],
                           gap="untested on this task",evidence=cards[name]["url"],counterevidence=cards[name]["limit"],
                           constraint=cards[name]["cost"],historical_reason=cards[name]["historical_reason"],
                           previous=[r["id"] for r in related],transfer_adjustment=transfer,proposal_adjustment=boost,
                           expected_benefit="direction unknown",criterion="positive development gain; confirm frozen policy on separate rows"))
    return sorted(result,key=lambda r:(-r["priority"],r["family"]))


def choose(arm,pool,ranking,count,seed):
    require(0<count<=len(pool),"Insufficient eligible candidates")
    if arm=="random":
        idx=np.random.default_rng(seed).choice(len(pool),count,replace=False)
        return [pool[i] for i in idx]
    by_family={}
    for r in ranking:
        options=[c for c in pool if c["family"]==r["family"]]
        if options:
            # Choose tighter regularisation/reduction on small tasks; depth responds to pilot error.
            pick=int(r["observed"][1]>.28) if r["family"] in ("boost","forest","pair") else int(r["family"]=="pca" and r["observed"][1]>3)
            by_family[r["family"]]=options[min(pick,len(options)-1)]
    ordered=list(by_family.values())
    ordered.extend(c for c in pool if c not in by_family.values())
    return ordered[:count]
