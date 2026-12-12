"""OS high-water marks for worker and Git, independent of Python allocation tracing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile

from experiment import (HERE, NEXT, counters, details, digest, encoded, memory, prior,
                        read, require, sources)

PLANS = ["memory", "tree", "stream", "chunks", "delta", "combined"]
ORDERS = [PLANS, PLANS[::-1], PLANS[2:] + PLANS[:2]]
CHILD = r"""
import resource
import runpy
import sys

sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0])["main"]()
worker = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
children = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
print("live-rss", worker, children, file=sys.stderr)
"""
CALIBRATE = r"""
import resource
def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
first = peak()
touched = b"A" * (64 * 1024 * 1024)
print(first, peak())
"""


def units(rss):
    before, after = rss
    require(type(before) is type(after) is int and 0 < before < after, "calibration")
    scale = [n for n in (1, 1024) if 48 * 2**20 <= (after - before) * n <= 80 * 2**20]
    require(len(scale) == 1, "could not establish ru_maxrss units")
    return scale[0]


def one(repo, ids, plan):
    worker = HERE / "worker.py"
    if plan in ("memory", "tree"):
        worker = NEXT.parent / "worker.py"
    elif plan == "stream":
        worker = NEXT / "worker.py"
    command = [*prior.PYTHON, "-c", CHILD, str(worker), "--repo", str(repo), "--job", "lines",
               "--plan", plan, "--stats"]
    with TemporaryFile() as log:
        snapshots, total, _ = memory._session(command, ids, log)
        log.seek(0)
        lines = log.readlines()
    stats = [json.loads(line[10:]) for line in lines if line.startswith(b"live-work ")]
    rss, = [line.split()[1:] for line in lines if line.startswith(b"live-rss ")]
    worker_peak, children_peak = map(int, rss)
    return dict(plan=plan, worker=worker_peak, children=children_peak, work=stats,
                snapshots=snapshots, all=total)


def pins():
    return {**sources(), "resident.py": digest((HERE / "resident.py").read_bytes())}


def verify(data):
    require(data["sha256"] == digest(encoded({k: v for k, v in data.items() if k != "sha256"})),
            "record digest")
    require(data["sources"] == pins() and units(data["calibration"]) == data["scale"], "inputs")
    ids, work, truth = details("transfer")
    require(data["ids"] == ids, "history")
    for order, rows in zip(ORDERS, data["runs"], strict=True):
        for p, r in zip(order, rows, strict=True):
            expect = work["memory"] if p == "memory" else counters(work, "tree" if p == "stream" else p)
            require(r["plan"] == p and encoded(r["work"]) == encoded(expect)
                    and r["snapshots"] == truth["lines"]["snapshots"]
                    and r["all"] == truth["lines"]["all"], "answers or work")
            for field in ("worker", "children"):
                require(type(r[field]) is int and r[field] > 0, "invalid RSS")


def record(repo):
    raw = subprocess.check_output([*prior.PYTHON, "-c", CALIBRATE])
    probe = list(map(int, raw.split()))
    ids = details("transfer")[0]
    data = dict(**prior.environment(), ids=ids, calibration=probe, scale=units(probe),
                sources=pins(), runs=[])
    for order in ORDERS:
        rows = []
        for plan in order:
            result = one(repo, ids, plan)
            print(plan, result["worker"], result["children"], flush=True)
            rows.append(result)
        data["runs"].append(rows)
    data["sha256"] = digest(encoded(data))
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--repo", type=Path, help="transfer repository")
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(read(args.verify.resolve()))
    else:
        if not args.out or args.out.exists():
            parser.error("choose a new --out path")
        data = record(args.repo)
        with args.out.open("xb") as f:
            f.write(encoded(data) + b"\n")
    print("Verified six methods in three independent passes.")
