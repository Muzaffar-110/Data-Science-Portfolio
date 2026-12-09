"""Download the exact public SMARD derivative used by external.py."""
import base64
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

SHA = "2d22a6c2c7e78c6fb2512d83c9f56e18e790dc29"
API = "https://api.github.com/repos/NamanSantoki/smard-price-analysis/git/blobs/"
if __name__=="__main__":
    with urlopen(API+SHA,timeout=120) as response:
        payload=json.load(response)
    data=base64.b64decode(payload["content"])
    assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==SHA
    Path(sys.argv[1]).write_bytes(data)
