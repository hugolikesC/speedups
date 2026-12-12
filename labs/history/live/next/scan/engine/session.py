"""Does counting in C help a worker that also waits for Git and hashes each blob?"""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / "test"), str(NEXT / "limits"), str(NEXT)]
import bench
import experiment
from inputs import answers, details
from trials import digest, encoded, environment, execute, first, invoke, read, require, schedule

METHODS = ("memory", "chunks", "portable", "default")
CASES = ("transfer", "speedups")


def pins():
    own = ("session.py", "native.py", "PLAN.md", "../test/bench.py", "../scan.c",
           "../scanner.py", "../../limits/sources.json")
    current = experiment.sources()
    require(current == read(NEXT / "limits" / "sources.json"), "earlier programs")
    return {**{"../../limits/" + p: h for p, h in current.items()},
            **{p: digest((HERE / p).read_bytes()) for p in own}}


def run_case(name, repo, libraries):
    ids, work, truth = details(name)
    job = "lines"
    reference = answers(repo, ids, job)
    require(first.fingerprints(reference) == truth[job]["snapshots"], "different job output")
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
                replies, stats, ticks = invoke(repo, ids, job, str(libraries[p]), HERE / "native.py")
            require(replies == reference, (p, "output"))
            require(encoded(stats) == encoded(work["memory" if p == "memory" else "tree"]),
                    (p, "work"))
            samples[p] = dict(intervals_ns=ticks, total_ns=sum(ticks), work=digest(encoded(stats)),
                              replies=digest(encoded(first.fingerprints(replies))))
        runs.append(dict(order=order, samples=samples))
    return dict(ids=ids, runs=runs)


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
        require(len(row["library_sha256"]) == 64 and int(row["library_sha256"], 16) >= 0, "digest")
        require(row["backend"] in (("neon", "portable") if p == "default" else ("portable",)),
                "native implementation")
        require(all(type(row[t]) is int and row[t] > 0 for t in ("ns", "load_ns")), "build times")
    for name in CASES:
        ids, work, truth = details(name)
        case = data["cases"][name]
        require(case["ids"] == ids, "commits")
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


def collect(repo, local):
    programs = pins()
    require(programs == read(HERE / "sources.json"), "programs")
    data = dict(**environment(), sources=programs, compiler=bench.compiler(), cases={})
    with TemporaryDirectory() as folder:
        root = Path(folder)
        _, data["builds"] = bench.build(root, platform.system())
        suffix = ".dylib" if platform.system() == "Darwin" else ".so"
        libraries = {p: root / (p + suffix) for p in METHODS[2:]}
        for p, path in libraries.items():
            require(digest(path.read_bytes()) == data["builds"][p]["library_sha256"], "library")
        for name in CASES:
            data["cases"][name] = run_case(name, repo if name == "transfer" else local, libraries)
    data["sha256"] = digest(encoded(data))
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--transfer", type=Path, help="transfer repository from inputs.py")
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--local", type=Path, default=HERE.parents[5])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(read(args.verify.resolve()))
    else:
        if not args.out or args.out.exists():
            parser.error("specify a new output file")
        sample = collect(args.transfer.resolve(), args.local.resolve())
        with args.out.open("xb") as f:
            f.write(encoded(sample) + b"\n")
    print("All 72 worker sessions verified.")
