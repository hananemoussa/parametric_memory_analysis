"""Recover pinned RedPajama replay into one immutable, memory-mapped token stream."""
import fcntl
import hashlib
import json
import os
import re
import signal
import tempfile
from pathlib import Path

from .store import CONFIG, ROOT, RUN, atomic, canonical, digest, read_jsonl, seed_hash, sha, snapshot

REPLAY = CONFIG["entigraph"]
CACHE = ROOT / ".cache/protocol48_entigraph_replay"
MANIFEST = RUN / "manifests/entigraph_replay/manifest.json"
DTYPE = "<u2"


def file_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024**2), b""):
            h.update(block)
    return h.hexdigest()


def read_manifest(*, verify=False):
    import numpy as np

    if not MANIFEST.is_file():
        raise RuntimeError("Prepared EntiGraph replay is unavailable")
    record = json.loads(MANIFEST.read_text())
    archive = REPLAY["replay_archive"]
    if (record["dataset"] != REPLAY["replay_repo"]
            or record["archive"]["repo"] != archive["repo"]
            or record["archive"]["revision"] != archive["revision"]
            or record["archive"]["builder"] != archive["builder"]
            or record["input_rows"] != archive["train_rows"]
            or record["tokenizer"] != CONFIG["base"] or record["dtype"] != DTYPE
            or record["pack"] != REPLAY["pack"]
            or record["seed"] != CONFIG["seed"]):
        raise ValueError("Prepared replay provenance differs from the locked recipe")
    path = CACHE / f'{record["sha256"]}.u16'
    if path.stat().st_size != record["tokens"] * np.dtype(DTYPE).itemsize:
        raise ValueError("Prepared replay token count differs from its manifest")
    if verify and file_sha(path) != record["sha256"]:
        raise ValueError("Prepared replay checksum mismatch")
    return record, np.memmap(path, dtype=DTYPE, mode="r")


def filters():
    """Use evaluator text only while filtering general replay, never in the trainer."""
    import ahocorasick

    sources, questions = set(), set()
    inputs = []
    for directory in sorted((RUN / "manifests").iterdir()):
        query_file = directory / "evaluator/queries.jsonl"
        source_file = directory / "writer/sources.jsonl"
        if source_file.is_file():
            inputs.append((str(source_file.relative_to(RUN)), file_sha(source_file)))
            sources.update(row["source_hash"] for row in read_jsonl(source_file))
        if not query_file.is_file():
            continue
        inputs.append((str(query_file.relative_to(RUN)), file_sha(query_file)))
        for row in read_jsonl(query_file):
            text = row["question"]
            if row["benchmark"] == "platinum":
                text = text.rsplit("\n\nQuestion: ", 1)[-1].removesuffix("\nAnswer:")
            elif row["benchmark"] == "mmlu_pro":
                text = text.rsplit("Question:\n", 1)[-1].split("\nOptions:\n", 1)[0]
            if text.strip():
                questions.add(text)
    matcher = ahocorasick.Automaton()
    for text in sorted(questions):
        matcher.add_word(text, True)
    matcher.make_automaton()
    return sources, matcher, dict(manifests=digest(inputs), sources=len(sources),
                                  questions=len(questions), match="exact source sha256 or literal question substring")


def fetch_shard(session, url, destination, attempts=3):
    ref = session.head(url, allow_redirects=False, timeout=30)
    ref.raise_for_status()
    expected = ref.headers.get("x-linked-etag", "").strip('"')
    size = int(ref.headers["x-linked-size"])
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Archived shard has no SHA-256 in its Hub metadata")
    import requests

    for attempt in range(attempts):
        hasher = hashlib.sha256()
        try:
            with session.get(url, stream=True, timeout=(20, 90)) as response, destination.open("wb") as output:
                response.raise_for_status()
                for block in response.iter_content(4 * 1024**2):
                    output.write(block)
                    hasher.update(block)
            if destination.stat().st_size == size and hasher.hexdigest() == expected:
                return expected, size
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            if attempt == attempts - 1:
                raise
    raise ValueError("Downloaded archive shard did not match the pinned Hub SHA-256 and length")


