"""Compare deferred and eager native counting on two known live Git histories."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent / "engine"
sys.path.insert(0, str(HERE.parents[1]))
from scan.engine import session
from scan.engine.session import (answers, bench, details, digest, encoded, environment,
                                 execute, experiment, first, invoke, read, require, schedule)
from counts.counts import _reader, _snapshot

METHODS = ("memory", "chunks", "default", "lazy")
CASES = ("transfer", "speedups")
MIN_BLOB = 8192
TRIGGER = 16 * 1024 * 1024


def pins():
    earlier = session.pins()
    require(earlier == read(ENGINE / "sources.json"), "engine source pins")
    own = ("measure.py", "PLAN.md", "lazy.py", "../engine/sources.json")
    return {**{"../engine/" + p: h for p, h in earlier.items()},
            **{p: digest((HERE / p).read_bytes()) for p in own}}


def summarize(groups, counts):
    total = 0
    crossing = None
    amounts = []
    for index, (sizes, row) in enumerate(zip(groups, counts, strict=True), 1):
        require(sizes == sorted(sizes) and all(type(n) is int and n >= 0 for n in sizes)
                and len(sizes) == row["checks"] and sum(sizes) == row["payload_bytes"],
                "changed sizes")
        amounts.append(sum(n for n in sizes if n >= MIN_BLOB))
        total += amounts[-1]
        if crossing is None and total >= TRIGGER:
            crossing = index
    return dict(changed_sizes=groups, by_request=amounts, eligible_bytes=total,
                first_request=crossing, min_blob_bytes=MIN_BLOB, trigger_bytes=TRIGGER)


def eligibility(repo, ids, counts):
    """Predict the first activation request from full Git metadata, outside timing."""
    git = _reader(repo)
    previous = set()
    groups = []
    for revision, row in zip(ids, counts, strict=True):
        paths, sizes, _ = _snapshot(git, revision)
        require(paths == row["paths"], "path count")
        groups.append(sorted(sizes[k] for k in sizes.keys() - previous))
        previous = set(sizes)
    return summarize(groups, counts)


def run_case(name, repo, library):
    ids, work, truth = details(name)
    job = "lines"
    prediction = eligibility(repo, ids, work["tree"])
    reference = answers(repo, ids, job)
    require(first.fingerprints(reference) == truth[job]["snapshots"]
            and first.fingerprints([b"".join(reference)])[0] == truth[job]["all"], "reference")
    runs = []
    for i, order in enumerate(schedule(name, job, METHODS)):
        print(name, i, *order, file=sys.stderr, flush=True)
        samples = {}
        for p in order:
            if p == "memory":
                replies, stats, ticks = execute(repo, ids, job, p)
            elif p == "chunks":
                replies, stats, ticks = experiment.execute(repo, ids, job, p)
            else:
                worker = ENGINE / "native.py" if p == "default" else HERE / "lazy.py"
                replies, stats, ticks = invoke(repo, ids, job, str(library), worker)
            require(replies == reference, (name, p, "output"))
            require(encoded(stats) == encoded(work["memory" if p == "memory" else "tree"]),
                    (name, p, "work"))
            samples[p] = dict(intervals_ns=ticks, total_ns=sum(ticks), work=digest(encoded(stats)),
                              replies=digest(encoded(first.fingerprints(replies))))
        runs.append(dict(order=order, samples=samples))
    return dict(ids=ids, runs=runs, eligibility=prediction)


def verify(data):
    require(digest(encoded({k: v for k, v in data.items() if k != "sha256"})) == data["sha256"],
            "record integrity")
    require(pins() == data["sources"] == read(HERE / "sources.json"), "sources")
    require(set(data["builds"]) == {"portable", "default"}
            and set(data["cases"]) == set(CASES), "design")
    for field in ("python", "implementation", "machine", "git", "system", "compiler"):
        require(type(data[field]) is str and data[field], "environment")
    for p, row in data["builds"].items():
        require(row["flags"] == bench.flags(data["system"], p), "compiler options")
        require(re.fullmatch("[0-9a-f]{64}", row["library_sha256"]), "library digest")
        require(row["backend"] in (("neon", "portable") if p == "default" else ("portable",)),
                "native implementation")
        require(all(type(row[t]) is int and row[t] > 0 for t in ("ns", "load_ns")), "build times")
    for name in CASES:
        ids, work, truth = details(name)
        case = data["cases"][name]
        require(case["ids"] == ids, "commits")
        prediction = case["eligibility"]
        expected = summarize(prediction["changed_sizes"], work["tree"])
        require(encoded(prediction) == encoded(expected), "eligibility")
        for row, order in zip(case["runs"], schedule(name, "lines", METHODS), strict=True):
            require(row["order"] == order and set(row["samples"]) == set(METHODS), "order")
            for p, item in row["samples"].items():
                want = work["memory" if p == "memory" else "tree"]
                require(item["replies"] == digest(encoded(truth["lines"]["snapshots"]))
                        and item["work"] == digest(encoded(want)), "response")
                ticks = item["intervals_ns"]
                require(len(ticks) == len(ids) + 1 and type(item["total_ns"]) is int
                        and item["total_ns"] == sum(ticks) and all(type(t) is int and t > 0 for t in ticks),
                        "clock")


def collect(transfer, local):
    programs = pins()
    require(programs == read(HERE / "sources.json"), "programs")
    data = dict(**environment(), sources=programs, compiler=bench.compiler(), cases={})
    with TemporaryDirectory() as folder:
        root = Path(folder)
        _, data["builds"] = bench.build(root, data["system"])
        library = root / ("default.dylib" if data["system"] == "Darwin" else "default.so")
        require(digest(library.read_bytes()) == data["builds"]["default"]["library_sha256"],
                "library")
        for name in CASES:
            data["cases"][name] = run_case(name, transfer if name == "transfer" else local, library)
    data["sha256"] = digest(encoded(data))
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--transfer", type=Path, help="generated transfer repository from inputs.py")
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--local", type=Path, default=HERE.parents[5])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.verify:
        data = read(args.verify.resolve())
        verify(data)
    else:
        if not args.out or args.out.exists():
            parser.error("specify a new output file")
        data = collect(args.transfer.resolve(), args.local.resolve())
        with args.out.open("xb") as f:
            f.write(encoded(data) + b"\n")
    for name in CASES:
        info = data["cases"][name]["eligibility"]
        print(name, "eligible bytes", info["eligible_bytes"], "first request", info["first_request"])
    print("All 72 worker sessions verified.")
