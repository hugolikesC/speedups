"""Stream full Python file results, one commit ID and one reply at a time."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "restart")]
from snapshot import History, JOBS, analyze, encode

PLANS = ("memory", "tree")


def _bodies(src, missing):
    # Bound transient storage even when the first request needs every file.
    for start in range(0, len(missing), 32):
        yield from src.read_many(missing[start:start + 32], "blob")


def stream(root, job, plan, revisions):
    """Yield immutable encoded answers and work counts. Retain only the last snapshot."""
    if plan not in PLANS or job not in JOBS:
        raise ValueError("unknown plan or job")
    trees = {}
    previous = {}
    if plan == "tree":
        from pipe.reader import Reader
        from trees.trees import advance
        connection = Reader(root)
    else:
        connection = nullcontext(History(root))
    with connection as src:
        for revision in revisions:
            if not re.fullmatch(rb"[0-9a-f]{40}", revision):
                raise ValueError("expected a full lowercase SHA-1 commit ID")
            if plan == "tree":
                table, trees, extra = advance(src.root_tree(revision), trees,
                                              lambda ids: src.read_many(ids, "tree"))
            else:
                table = src.tree(revision)
                extra = {}
            ids = dict.fromkeys(table.values())
            missing = [oid for oid in ids if oid not in previous]
            current = {oid: previous[oid] for oid in ids if oid in previous}
            bodies = _bodies(src, missing) if plan == "tree" else src.blobs(missing)
            size = 0
            for oid, body in zip(missing, bodies, strict=True):
                size += len(body)
                current[oid] = analyze(job, body)
            # Release the source bytes and old answers before waiting on the caller.
            if missing:
                del body
            del bodies
            previous = current
            result = encode([[p.hex(), current[table[p]]] for p in sorted(table)])
            stats = dict(paths=len(table), checks=len(missing), payload_bytes=size,
                         git_total=src.calls, **extra)
            if plan == "tree":
                stats["requests_total"] = src.requests
            del table, ids, missing
            yield result, stats
            del result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--job", choices=JOBS, default="structure")
    parser.add_argument("--plan", choices=PLANS, default="tree")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()
    requests = (line.removesuffix(b"\n") for line in sys.stdin.buffer)
    for output, stats in stream(args.repo, args.job, args.plan, requests):
        if args.stats:
            print("live-work", json.dumps(stats, separators=(",", ":")), file=sys.stderr,
                  flush=True)
        sys.stdout.buffer.write(output)
        sys.stdout.buffer.flush()
        del output


if __name__ == "__main__":
    main()