def build(staging):
    import numpy as np
    import pyarrow as pa
    import requests
    from transformers import AutoTokenizer

    archive = REPLAY["replay_archive"]
    directory = f'plain_text/1.0.0/{archive["builder"]}'
    origin = f'https://huggingface.co/datasets/{archive["repo"]}/resolve/{archive["revision"]}/{directory}'
    session = requests.Session()
    response = session.get(f"{origin}/dataset_info.json", timeout=40)
    response.raise_for_status()
    info = response.json()
    split = info["splits"]["train"]
    if split["num_examples"] != archive["train_rows"] or not split["shard_lengths"]:
        raise ValueError("Unexpected original RedPajama split metadata")
    lengths = split["shard_lengths"]
    if sum(lengths) != split["num_examples"]:
        raise ValueError("Historical shard counts do not add up")
    source_hashes, matcher, filter_ref = filters()
    tokenizer = AutoTokenizer.from_pretrained(snapshot("base"), local_files_only=True)
    eos = tokenizer.eos_token_id
    if eos is None or len(tokenizer) > np.iinfo(np.uint16).max + 1:
        raise ValueError("Tokenizer cannot be stored losslessly as 16-bit tokens")

    raw = staging / "source.arrow"
    spool = staging / "unsorted.u16"
    refs = []
    shard_refs = []
    input_rows = 0
    excluded_sources = excluded_questions = 0
    transient_peak = 0
    spool_bytes = 0
    with spool.open("wb") as output:
        for index, expected_rows in enumerate(lengths):
            name = f'{info["dataset_name"]}-train-{index:05d}-of-{len(lengths):05d}.arrow'
            # The historical cache names use the dataset name, with a hyphen before the split.
            shard_sha, size = fetch_shard(session, f"{origin}/{name}", raw)
            shard_rows = 0
            with pa.memory_map(str(raw), "r") as file:
                reader = pa.ipc.open_stream(file)
                for batch in reader:
                    array = batch.column(batch.schema.get_field_index("text"))
                    for start in range(0, len(array), 64):
                        keep = []
                        for text in array.slice(start, 64).to_pylist():
                            if not isinstance(text, str):
                                raise ValueError("Replay contains a non-text document")
                            identity = f'train/{input_rows:09d}'
                            input_rows += 1
                            shard_rows += 1
                            if sha(text.encode("utf-8")) in source_hashes:
                                excluded_sources += 1
                            elif next(matcher.iter(text), None) is not None:
                                excluded_questions += 1
                            else:
                                keep.append((identity, text))
                        if not keep:
                            continue
                        encoded = tokenizer([text for _, text in keep], add_special_tokens=False,
                                            truncation=False, return_attention_mask=False, verbose=False)["input_ids"]
                        for (identity, _), ids in zip(keep, encoded, strict=True):
                            ids.append(eos)
                            tokens = np.asarray(ids, dtype=DTYPE)
                            refs.append((seed_hash("entigraph-replay", identity), identity, spool_bytes, len(ids)))
                            output.write(tokens.tobytes())
                            spool_bytes += tokens.nbytes
            if shard_rows != expected_rows:
                raise ValueError(f"Row count mismatch for {name}")
            transient_peak = max(transient_peak, size + spool_bytes)
            shard_refs.append(dict(name=name, sha256=shard_sha, bytes=size, rows=shard_rows))
            raw.unlink()
            print(canonical({"shards": index + 1, "total_shards": len(lengths), "rows": input_rows,
                             "excluded_sources": excluded_sources, "excluded_questions": excluded_questions}),
                  flush=True)

    if input_rows != archive["train_rows"] or not refs or len(refs) + excluded_sources + excluded_questions != input_rows:
        raise ValueError("Unexpected prepared replay coverage")
    final = staging / "replay.u16"
    refs.sort()
    output_hash = hashlib.sha256()
    with spool.open("rb") as source, final.open("wb") as destination:
        for _, _, offset, length in refs:
            source.seek(offset)
            tokens = source.read(length * np.dtype(DTYPE).itemsize)
            if len(tokens) != length * np.dtype(DTYPE).itemsize:
                raise ValueError("Incomplete replay token spool")
            destination.write(tokens)
            output_hash.update(tokens)
        destination.flush()
        os.fsync(destination.fileno())
    spool.unlink()
    transient_peak = max(transient_peak, 2 * spool_bytes)

    record = dict(dataset=REPLAY["replay_repo"], archive=dict(repo=archive["repo"], revision=archive["revision"],
                  builder=archive["builder"], source_checksums_available=False),
                  historical_metadata_sha=sha(response.content), input_rows=input_rows, rows=len(refs),
                  excluded_sources=excluded_sources, excluded_questions=excluded_questions,
                  filters=filter_ref, shards=shard_refs, tokenizer=CONFIG["base"], eos_token_id=eos, dtype=DTYPE,
                  pack=REPLAY["pack"], seed=CONFIG["seed"], token_order="SHA256(2027|entigraph-replay|train/<zero-based-row>)",
                  tokens=spool_bytes // np.dtype(DTYPE).itemsize, sha256=output_hash.hexdigest(),
                  preparation_code_sha=file_sha(Path(__file__)))
    return final, record, transient_peak


def prepare():
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "prepare.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if MANIFEST.is_file():
            record, tokens = read_manifest(verify=True)
            print(canonical({"status": "READY", "rows": record["rows"], "tokens": len(tokens), "reused": True}))
            return
        with tempfile.TemporaryDirectory(prefix="stage-", dir=CACHE) as name:
            final, record, transient_peak = build(Path(name))
            token_path = CACHE / f'{record["sha256"]}.u16'
            if file_sha(final) != record["sha256"]:
                raise ValueError("Prepared token stream failed checksum verification")
            final.replace(token_path)
            atomic(MANIFEST, (canonical(record) + "\n").encode(), immutable=True)
        cleanup = RUN / "cleanup.csv"
        with cleanup.open("a") as log:
            fcntl.flock(log.fileno(), fcntl.LOCK_EX)
            log.write(f'entigraph-replay-temporary-files,2,{transient_peak},0,0,'
                      f'staged Arrow and token spool removed; retained one verified {token_path.stat().st_size}-byte scratch token stream\n')
        print(canonical({"status": "READY", "rows": record["rows"], "tokens": record["tokens"],
                         "scratch_data_files": 1, "project_manifest_files": 1, "sha256": record["sha256"]}), flush=True)


if __name__ == "__main__":
    def stop(signum, _):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, stop)
    prepare()
