"""Grade and render the follow-up when new saved predictions arrive."""
import argparse
import fcntl
import os
import subprocess
from datetime import datetime
from pathlib import Path
from time import sleep
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "runs/benchmark72"
FOLLOWUP = STUDY / "progress16"
MODULE = "memory_study.protocol48."
FAMILIES = ("musique", "qasper", "detail", "counterfactual", "qasper_composition", "multifieldqa_en")


def observed_outputs():
    outputs = list((STUDY / "observations").glob("*extra*.sqlite"))
    outputs.extend(FOLLOWUP.glob("counterfactual_extra-*-mc.sqlite"))
    return tuple(sorted((path.name, path.stat().st_mtime_ns) for path in outputs))


def refresh():
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", OMP_NUM_THREADS="1")
    environment["PYTHONPATH"] = os.pathsep.join(str(ROOT / folder)
                                               for folder in ("src", ".cache/protocol48_scoring_runtime",
                                                              ".cache/benchmark_site"))
    environment.setdefault("MPLCONFIGDIR", "/tmp/parametric-multihop-mpl")
    grade = (".venvs/d2l/bin/python", "-m", MODULE + "progress16_grade", *FAMILIES,
             "--workers", "10", "--batch-size", "10")
    report = ("/apps/python/3.10/bin/python", "-m", MODULE + "progress16_report")
    for command in (grade, report):
        subprocess.run(command, cwd=ROOT, env=environment, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--until", type=datetime.fromisoformat,
                        help="Stop refreshing at this ISO timestamp with timezone")
    args = parser.parse_args()
    if args.until and args.until.tzinfo is None:
        parser.error("--until requires a timezone offset")
    FOLLOWUP.mkdir(parents=True, exist_ok=True)
    with (FOLLOWUP / "refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        previous = None
        while True:
            now = datetime.now(ZoneInfo("America/New_York"))
            current = observed_outputs()
            if current != previous:
                print(now.isoformat(timespec="seconds"), len(current), "observed output files", flush=True)
                try:
                    refresh()
                except subprocess.CalledProcessError:
                    if not args.until or now >= args.until:
                        raise
                else:
                    previous = current
            if not args.until or now >= args.until:
                break
            sleep(max(0, min(90, (args.until - now).total_seconds())))


if __name__ == "__main__":
    main()
