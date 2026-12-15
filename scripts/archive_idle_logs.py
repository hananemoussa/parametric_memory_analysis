"""Bundle old Slurm logs and verify their contents before removing the loose copies."""
import argparse
import os
from datetime import date, datetime
from pathlib import Path
import stat
import subprocess
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs"
ARCHIVES = ROOT / "artifacts" / "log_archives"


def snapshot(path):
    info = path.lstat()
    return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def archive_logs(before, apply):
    sources = {}
    for path in sorted(LOGS.iterdir()):
        stamp = snapshot(path)
        _, _, mode, size, modified, _ = stamp
        if not stat.S_ISREG(mode) or datetime.fromtimestamp(modified / 1e9).date() >= before:
            continue
        if path.suffix in (".log", ".out", ".err") or (path.suffix == ".txt" and size == 0):
            sources[path] = stamp

    archive = ARCHIVES / f"slurm-before-{before.isoformat()}.tar.gz"
    size = sum(stamp[3] for stamp in sources.values())
    print(f"{len(sources):,} files, {size:,} bytes, archive {archive.relative_to(ROOT)}", flush=True)
    if not apply or not sources:
        return
    if archive.exists() or archive.is_symlink():
        raise FileExistsError(archive)

    ARCHIVES.mkdir(parents=True, exist_ok=True)
    names = b"".join(os.fsencode(path.relative_to(ROOT)) + b"\0" for path in sources)
    with NamedTemporaryFile(prefix=archive.name + ".", dir=ARCHIVES) as staged:
        subprocess.run(
            ["tar", "--create", "--gzip", "--file", staged.name, "--no-recursion", "--null", "--files-from=-"],
            cwd=ROOT, input=names, check=True,
        )
        subprocess.run(["tar", "--compare", "--gzip", "--file", staged.name], cwd=ROOT, check=True)
        if any(snapshot(path) != stamp for path, stamp in sources.items()):
            raise RuntimeError("A log changed during archival. The loose files are still available.")
        os.fsync(staged.fileno())
        os.link(staged.name, archive)

    removed = 0
    removed_bytes = 0
    for path, stamp in sources.items():
        if snapshot(path) == stamp:
            path.unlink()
            removed += 1
            removed_bytes += stamp[3]
    print(f"Archived {removed:,} files. Net reduction: {removed_bytes - archive.stat().st_size:,} bytes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=date.fromisoformat, required=True, help="archive logs older than this date")
    parser.add_argument("--apply", action="store_true", help="create and verify the archive, then remove loose copies")
    args = parser.parse_args()
    archive_logs(args.before, args.apply)
