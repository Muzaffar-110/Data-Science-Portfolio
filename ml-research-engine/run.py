"""CPU-first scientific research engine. All execution and artifacts are local."""
import argparse
import json
import sys
import time
from pathlib import Path
from lab.advisor import validate_proposal
from lab.portable import legacy,restore,snapshot
from lab.records import ROOT,Store,require,writer
from lab.study import run,verify
from lab.tasks import csv_task


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["plan","benchmark","explore","verify","snapshot","restore","history","regress06","list","import-proposal","import-lesson","export-lesson","review-start","review-end"])
    p.add_argument("--work",type=Path,default=Path("work"))
    p.add_argument("--file",type=Path)
    p.add_argument("--proposal")
    p.add_argument("--kind",default="gap")
    p.add_argument("--stop-after",type=int)
    p.add_argument("--id")
    p.add_argument("--review-id")
    p.add_argument("--rating",type=int,choices=range(1,6))
    p.add_argument("--config",type=Path,help="Optional approved alternate for local CSV studies")
    args=p.parse_args()
    w=args.work.resolve()
    require(w!=ROOT and ROOT/"history" not in [w,*w.parents],"Invalid output directory")
    if args.action in ("history","regress06"):
        out=legacy(args.action=="regress06")
    elif args.action in ("restore","snapshot"):
        require(args.file is not None,"Specify --file")
        if args.action=="restore":restore(args.file,w)
        else:snapshot(w,args.file.resolve())
        out={"action":args.action,"completed":True}
    else:
        if args.action in ("verify","list","review-start","review-end"):
            require((w/"evidence.sqlite").is_file(),"Evidence store missing")
        with writer(w):
            s=Store(w)
            try:
                if args.action in ("benchmark","plan","explore"):
                    c=json.loads((args.config or ROOT/"config/benchmark.json").read_bytes())
                    external=None
                    proposal=None
                    if args.action=="explore":
                        require(args.file is not None,"Provide a reviewed CSV task manifest")
                        external=args.file
                        c.update(tasks=[csv_task(external).task["name"]],approval="reviewed-public-local-only")
                        if args.proposal:proposal=s.get("proposal",args.proposal)
                    else:
                        require(not args.proposal and not args.file,"Benchmark accepts only frozen inputs")
                    if args.stop_after is not None: require(args.stop_after>=1,"Invalid interruption checkpoint")
                    out,execution=run(s,c,args.stop_after,external,proposal,args.action=="plan")
                    out=dict(execution=execution,result=out)
                elif args.action=="verify":
                    out=verify(s)
                elif args.action=="import-proposal":
                    require(args.file and args.file.stat().st_size<12000,"Small method JSON required")
                    out={"id":s.card("proposal",validate_proposal(json.loads(args.file.read_bytes())))}
                elif args.action=="export-lesson":
                    require(args.file and not args.file.exists() and args.id,"Specify lesson --id and a new --file")
                    v=s.get("lesson",args.id)
                    card={k:v[k] for k in ("task","family","scope","measure","development_gain")}
                    card["source_record"]=args.id
                    with args.file.open("x",encoding="utf-8") as f:json.dump(card,f,indent=2)
                    out={"exported":args.id}
                elif args.action=="import-lesson":
                    import math
                    from lab.models import SPACE
                    require(args.file and args.file.stat().st_size<5000,"Small reviewed method record required")
                    v=json.loads(args.file.read_bytes())
                    require(set(v)=={"task","family","scope","measure","development_gain","source_record"}
                            and v["family"] in SPACE and math.isfinite(v["development_gain"])
                            and v["scope"]=="public-method, development only; revalidate on each task"
                            and v["measure"]=="promotion loss relative to empirical class prior"
                            and len(v["source_record"])==64,"Invalid transferable lesson")
                    out={"id":s.card("imported_lesson",v)}
                elif args.action=="review-start":
                    study=s.get("guard","active")["study"]
                    out={"review_id":s.event("review_start",study=study,utc=time.time())}
                elif args.action=="review-end":
                    start=s.get("review_start",args.review_id)
                    require(args.rating is not None,"Provide a 1–5 human usefulness rating")
                    out={"minutes":(time.time()-start["utc"])/60,"rating":args.rating}
                    s.put("human_review",args.review_id,out)
                else:
                    out=s.list(args.kind)
            finally:s.close()
    print(json.dumps(out,indent=2,allow_nan=False))

if __name__=="__main__":
    try: main()
    except (ValueError,OSError,RuntimeError,KeyError) as err:
        print(f"STOP: {err}",file=sys.stderr)
        sys.exit(2)
