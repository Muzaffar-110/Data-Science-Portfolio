"""Exercise proposal import, research, inference, transfer and cached recovery on generated rows."""
import json
import os
from pathlib import Path
import subprocess
import sys
from make_fixture import create
ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True,exist_ok=False)
    data=folder/"data";create(data)
    work=folder/"work";events=[]
    def cli(*args,workspace=work):
        cmd=[sys.executable,str(ROOT/"research.py"),*map(str,args),"--work",str(workspace)]
        proc=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1"))
        if proc.returncode:raise RuntimeError(proc.stderr)
        events.append(args[0])
        return json.loads(proc.stdout)
    pid=cli("import-proposal","--file",data/"proposal.json")["id"]
    out=cli("explore","--file",data/"task.json","--proposal",pid)
    path=data/"inference.json";manifest=json.loads(path.read_bytes());manifest["study"]=out["result"]["study"]
    path.write_text(json.dumps(manifest,indent=2))
    inference=cli("predict","--file",path,"--output",folder/"probabilities.csv")
    cached=cli("predict","--file",path,"--output",folder/"probabilities.csv")
    assert cached==inference
    k=cli("list","--kind","lesson")[0][0]
    cli("export-lesson","--id",k,"--file",folder/"method.json")
    registered=cli("import-lesson","--file",folder/"method.json",workspace=folder/"next")
    receipt=dict(events=events,study=manifest["study"],proposal=pid,offline_predictions=inference,method_transfer=registered,
                 primary=out["result"]["tasks"]["public_demo"]["paired"],source="fully synthetic local test; no competition involved")
    (folder/"rehearsal.json").write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
