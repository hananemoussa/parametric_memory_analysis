"""Immutable manifests and a process-safe, content-addressed run store."""
import hashlib
import json
import os
import sqlite3
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = ROOT / "protocol/locked_config.json"
CONFIG = json.loads(CONFIG_PATH.read_text())
RUN = ROOT / "runs/protocol48"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(canonical(value).encode("utf-8"))


def seed_hash(namespace, *parts):
    payload = "|".join(map(str, (CONFIG["seed"], namespace, *parts)))
    return hashlib.sha256(payload.encode("utf-8")).digest()


def snapshot(role, kind="models"):
    ref = CONFIG[role]
    repo = ref["repo"].replace("/", "--")
    return ROOT / f".cache/huggingface/hub/{kind}--{repo}/snapshots" / ref["revision"]


def code_key(*paths):
    return digest({str(path): sha((ROOT / path).read_bytes()) for path in paths})


def atomic(path, payload, *, immutable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        if immutable:
            try:
                os.link(temporary, path)
            except FileExistsError:
                if path.read_bytes() != payload:
                    raise ValueError(f"Frozen file differs: {path}")
        else:
            temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def freeze(path, rows):
    atomic(path, "".join(canonical(row) + "\n" for row in rows).encode("utf-8"), immutable=True)


def read_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


class Records:
    """SQLite shards index immutable results without creating a file per question."""

    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=60)
        self.db.execute("CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        self.db.commit()

    def get(self, key):
        row = self.db.execute("SELECT payload FROM records WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row is not None else None

    def add(self, key, record):
        payload = canonical(record)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO records VALUES (?, ?)", (key, payload))
        return self.get(key)

    def rows(self):
        for (payload,) in self.db.execute("SELECT payload FROM records ORDER BY key"):
            yield json.loads(payload)
