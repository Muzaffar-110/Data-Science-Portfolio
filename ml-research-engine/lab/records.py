"""Immutable evidence in SQLite. One transaction publishes each JSON payload + digest."""
import hashlib
import json
import os
import platform
import sqlite3
import uuid
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 1


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return digest(canonical(value))


def environment():
    files = sorted((ROOT / "lab").glob("*.py")) + [ROOT / "run.py"]
    return {"architecture":platform.machine(),"logical_cpus":os.cpu_count(),"engine": "adaptive-protocol-1", "source": fingerprint({p.name: digest(p.read_bytes()) for p in files}),
            "python": platform.python_version(), "platform": platform.platform(),
            "packages": {n: version(n) for n in ("scikit-learn","numpy","scipy","psutil","threadpoolctl")}}


@contextmanager
def writer(directory):
    """OS releases the advisory lock if a process dies. A leftover file is harmless."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "writer.lock").open("a+b") as f:
        if os.name == "nt":
            import msvcrt
            if f.tell() == 0:
                f.write(b"0")
                f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class Store:
    def __init__(self, directory):
        self.root = Path(directory)
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root / "evidence.sqlite")
        v=self.db.execute("PRAGMA user_version").fetchone()[0]
        require(v in (0,1),"Unsupported evidence schema")
        require(not self.db.execute("SELECT 1 FROM sqlite_master WHERE name='evidence'").fetchone() or self.db.execute("PRAGMA application_id").fetchone()[0]==1263682865,"Incompatible evidence store; use a new folder")
        self.db.execute("PRAGMA application_id=1263682865")
        self.db.execute("PRAGMA user_version=1")
        self.db.execute("CREATE TABLE IF NOT EXISTS evidence(kind TEXT, id TEXT, payload BLOB, sha TEXT, PRIMARY KEY(kind,id))")

    def close(self):
        self.db.close()

    def get(self, kind, key):
        row = self.db.execute("SELECT payload,sha FROM evidence WHERE kind=? AND id=?", (kind,key)).fetchone()
        require(row is not None, f"Missing {kind} {key}")
        require(digest(row[0]) == row[1], f"Corrupt {kind} {key}")
        return json.loads(row[0])

    def has(self, kind, key):
        return self.db.execute("SELECT 1 FROM evidence WHERE kind=? AND id=?", (kind,key)).fetchone() is not None

    def put(self, kind, key, obj):
        data = canonical(obj)
        if self.has(kind,key):
            require(canonical(self.get(kind,key)) == data, f"Conflicting immutable {kind} {key}")
        else:
            with self.db:
                self.db.execute("INSERT INTO evidence VALUES (?,?,?,?)", (kind,key,data,digest(data)))
        return key

    def card(self, kind, obj):
        return self.put(kind, fingerprint(obj), obj)

    def list(self, kind):
        ids = self.db.execute("SELECT id FROM evidence WHERE kind=? ORDER BY rowid", (kind,)).fetchall()
        return [(k,self.get(kind,k)) for (k,) in ids]

    def event(self, kind, **fields):
        return self.put(kind, uuid.uuid4().hex, fields)


def atomic(path, data):
    path = Path(path)
    tmp = path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    tmp.write_bytes(data)
    os.replace(tmp,path)
