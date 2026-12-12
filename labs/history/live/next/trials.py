"""Counterbalanced sessions for four workers answering one Git request at a time."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import platform
from random import Random
import subprocess
import sys
from tempfile import TemporaryFile
from time import perf_counter_ns

from inputs import ALL, CASES, HERE, PROJECTS, answers, details, jobs
import study as first
from exchange import _invoke, PYTHON
from trial import read
from work import digest, encoded, require

PLANS = ("memory", "tree", "stream", "fused")
SEED = 697193
LIVE = HERE.parent


def sources():
    original = first.sources()
    require(original == read(LIVE / "sources.json"), "changed prior source")
    own = ("PLAN.md", "worker.py", "inputs.py", "trials.py", "stream/streaming.py",
           "rows/rows.py", "edge/generate.py", "fixtures.json", "../sources.json")
    return {**{"../" + p: h for p, h in original.items()},
            **{p: digest((HERE / p).read_bytes()) for p in own}}


def schedule(name, job, plans=PLANS):
    rng = Random(SEED + 2 * ALL.index(name) + first.JOBS.index(job))
    sequence = [list(plans)]
    for _ in range(2):
        block = [[plans[(i + d) % 4] for d in (0, 1, 3, 2)] for i in range(4)]
        rng.shuffle(block)
        sequence.extend(block)
    pairs = Counter(pair for row in sequence[1:] for pair in zip(row, row[1:]))
    require(len(pairs) == 12 and set(pairs.values()) == {2}, "unbalanced order")
    for column in zip(*sequence[1:]):
        require(Counter(column) == {p: 2 for p in plans}, "unbalanced position")
    return sequence


def invoke(repo, ids, job, plan, worker):
    command = [*PYTHON, str(worker), "--repo", str(repo), "--job", job, "--plan", plan, "--stats"]
    requests = [oid.encode("ascii") for oid in ids]
    replies = []
    with TemporaryFile() as log:
        ticks = [perf_counter_ns()]
        try:
            _invoke(command, requests, log, replies, ticks, True)
        except Exception:
            log.seek(0)
            sys.stderr.buffer.write(log.read())
            raise
        ticks.append(perf_counter_ns())
        log.seek(0)
        prefix = b"live-work "
        work = [json.loads(line[len(prefix):]) for line in log if line.startswith(prefix)]
    return replies, work, [b - a for a, b in zip(ticks, ticks[1:])]


def execute(repo, ids, job, plan):
    require(plan in PLANS, "unknown plan")
    directory = LIVE if plan in ("memory", "tree") else HERE
    return invoke(repo, ids, job, plan, directory / "worker.py")


def measure(repo, name, job, ids, work, truth, repeat):
    outputs = answers(repo, ids, job)
    require(first.fingerprints(outputs) == truth["snapshots"]
            and first.fingerprints([b"".join(outputs)])[0] == truth["all"], "full reference")
    rounds = []
    for i, order in enumerate(schedule(name, job)[:9 if repeat else 1]):
        print(name, job, i, *order, file=sys.stderr, flush=True)
        stats = {}
        for plan in order:
            replies, actual, intervals = execute(repo, ids, job, plan)
            require(outputs == replies, (name, job, plan, "reply"))
            require(encoded(actual) == encoded(work["memory" if plan == "memory" else "tree"]),
                    (name, job, plan, "work"))
            stats[plan] = dict(intervals_ns=intervals, total_ns=sum(intervals),
                               work=digest(encoded(actual)),
                               snapshots=digest(encoded(first.fingerprints(replies))))
        rounds.append(dict(order=order, results=stats))
    return rounds


def environment():
    return dict(python=platform.python_version(), implementation=platform.python_implementation(),
                system=platform.system(), machine=platform.machine(),
                git=subprocess.check_output(["git", "--version"], text=True).strip())


def verify(data, repeat=True):
    require(data["sha256"] == digest(encoded({k: v for k, v in data.items() if k != "sha256"})),
            "record digest")
    require(sources() == data["sources"] == read(HERE / "sources.json"), "programs")
    require(data["seed"] == SEED and set(data["runs"]) == set(ALL), "design")
    for field in ("python", "implementation", "system", "machine", "git"):
        require(type(data[field]) is str and data[field], "metadata")
    for name in ALL:
        ids, work, truth = details(name)
        item = data["runs"][name]
        require(ids == item["ids"] and set(jobs(name)) == set(item["jobs"]), "inputs")
        for job in jobs(name):
            recorded = item["jobs"][job]
            expected = schedule(name, job)[:9 if repeat else 1]
            for row, order in zip(recorded, expected, strict=True):
                require(row["order"] == order and set(row["results"]) == set(PLANS), "order")
                for plan in PLANS:
                    sample = row["results"][plan]
                    ticks = sample["intervals_ns"]
                    require(len(ticks) == len(ids) + 1 and all(type(t) is int and t > 0 for t in ticks)
                            and type(sample["total_ns"]) is int and sample["total_ns"] == sum(ticks),
                            "clocks")
                    baseline = work["memory" if plan == "memory" else "tree"]
                    require(sample["work"] == digest(encoded(baseline)), "work")
                    require(sample["snapshots"] == digest(encoded(truth[job]["snapshots"])), "replies")


def experiment(temporary, objects, local, repeat):
    pins = sources()
    require(pins == read(HERE / "sources.json"), "programs")
    record = dict(**environment(), sources=pins, seed=SEED, runs={})
    for name in ALL:
        repo = local if name == "speedups" else (temporary if name in CASES else objects) / name
        ids, work, truth = details(name)
        require(first.expected(repo, ids) == [{k: v for k, v in row.items()
                                              if k not in ("git_total", "requests_total")}
                                             for row in work["tree"]], (name, "inputs"))
        observations = {job: measure(repo, name, job, ids, work, truth[job], repeat)
                        for job in jobs(name)}
        record["runs"][name] = dict(ids=ids, jobs=observations)
    record["sha256"] = digest(encoded(record))
    verify(record, repeat)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", type=Path, help="new output file")
    action.add_argument("--replay", action="store_true", help="one session per method")
    action.add_argument("--verify", type=Path, help="recording to check offline")
    parser.add_argument("--fixtures", type=Path, help="stress repositories built with inputs.py")
    parser.add_argument("--objects", type=Path, help="earlier requests, flask and pytest repositories")
    parser.add_argument("--local", type=Path, default=HERE.parents[3],
                        help="checkout of speedups with pinned ancestors")
    args = parser.parse_args()
    if args.verify:
        verify(read(args.verify.resolve()))
        print("Recording and source digests verified.")
        return
    if not args.fixtures or not args.objects or (args.measure and args.measure.exists()):
        parser.error("supply both repository directories and use a fresh output path")
    data = experiment(args.fixtures.resolve(), args.objects.resolve(), args.local.resolve(),
                      bool(args.measure))
    if args.measure:
        with args.measure.open("xb") as stream:
            stream.write(encoded(data) + b"\n")
    print("All worker outputs, work counts and schedules agree.")


if __name__ == "__main__":
    main()
