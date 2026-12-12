"""Produce exact JSON-lines inventories of committed Python files in a local repository."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import incremental as inc
from git_history import History

JOBS = {"lines": inc.lines, "structure": inc.structure}


def namespace(job):
    """Isolate results by checker, format, interpreter and selected parser settings."""
    settings = [1, job, sys.implementation.name, sys.version, sys.platform,
                sys.flags.optimize, sys.getrecursionlimit(), sys.warnoptions,
                getattr(sys, "get_int_max_str_digits", lambda: None)(),
                sha256(Path(inc.__file__).read_bytes()).hexdigest(),
                sha256(Path(__file__).read_bytes()).hexdigest()]
    return sha256(json.dumps(settings, ensure_ascii=True).encode()).hexdigest()


def analyze(job, payload):
    """Use JSON arrays for the existing immutable tuple results."""
    answer = JOBS[job](payload)
    if job == "structure" and answer[0] == "ok":
        return ["ok", answer[1], [list(row) for row in answer[2]]]
    return list(answer)


def one(root, revision, job, directory=None):
    """Run one committed snapshot. Reuse only current content IDs, regardless of path."""
    if revision != "HEAD" and not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", revision):
        raise ValueError("provide HEAD or a full lowercase Git commit ID")
    if job not in JOBS:
        raise ValueError("expected lines or structure")
    src = History(root)
    table = src.tree(revision.encode("ascii"))
    by_id = dict.fromkeys(table.values())
    previous = {}
    if directory is not None:
        from store import store
        key = namespace(job)
        previous = store.load(directory, key)
    missing = [oid for oid in by_id if oid.decode("ascii") not in previous]
    current = {oid.decode("ascii"): previous[oid.decode("ascii")]
               for oid in by_id if oid.decode("ascii") in previous}
    size = 0
    for oid, payload in zip(missing, src.blobs(missing), strict=True):
        size += len(payload)
        current[oid.decode("ascii")] = analyze(job, payload)
    snapshot = [[path.hex(), current[table[path].decode("ascii")]] for path in sorted(table)]
    if directory is not None:
        store.save(directory, key, current)
    stats = dict(paths=len(table), checks=len(missing), git_calls=src.calls, payload_bytes=size,
                 entries=len(table))
    return [snapshot], stats


def encode(snapshot):
    return json.dumps(snapshot, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii") + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="local checkout")
    parser.add_argument("--job", choices=JOBS, default="structure")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--cache", type=Path, help="dedicated trusted results directory")
    group.add_argument("--together", action="store_true",
                       help="all revisions are available in consecutive first-parent order")
    parser.add_argument("--stats", action="store_true", help="write work counts to stderr")
    parser.add_argument("revisions", nargs="*", help="HEAD or full Git IDs. Default is HEAD")
    args = parser.parse_args()
    if args.together:
        if not args.revisions or any(not re.fullmatch(r"[a-f0-9]{40}", rev)
                                     for rev in args.revisions):
            parser.error("together needs consecutive 40-digit lowercase Git IDs, oldest first")
        from once.batch import batch
        snapshots, stats = batch(args.repo, args.revisions, args.job)
    else:
        if len(args.revisions) > 1:
            parser.error("supply one revision, or add --together for consecutive snapshots")
        revision = args.revisions[0] if args.revisions else "HEAD"
        snapshots, stats = one(args.repo, revision, args.job, args.cache)
    for row in snapshots:
        sys.stdout.buffer.write(encode(row))
    if args.stats:
        print("snapshot-work", json.dumps(stats, separators=(",", ":")), file=sys.stderr)


if __name__ == "__main__":
    main()
