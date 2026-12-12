"""Measure live requests, a disk handoff and an offline batch on the same commits."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import subprocess
import sys

from exchange import HERE, RESTART, run

sys.path.insert(0, str(RESTART))
from work import digest, encoded, require
from trial import read as read_restart
from counts.counts import expected
from oracle.reference import reference

PROJECTS = ("requests", "flask", "pytest", "speedups")
JOBS = ("structure", "lines")
PLANS = ("memory", "tree", "resume", "together")
SEED = 315091
TRANSFER = RESTART / "transfer"


def where(name):
    return RESTART if name == "speedups" else TRANSFER / name


def revisions(name):
    return (where(name) / "revisions.txt").read_text(encoding="ascii").splitlines()


def earlier(name):
    return read_restart(RESTART / "results.json" if name == "speedups"
                        else TRANSFER / "recordings" / (name + ".json"))


def sources():
    local = ["study.py", "exchange.py", "worker.py", "PLAN.md", "counts.json",
             "counts/counts.py", "pipe/reader.py", "trees/trees.py"]
    other = ["../restart/" + n for n in read_restart("sources.json") if n.endswith(".py")]
    other.extend(("../restart/sources.json", "../restart/results.json"))
    for name in PROJECTS:
        prefix = "../restart/" + ("" if name == "speedups" else "transfer/" + name + "/")
        other.extend([prefix + "revisions.txt", prefix + "inventory.json"])
        if name != "speedups":
            other.append("../restart/transfer/recordings/" + name + ".json")
    return {key: digest((HERE / key).read_bytes()) for key in local + other}


def orders(name, job):
    rng = Random(SEED + 2 * PROJECTS.index(name) + JOBS.index(job))
    rows = [list(PLANS)]
    for _ in range(2):
        labels = list(PLANS)
        rng.shuffle(labels)
        block = [[labels[(i + j) % 4] for j in (0, 1, 3, 2)] for i in range(4)]
        rng.shuffle(block)
        rows.extend(block)
    pairs = Counter(pair for row in rows[1:] for pair in zip(row, row[1:]))
    require(len(pairs) == 12 and set(pairs.values()) == {2}, "unbalanced pairs")
    for column in zip(*rows[1:]):
        require(Counter(column) == {p: 2 for p in PLANS}, "unbalanced positions")
    return rows


def work(name):
    counts = read_restart(HERE / "counts.json")[name]
    inv = read_restart(where(name) / "inventory.json")
    require(revisions(name) == inv["revisions"] and len(counts) == len(inv["revisions"]) == 16,
            "different history")
    original = inv["stats"]
    report = dict(together=original["together"], resume=original["resume"], memory=[], tree=[])
    processes = objects = 0
    for row, saved in zip(counts, report["resume"], strict=True):
        common = {k: row[k] for k in ("checks", "paths", "payload_bytes")}
        require(all(saved[k] == n for k, n in common.items()), "different baseline work")
        processes += 1 + int(row["checks"] > 0)
        objects += 1 + row["checks"] + row["trees_read"]
        report["memory"].append(dict(**common, git_total=processes))
        report["tree"].append(dict(**row, git_total=1, requests_total=objects))
    return report


def fingerprints(replies):
    return [[len(r), sha256(r).hexdigest()] for r in replies]


def verify_series(record, name, job, repeat):
    expected_work = work(name)
    truth = earlier(name)["jobs"][job]
    require(record["snapshots"] == truth["snapshots"] and record["all"] == truth["all"],
            "unexpected output")
    schedule = orders(name, job)
    if not repeat:
        schedule = schedule[:1]
    for row, order in zip(record["rounds"], schedule, strict=True):
        require(row["order"] == order and set(row["observations"]) == set(PLANS), "order")
        for plan, obs in row["observations"].items():
            durations = obs["intervals_ns"]
            require(len(durations) == 17 and all(type(t) is int and t > 0 for t in durations)
                    and type(obs["total_ns"]) is int and obs["total_ns"] == sum(durations),
                    "clock")
            require(obs["work_sha256"] == digest(encoded(expected_work[plan])), "work digest")
            require(obs["snapshots_sha256"] == digest(encoded(truth["snapshots"]))
                    and obs["all"] == truth["all"], "answer digest")


def series(root, name, job, repeat):
    ids = revisions(name)
    original = earlier(name)["jobs"][job]
    expected_work = work(name)
    replies = [(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
               for row in reference(root, ids, job)]
    require(fingerprints(replies) == original["snapshots"]
            and fingerprints([b"".join(replies)])[0] == original["all"], "reference output")
    record = dict(snapshots=original["snapshots"], all=original["all"], rounds=[])
    schedule = orders(name, job)
    for i, order in enumerate(schedule if repeat else schedule[:1]):
        print(name, job, i, *order, file=sys.stderr, flush=True)
        observations = {}
        for plan in order:
            output, stats, ticks = run(root, ids, job, plan)
            require(output == replies, plan + " answer mismatch")
            require(encoded(stats) == encoded(expected_work[plan]), plan + " work mismatch")
            observations[plan] = dict(intervals_ns=ticks, total_ns=sum(ticks),
                                      work_sha256=digest(encoded(stats)),
                                      snapshots_sha256=digest(encoded(fingerprints(output))),
                                      all=fingerprints([b"".join(output)])[0])
        record["rounds"].append(dict(order=order, observations=observations))
    verify_series(record, name, job, repeat)
    return record


def verify(record, repeat=True):
    require(record["sha256"] == digest(encoded(
        {k: v for k, v in record.items() if k != "sha256"})), "record digest")
    require(record["sources"] == sources() == read_restart(HERE / "sources.json"), "source pins")
    require(record["seed"] == SEED and record["projects"] == list(PROJECTS)
            and record["jobs"] == list(JOBS) and set(record["runs"]) == set(PROJECTS), "design")
    for field in ("python", "implementation", "machine", "system", "git"):
        require(type(record[field]) is str and record[field], "metadata")
    for name in PROJECTS:
        case = record["runs"][name]
        require(case["revisions"] == revisions(name) and set(case["jobs"]) == set(JOBS),
                "project or revision mismatch")
        for job in JOBS:
            verify_series(case["jobs"][job], name, job, repeat)


def collect(objects, local, repeat):
    pins = sources()
    require(pins == read_restart(HERE / "sources.json"), "changed program")
    record = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                  system=platform.system(), machine=platform.machine(), sources=pins, seed=SEED,
                  git=subprocess.check_output(["git", "--version"], text=True).strip(),
                  jobs=list(JOBS), projects=list(PROJECTS), runs={})
    for name in PROJECTS:
        root = local if name == "speedups" else objects / name
        ids = revisions(name)
        require(expected(root, ids) == read_restart(HERE / "counts.json")[name],
                "different inputs")
        jobs = {job: series(root, name, job, repeat) for job in JOBS}
        record["runs"][name] = dict(revisions=ids, jobs=jobs)
    record["sha256"] = digest(encoded(record))
    verify(record, repeat)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", type=Path, help="parent of three external Git repositories")
    mode.add_argument("--replay", type=Path, help="same inputs, one check per method")
    mode.add_argument("--verify", type=Path, help="check results offline")
    parser.add_argument("--local", type=Path, default=HERE.parents[2],
                        help="speedups checkout including all pinned commits")
    parser.add_argument("--out", type=Path, help="new output file")
    args = parser.parse_args()
    if args.verify:
        verify(read_restart(args.verify.resolve()))
        print("Verified recording.")
        return
    if args.measure and (not args.out or args.out.exists()):
        parser.error("use --out with a new path")
    data = collect((args.measure or args.replay).resolve(), args.local.resolve(), bool(args.measure))
    if args.measure:
        with args.out.open("xb") as out:
            out.write(encoded(data) + b"\n")
    print("All outputs, work counts and orders agree.")


if __name__ == "__main__":
    main()
