import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

from adapters.offline import predict
from examples.make_fixture import create
from lab.portable import restore,snapshot
from lab.records import ROOT,Store,digest
from lab.study import run,verify

def cli(*args):
    return json.loads(subprocess.run([sys.executable,str(ROOT/"research.py"),*map(str,args)],capture_output=True,text=True,check=True).stdout)

class Operations(unittest.TestCase):
    def test_advisor_inference_transfer_and_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);demo=r/"csv";create(demo);work=r/"work"
            proposal=cli("import-proposal","--file",demo/"proposal.json","--work",work)["id"]
            x=cli("explore","--file",demo/"task.json","--proposal",proposal,"--work",work)
            meta=json.loads((demo/"inference.json").read_bytes());meta["study"]=x["result"]["study"]
            (demo/"inference.json").write_text(json.dumps(meta))
            out=cli("predict","--work",work,"--file",demo/"inference.json","--output",r/"p.csv")
            self.assertEqual(out["rows"],12); self.assertEqual(digest((r/"p.csv").read_bytes()),out["sha256"])
            s=Store(work)
            try:
                before=len(s.list("inference_attempt"))
                predict(s,demo/"inference.json",r/"p.csv")
                self.assertEqual(len(s.list("inference_attempt")),before)
                (demo/"inference.json").write_text(json.dumps(dict(meta,features=meta["features"][::-1])))
                with self.assertRaisesRegex(ValueError,"schema"):predict(s,demo/"inference.json",r/"q.csv")
                lesson=s.list("lesson")[0][0]
                gap=s.list("gap")
                self.assertTrue(any(v.get("proposal") for _,v in gap))
            finally:s.close()
            cli("export-lesson","--id",lesson,"--work",work,"--file",r/"lesson.json")
            transfer=cli("import-lesson","--file",r/"lesson.json","--work",r/"other")
            self.assertTrue(transfer["id"]);self.assertNotIn("ids",json.loads((r/"lesson.json").read_bytes()))
            started=cli("review-start","--work",work)
            stopped=cli("review-end","--work",work,"--review-id",started["review_id"],"--rating","3")
            self.assertGreaterEqual(stopped["minutes"],0)
            self.assertEqual(stopped["rating"],3)

    def test_corrupt_snapshot_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);s=Store(r/"a");s.close()
            snapshot(r/"a",r/"ok.zip")
            with zipfile.ZipFile(r/"ok.zip") as z,zipfile.ZipFile(r/"bad.zip","w") as b:
                for name in z.namelist():b.writestr(name,z.read(name) if name!="evidence.sqlite" else b"incorrect")
            with self.assertRaisesRegex(ValueError,"digest"):restore(r/"bad.zip",r/"restored")
            self.assertFalse((r/"restored").exists())
