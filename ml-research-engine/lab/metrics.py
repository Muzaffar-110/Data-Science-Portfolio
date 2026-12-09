"""Evidence and prespecified decisions. This module has no advisor or estimator dependency."""
import numpy as np
from .records import require


def validate(p, n, k):
    p=np.asarray(p,float)
    require(p.shape==(n,k) and n>0 and k>=2 and np.isfinite(p).all() and (p>=0).all() and (p<=1+1e-12).all()
            and np.allclose(p.sum(1),1,atol=1e-9,rtol=0),"Invalid class probabilities")
    return p


def losses(y,p):
    y=np.asarray(y)
    require(y.ndim==1 and np.issubdtype(y.dtype,np.integer),"Misaligned target")
    p=validate(p,len(y),np.asarray(p).shape[-1])
    require((y>=0).all() and (y<p.shape[1]).all(),"Unknown label")
    return -np.log(np.maximum(p[np.arange(len(y)),y],1e-15))


def measure(y,p):
    y=np.asarray(y)
    p=np.asarray(p)
    l=losses(y,p)
    success=p.argmax(1)==y
    conf=p.max(1)
    calibration=[]
    for i in range(5):
        mask=(conf>=i/5)&((conf<(i+1)/5) if i<4 else (conf<=1+1e-12))
        if mask.any():
            calibration.append(dict(bin=i,n=int(mask.sum()),accuracy=float(success[mask].mean()),confidence=float(conf[mask].mean())))
    return dict(loss=float(l.mean()),accuracy=float(success.mean()),n=len(y),loss_p90=float(np.quantile(l,.9)),
                max_loss=float(l.max()),ece=float(sum(v["n"]*abs(v["accuracy"]-v["confidence"]) for v in calibration)/len(y)),
                calibration=calibration)


def comparison(y,a,b):
    y=np.asarray(y)
    a,b=np.asarray(a).argmax(1),np.asarray(b).argmax(1)
    return dict(disagreement=float((a!=b).mean()),both_wrong=int(((a!=y)&(b!=y)).sum()),
                corrected=int(((a!=y)&(b==y)).sum()),introduced=int(((a==y)&(b!=y)).sum()))


def decision(gain, margin):
    if not np.isfinite(gain):
        return "invalid"
    return "supported within scope" if gain>=margin else "not supported" if gain<=0 else "inconclusive"


def paired(y,reference,challenger,seed=5001):
    delta=losses(y,reference)-losses(y,challenger)
    groups=[delta[y==k] for k in np.unique(y)]
    rng=np.random.default_rng(seed)
    draws=sum(rng.choice(g,size=(1000,len(g)),replace=True).sum(axis=1) for g in groups)/len(y)
    return dict(gain=float(delta.mean()),interval95=np.quantile(draws,[.025,.975]).tolist(),
                scope="conditional stratified row bootstrap; fixed fitted predictors")


def submission(ids,classes,rows):
    require(len(ids)>0 and len(set(ids))==len(ids) and len(set(classes))==len(classes),"Invalid expected IDs/classes")
    require(all(set(r)=={"id","p"} for r in rows) and [r["id"] for r in rows]==list(ids),"Submission schema or row alignment")
    validate([r["p"] for r in rows],len(ids),len(classes))
