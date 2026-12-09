"""Allowlisted CPU estimators. Every learned transform lives inside the fitted pipeline."""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from .records import require

SPACE = {"linear":[.2,1.,5.], "pair":[.2,1.], "pca":[.85,.97], "knn":[3,9],
         "forest":[3,8], "boost":[7,15], "prior":[0]}


def recipe(family,value):
    require(family in SPACE and value in SPACE[family],"Unreviewed candidate")
    return {"family":family,"value":value}


def build(c, seed, width):
    family,v=c["family"],c["value"]
    recipe(family,v)
    transforms=[SimpleImputer(strategy="median",keep_empty_features=True)]
    if family in ("linear","pair","pca","knn"):
        transforms.append(StandardScaler())
    if family=="pair":
        transforms.extend([SelectKBest(f_classif,k=min(width,8)),PolynomialFeatures(degree=2,interaction_only=True,include_bias=False),StandardScaler()])
    if family=="pca":
        transforms.append(PCA(n_components=float(v),svd_solver="full"))
    if family in ("linear","pair","pca"):
        model=LogisticRegression(C=v if family!="pca" else 1.,max_iter=400,random_state=seed)
    elif family=="knn":
        model=KNeighborsClassifier(n_neighbors=int(v),weights="distance",algorithm="brute",n_jobs=1)
    elif family=="forest":
        model=RandomForestClassifier(n_estimators=48,max_depth=int(v),min_samples_leaf=2,n_jobs=1,random_state=seed)
    elif family=="boost":
        model=HistGradientBoostingClassifier(max_iter=60,max_leaf_nodes=int(v),l2_regularization=1.,early_stopping=False,random_state=seed)
    else:
        model=DummyClassifier(strategy="prior")
    return make_pipeline(*transforms,model)


def candidate_pool(profile, memory):
    width,n=profile["width"],profile["rows"]
    feasible,probes=[],{}
    for family,values in SPACE.items():
        cols=min(width,8)
        effective=cols*(cols+1)//2 if family=="pair" else width
        projected=8*n*effective*5
        eligible=(projected<memory*1024**2 and not (family=="pair" and width<2)
                  and not (family=="pca" and min(n,width)<2))
        probes[family]=dict(input_width=width,estimated_columns=effective,buffer_bytes=projected,eligible=eligible,
                            basis="five dense design buffers; worker RSS separately observed")
        if eligible and family!="prior":
            feasible.extend(recipe(family,v) for v in values)
    return feasible,probes
