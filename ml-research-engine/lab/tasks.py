"""Permission, split and representation boundaries for numeric tabular classification."""
import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import train_test_split
from .records import digest, fingerprint, require

PUBLIC = {
    "wine": (load_wine, "one wine sample", "https://doi.org/10.24432/C5PC7J"),
    "wdbc": (load_breast_cancer, "one diagnostic case", "https://doi.org/10.24432/C5DW2B"),
    "digits": (load_digits, "one digit image represented by 64 numeric cells", "https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits"),
}


@dataclass
class Data:
    X: np.ndarray
    y: np.ndarray
    ids: np.ndarray
    columns: tuple
    classes: tuple
    task: dict

    def part(self, indices):
        return Data(self.X[indices], self.y[indices], self.ids[indices], self.columns, self.classes, self.task)


@dataclass
class Development:
    training: Data
    screen: Data
    promotion: Data
    all: Data
    half: Data


def admit(X, y, ids, columns, classes, task):
    X, y, ids = np.asarray(X, dtype=float), np.asarray(y), np.asarray(ids, dtype=str)
    require(X.ndim == 2 and y.ndim == ids.ndim == 1 and len(X) == len(y) == len(ids), "Feature/label/ID mismatch")
    require(35 <= len(y) <= 20000 and 1 <= X.shape[1] <= 128, "Task outside reviewed size bounds")
    require(len(columns) == X.shape[1] and len(set(columns)) == len(columns), "Invalid feature schema")
    require(len(set(ids)) == len(ids) and all(ids), "Duplicate or empty row identifier")
    require(not np.isinf(X).any() and len(classes) >= 2 and len(classes) <= 20, "Invalid value or class count")
    require(np.array_equal(np.unique(y), np.arange(len(classes))), "Class vocabulary mismatch")
    seen, keep = {}, []
    for i, row in enumerate(X):
        key = np.where(row == 0, 0., np.where(np.isnan(row), np.nan, row)).tobytes()
        if key in seen:
            require(y[seen[key]] == y[i], "Conflicting labels on identical observations")
        else:
            seen[key] = i
            keep.append(i)
    require(np.bincount(y[keep]).min() >= 12, "Insufficient class support for nested partitions")
    task = dict(task, duplicate_rows_removed=len(y)-len(keep), metric="multiclass log_loss", direction="minimise",
                split="stratified IID row benchmark", output="class-ordered probabilities", external_data=False)
    return Data(X[keep], y[keep], ids[keep], tuple(columns), tuple(classes), task)


def public_task(name, role="development_benchmark"):
    require(role == "development_benchmark" and name in PUBLIC, "Unsupported data role or task")
    loader, unit, source = PUBLIC[name]
    data = loader()
    return admit(data.data, data.target, [str(i) for i in range(len(data.target))], data.feature_names,
                 list(map(str,data.target_names)), dict(name=name, unit=unit, source=source, licence="CC BY 4.0",
                 scope="local research; official competition scoring and external transfer require new approval"))


def csv_task(manifest_path):
    path = Path(manifest_path).resolve()
    m = json.loads(path.read_bytes())
    keys = {"name","file","sha256","id","target","features","unit","source","licence","approval","validation","inference_features"}
    require(set(m) == keys and m["approval"] == "reviewed-public-local-only" and m["validation"] == "IID", "Invalid rights or split contract")
    require(re.fullmatch(r"[a-z][a-z0-9_]{1,30}", m["name"]) and m["name"] not in PUBLIC, "Invalid task name")
    require(m["source"] and m["unit"] and m["licence"] in {"CC0","CC BY 4.0","public domain"}, "Unreviewed source rights")
    cols = m["features"]
    require(isinstance(cols,list) and cols == m["inference_features"] and 1<=len(cols)<=128 and len(set(cols))==len(cols)
            and m["id"] != m["target"] and not {m["id"],m["target"]}.intersection(cols), "Inference schema or label leakage")
    file = (path.parent/m["file"]).resolve()
    require(file.parent == path.parent and file.suffix.lower()==".csv" and file.stat().st_size<=32*1024**2, "Invalid CSV path/size")
    require(digest(file.read_bytes())==m["sha256"], "CSV fingerprint mismatch")
    with file.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames==[m["id"],*cols,m["target"]],"CSV columns/order mismatch")
        rows=[]
        for row in reader:
            require(None not in row and len(rows)<20000,"Invalid row or size")
            rows.append(row)
    labels=[r[m["target"]] for r in rows]
    require(all(labels),"Missing label")
    classes,y=np.unique(labels,return_inverse=True)
    X=[[float(r[c]) if r[c] not in ("","NA") else np.nan for c in cols] for r in rows]
    return admit(X,y,[r[m["id"]] for r in rows],cols,classes.tolist(),{k:m[k] for k in ("name","unit","source","licence","sha256")})


def partitions(data, seed, fraction):
    def split(index, size, offset):
        return train_test_split(index, test_size=size, random_state=seed+offset, stratify=data.y[index])
    dev, estimate=split(np.arange(len(data.y)),fraction,0)
    rest,promote=split(dev,.2,1)
    train,screen=split(rest,.25,2)
    half,_=split(train,.5,3)
    sets=[set(index) for index in (train,screen,promote,estimate)]
    require(sum(map(len,sets))==len(set.union(*sets))==len(data.y),"Partition overlap or incomplete coverage")
    parts=[data.part(i) for i in (train,screen,promote,dev,half)]
    return Development(*parts),data.part(estimate)


def signature(d):
    return fingerprint([d.task, d.columns, d.classes, d.ids.tolist(), digest(d.X.tobytes()),digest(d.y.tobytes())])


def profile(d):
    cols=[]
    for j,name in enumerate(d.columns):
        x=d.X[:,j]
        ok=np.isfinite(x)
        require(ok.any(),"Feature entirely missing in training")
        u=np.unique(x[ok])
        if ok.all() and len(u)==len(d.classes) and all(len(np.unique(d.y[x==v]))==1 for v in u):
            raise ValueError("Possible target proxy; human review required")
        cols.append({"name":str(name),"missing":int((~ok).sum()),"unique":len(u),"std":float(x[ok].std())})
    clean=np.nan_to_num(d.X-np.nanmedian(d.X,axis=0))
    norm=clean/(np.linalg.norm(clean,axis=0)+1e-12)
    corr=np.triu(abs(norm.T@norm),1)
    return dict(rows=len(d.y),width=len(cols),classes=len(d.classes),columns=cols,
                high_correlation_pairs=int((corr>.90).sum()),constant=sum(c["unique"]==1 for c in cols),
                missing=sum(c["missing"] for c in cols),class_balance=(np.bincount(d.y)/len(d.y)).tolist())
