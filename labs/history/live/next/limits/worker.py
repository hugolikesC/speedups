"""Use verified chunks for counts and optionally a persistent Git change listing."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1]), str(HERE.parents[2] / "restart")]
from chunks.chunks import Chunked
from snapshot import JOBS, analyze, encode

ALLOWED = {"lines": ("chunks", "delta", "combined"), "structure": ("delta", "cached")}


def stream(root, job, plan, revisions):
    if plan not in ALLOWED.get(job, ()):
        raise ValueError("unknown plan for this job")
    if plan == "chunks":
        from trees.trees import advance
        directories = nullcontext(None)
    else:
        from delta.delta import Delta
        directories = Delta(root)
    cache = None
    if plan == "cached":
        from rows.rows import RowCache
        cache = RowCache()
    trees = {}
    previous = {}
    with Chunked(root) as src, directories as changes:
        for revision in revisions:
            if not re.fullmatch(rb"[0-9a-f]{40}", revision):
                raise ValueError("expected a full lowercase SHA-1 commit ID")
            root_id = src.root_tree(revision)
            if changes is None:
                table, trees, extra = advance(root_id, trees, lambda ids: src.read_many(ids, "tree"))
                processes = src.calls
            else:
                table = changes.tree(revision)
                extra = {}
                processes = src.calls + changes.calls
            ids = dict.fromkeys(table.values())
            missing = [oid for oid in ids if oid not in previous]
            current = {oid: previous[oid] for oid in ids if oid in previous}
            size = 0
            if plan in ("combined", "chunks"):
                for oid, answer in zip(missing, src.iter_counts(missing), strict=True):
                    size += answer[0]
                    current[oid] = answer
            else:
                bodies = src.iter_blobs(missing)
                for oid in missing:
                    body = next(bodies, None)
                    if body is None:
                        raise ValueError("too few blobs")
                    size += len(body)
                    current[oid] = analyze(job, body)
                    del body
                if next(bodies, None) is not None:
                    raise ValueError("too many blobs")
                del bodies
            previous = current
            if cache is None:
                result = encode([[p.hex(), current[table[p]]] for p in sorted(table)])
            else:
                result = cache.encode(table, current)
            stats = dict(paths=len(table), checks=len(missing), payload_bytes=size,
                         git_total=processes, requests_total=src.requests, **extra)
            del table, missing, ids
            yield result, stats
            del result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--job", choices=JOBS, default="lines")
    parser.add_argument("--plan", choices=("chunks", "delta", "combined", "cached"), default="combined")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()
    if args.plan not in ALLOWED[args.job]:
        parser.error("choose one of " + ", ".join(ALLOWED[args.job]) + " for this job")
    requests = (line.removesuffix(b"\n") for line in sys.stdin.buffer)
    for output, stats in stream(args.repo, args.job, args.plan, requests):
        if args.stats:
            print("live-work", json.dumps(stats, separators=(",", ":")), file=sys.stderr, flush=True)
        sys.stdout.buffer.write(output)
        sys.stdout.buffer.flush()
        del output


if __name__ == "__main__":
    main()
