"""Rebuild public-checkout historical ledgers without distributing delivery-level data."""
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"models"/"v1_1a"))
import benchmark as b
from threadpoolctl import threadpool_limits

def main(source):
    assert b.digest(source)==b.DATA_HASH
    with TemporaryDirectory() as temp:
        work=Path(temp)
        subprocess.run(["node",root/"baseline/engine.js","replay",source,work/"v1"],check=True)
        ledger=work/"v1/predictions.csv"
        assert b.digest(ledger)=="c5f9cafd287f9ae4abd7544fcc2647e867fd862c51592e50efb72720a983b715"
        # The public replay supplies the proven identical V1 ledger in a temporary container.
        # The accepted distribution separately checks the original archive at byte level.
        b.ARCHIVE=work/"reference.zip"
        with zipfile.ZipFile(b.ARCHIVE,"w") as z:
            z.write(ledger,"results/predictions.csv")
        b.ARCHIVE_HASH=b.digest(b.ARCHIVE)
        output=root/"results"/"rebuilt"
        for model in ("ridge","ridge_wide","lear","lightgbm"):
            for track in b.EXPECTED if model=="ridge" else ("prices","both"):
                b.experiment(source,model,track,output)
                name=f"{model}-{track}.json"
                target=json.loads((root/"models"/"v1_1a"/"results"/name).read_text())
                result=json.loads((output/name).read_text())
                for group in ("overall","negative","spike"):
                    for metric in ("mae","rmse","bias"):
                        assert abs(result[group][metric]-target[group][metric])<1e-7
if __name__=="__main__":
    with threadpool_limits(1):
        main(Path(sys.argv[1]).resolve())
