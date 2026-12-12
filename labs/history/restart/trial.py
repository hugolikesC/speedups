"""Time a series of independent Python processes with full results on stdout."""
from __future__ import annotations

import argparse
from itertools import permutations
import json
from pathlib import Path
import platform
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from snapshot import HERE
from work import COMMITS, PLANS, digest, encoded, inventory, require

JOBS = ("structure", "lines")
SEED = 907513


def stable(paths):
    return {name: digest((HERE / name).read_bytes()) for name in paths}


def sources():
    paths = ("PLAN.md", "revisions.txt", "inventory.json", "snapshot.py", "work.py",
             "trial.py", "../git_history.py", "../incremental.py", "../strong/control.py",
             "oracle/reference.py", "once/batch.py", "store/store.py")
    return stable(paths)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate keys")
    return data


def invalid(token):
    raise ValueError("unexpected JSON constant " + token)


def read(path):
    return json.loads((HERE / path).read_bytes(), object_pairs_hook=unique, parse_constant=invalid)


def orders(job):
    rows = [list(order) for order in permutations(PLANS)]
    rng = Random(SEED + JOBS.index(job))
    rng.shuffle(rows)
    return rows


def command(root, job, plan, revision, cache):
    args = [sys.executable, "-I", "-B", "-S", str(HERE / "snapshot.py"), "--repo", str(root),
            "--job", job, "--stats"]
    if plan == "together":
        args.extend(["--together", *COMMITS])
    else:
        if plan == "resume":
            args.extend(["--cache", str(cache)])
        args.append(revision)
    return args


def call(args, expected, counts, cache):
    start = perf_counter_ns()
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    elapsed = perf_counter_ns() - start
    if proc.returncode:
        sys.stderr.buffer.write(proc.stderr)
        raise RuntimeError("worker failed")
    require(proc.stdout == expected, "results differ from full evaluation")
    prefix = b"snapshot-work "
    lines = [line for line in proc.stderr.splitlines() if line.startswith(prefix)]
    require(len(lines) == 1, "missing or duplicate work counts")
    actual = json.loads(lines[0][len(prefix):], object_pairs_hook=unique, parse_constant=invalid)
    require(actual == counts, "different work")
    stored = sum(f.stat().st_size for f in cache.rglob("*") if f.is_file()) if cache else 0
    return dict(ns=elapsed, output=len(proc.stdout), sha256=digest(proc.stdout), stats=actual,
                saved_bytes=stored)


def group(root, job, plan, expected, workload):
    with TemporaryDirectory() as tmp:
        cache = Path(tmp) / "history" if plan == "resume" else None
        indices = [None] if plan == "together" else COMMITS
        outputs = [b"".join(expected)] if plan == "together" else expected
        return [call(command(root, job, plan, rev, cache), truth, counts, cache)
                for rev, truth, counts in zip(indices, outputs, workload["stats"][plan], strict=True)]


def reference(root, job):
    from oracle.reference import reference as full
    # Serialize the independent outcome separately from the worker's encoder.
    rows = full(root, COMMITS, job)
    require(len(rows) == len(COMMITS), "incomplete reference")
    return [(json.dumps(row, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
             + "\n").encode("ascii") for row in rows]


def job_run(root, job, workload, dry_run):
    expected = reference(root, job)
    joined = b"".join(expected)
    print(job, "reference ready", len(joined), "bytes", file=sys.stderr, flush=True)
    out = dict(snapshots=[[len(row), digest(row)] for row in expected],
               all=[len(joined), digest(joined)], rounds=[])
    for index, order in enumerate([list(PLANS)] + ([] if dry_run else orders(job))):
        print(job, "replay" if dry_run else f"round {index}", *order, file=sys.stderr, flush=True)
        records = {plan: group(root, job, plan, expected, workload) for plan in order}
        out["rounds"].append(dict(order=order, calls=records))
    return out


def record(root, dry_run=False):
    root = root.resolve()
    require(sources() == read("sources.json"), "source pins")
    workload = inventory(root)
    require(workload == read("inventory.json"), "changed history")
    result = dict(implementation=platform.python_implementation(), python=platform.python_version(),
                  system=platform.system(), machine=platform.machine(), seed=SEED, sources=sources(),
                  git=subprocess.check_output(["git", "--version"], text=True).strip(), jobs={})
    for job in JOBS:
        result["jobs"][job] = job_run(root, job, workload, dry_run)
    result["sha256"] = digest(encoded(result))
    verify(result, dry_run)
    return result


def verify(recording, dry_run=False):
    files = sources()
    require(recording["sources"] == files == read("sources.json"), "source mismatch")
    require(recording["sha256"] == digest(encoded(
        {k: v for k, v in recording.items() if k != "sha256"})), "result digest")
    require(recording["seed"] == SEED and set(recording["jobs"]) == set(JOBS), "study design")
    require(all(type(recording[k]) is str and recording[k] for k in
                ("implementation", "python", "git", "machine", "system")), "metadata")
    inv = read("inventory.json")
    require(inv["revisions"] == COMMITS, "revision order")
    for job, result in recording["jobs"].items():
        group_order = [list(PLANS)] + ([] if dry_run else orders(job))
        require(len(result["snapshots"]) == len(COMMITS), "snapshots")
        require(sum(pair[0] for pair in result["snapshots"]) == result["all"][0], "bytes")
        for size, sha in [*result["snapshots"], result["all"]]:
            require(type(size) is int and size > 0 and len(sha) == 64
                    and set(sha) <= set("0123456789abcdef"), "output description")
        for row, order in zip(result["rounds"], group_order, strict=True):
            require(row["order"] == order and set(row["calls"]) == set(PLANS), "order")
            for plan, records in row["calls"].items():
                truth = [result["all"]] if plan == "together" else result["snapshots"]
                for obs, stats, answer in zip(records, inv["stats"][plan], truth, strict=True):
                    require(type(obs["ns"]) is int and obs["ns"] > 0, "clock")
                    require([obs["output"], obs["sha256"]] == answer, "changed output")
                    require(obs["stats"] == stats
                            and all(type(v) is int for v in obs["stats"].values()), "different work")
                    saved = obs["saved_bytes"]
                    require(type(saved) is int and (saved > 0 if plan == "resume" else saved == 0),
                            "file size")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay", type=Path, help="full checkout, one comparison per job")
    mode.add_argument("--measure", type=Path, help="full checkout for the timed series")
    mode.add_argument("--verify", type=Path, help="check a saved recording without Git")
    parser.add_argument("--out", type=Path, help="new file for the timed observations")
    args = parser.parse_args()
    if args.measure:
        if not args.out or args.out.exists():
            parser.error("choose an unused --out path for the new recording")
        data = record(args.measure)
        with args.out.open("xb") as out:
            out.write(encoded(data) + b"\n")
        print("Saved and verified all measurements.")
    elif args.replay:
        record(args.replay, dry_run=True)
        print("Reproduced all output and work counts.")
    else:
        verify(read(args.verify.resolve()))
        print("Verified saved data.")


if __name__ == "__main__":
    main()
