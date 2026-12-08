"""Resume completed experiments only if inputs, code and ledger still match."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from benchmark import ROOT, EXPECTED, DATA_HASH, ARCHIVE, ARCHIVE_HASH, digest

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("csv",type=Path)
    args=parser.parse_args()
    if digest(args.csv)!=DATA_HASH or digest(ARCHIVE)!=ARCHIVE_HASH:
        raise SystemExit("Input checksum mismatch")
    for model in ("ridge","ridge_wide","lear","lightgbm"):
        for track in EXPECTED if model=="ridge" else ("prices","both"):
            stem=ROOT/"results"/f"{model}-{track}"
            meta=stem.with_suffix(".json")
            ledger=stem.with_suffix(".csv")
            if meta.exists() and ledger.exists():
                m=json.loads(meta.read_text())
                if (m["code"]==digest(ROOT/"benchmark.py") and m["data"]==DATA_HASH
                    and m["sha256"]==digest(ledger)):
                    print("Verified checkpoint",stem.name)
                    continue
            subprocess.run([sys.executable,str(ROOT/"benchmark.py"),str(args.csv),model,track],check=True)
if __name__=="__main__":
    main()
