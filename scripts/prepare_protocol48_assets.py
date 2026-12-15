"""Populate only the requested pinned snapshots in the existing HF cache."""
import argparse
from concurrent.futures import ThreadPoolExecutor

from huggingface_hub import snapshot_download

from memory_study.protocol48.store import CONFIG, ROOT


def fetch(role):
    entry = CONFIG[role]
    datasets = {"fictionalqa", "platinum", "mmlu_pro"}
    patterns = {
        "teacher": ["*.json", "*.jinja", "*.safetensors", "merges.txt", "vocab.json"],
        "platinum": ["main/*.parquet"],
        "fictionalqa": ["joined_qa/*.parquet"],
        "mmlu_pro": ["data/*.parquet"],
        "e5": ["*.json", "model.safetensors", "vocab.txt", "pytorch_model.bin"],
    }
    path = snapshot_download(
        entry["repo"], revision=entry["revision"], repo_type="dataset" if role in datasets else "model",
        allow_patterns=patterns[role], token=False, cache_dir=ROOT / ".cache/huggingface/hub",
        max_workers=4,
    )
    print(f"{role} {path}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("roles", nargs="+")
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=min(len(args.roles), 3)) as pool:
        list(pool.map(fetch, args.roles))
