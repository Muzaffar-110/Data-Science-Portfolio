"""Trusted local snapshot and historical replay."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from .records import ROOT,Store,canonical,digest,environment,require,writer
from .study import verify

HISTORY="3f9ce965cc3f3e35d80188380b7e76c6814344d304bbc8a99cb6b95254c734ac"


def legacy(regression):
    path=ROOT/"history/Kaggle_Research_Engine_V0_6.zip"
    require(digest(path.read_bytes())==HISTORY,"Historical archive changed")
    with tempfile.TemporaryDirectory() as temp:
        with zipfile.ZipFile(path) as z:z.extractall(temp)
        cmd=["-m","unittest","discover","-s","tests","-v"] if regression else ["run.py","legacy","--work",str(Path(temp)/"work")]
        result=subprocess.run([sys.executable,*cmd],cwd=Path(temp)/"KRE06",capture_output=True,text=True,
                              env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1"))
        require(result.returncode==0,result.stderr)
        return dict(archive=HISTORY,log=result.stderr if regression else json.loads(result.stdout))


def snapshot(work,dest):
    require((work/"evidence.sqlite").is_file() and not dest.exists(),"Missing work or snapshot destination exists")
    with writer(work):
        s=Store(work)
        try: verify(s)
        finally: s.close()
        require(not list(work.glob("evidence.sqlite-*")),"Close writers before backup")
        files={p.name:p.read_bytes() for p in (work/"evidence.sqlite",work/"summary.md") if p.exists()}
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            out=Path(tmp)/"snapshot"
            with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
                for name,content in files.items():z.writestr(name,content)
                z.writestr("metadata.json",canonical(dict(environment=environment(),hashes={k:digest(v) for k,v in files.items()})))
            os.replace(out,dest)


def restore(src,work):
    require(not work.exists(),"Restore needs a fresh work path")
    work.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=work.parent) as tmp,zipfile.ZipFile(src) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and set(names)<={"metadata.json","evidence.sqlite","summary.md"}
                and {"metadata.json","evidence.sqlite"}<=set(names) and sum(i.file_size for i in z.infolist())<256*1024**2,"Unexpected snapshot members")
        meta=json.loads(z.read("metadata.json"))
        require(meta["environment"]==environment() and set(meta["hashes"])==set(names)-{"metadata.json"},"Snapshot environment/schema mismatch")
        new=Path(tmp)/"work";new.mkdir()
        for name,sha in meta["hashes"].items():
            data=z.read(name)
            require(digest(data)==sha,"Snapshot digest mismatch")
            (new/name).write_bytes(data)
        s=Store(new)
        try:verify(s)
        finally:s.close()
        os.replace(new,work)
