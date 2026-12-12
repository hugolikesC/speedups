"""Answer successive Git inventory requests using one verified blob at a time."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / "restart")]
from snapshot import JOBS, analyze, encode
from stream.streaming import Streaming
from trees.trees import advance

PLANS = ("stream", "fused")


def stream(root, job, plan, revisions):
    """Finish one response before requesting the next commit."""
    if plan not in PLANS or job not in JOBS:
        raise ValueError("unknown plan or job")
    cache = None
    if plan == "fused":
        from rows.rows import RowCache
        cache = RowCache()
    trees = {}
    previous = {}
    with Streaming(root) as src:
        for revision in revisions:
            if not re.fullmatch(rb"[0-9a-f]{40}", revision):
                raise ValueError("expected a full lowercase SHA-1 commit ID")
            table, trees, extra = advance(src.root_tree(revision), trees,
                                          lambda ids: src.read_many(ids, "tree"))
            ids = dict.fromkeys(table.values())
            missing = [oid for oid in ids if oid not in previous]
            current = {oid: previous[oid] for oid in ids if oid in previous}
            size = 0
            bodies = src.iter_blobs(missing)
            # zip can keep its last result tuple alive across next(). Drop the body
            # before reading another, even for the first item in a new pipe group.
            for oid in missing:
                body = next(bodies, None)
                if body is None:
                    raise ValueError("too few blob replies")
                size += len(body)
                current[oid] = analyze(job, body)
                del body
            if next(bodies, None) is not None:
                raise ValueError("too many blob replies")
            previous = current
            if cache is None:
                result = encode([[p.hex(), current[table[p]]] for p in sorted(table)])
            else:
                result = cache.encode(table, current)
            stats = dict(paths=len(table), checks=len(missing), payload_bytes=size,
                         git_total=src.calls, requests_total=src.requests, **extra)
            del table, ids, missing, bodies
            yield result, stats
            del result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--job", choices=JOBS, default="structure")
    parser.add_argument("--plan", choices=PLANS, default="fused")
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
