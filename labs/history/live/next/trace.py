"""Separate instrumented runs of the full transfer, with no performance clocks."""
import argparse
from pathlib import Path

from trials import PLANS, HERE, details, digest, encoded, environment, read, require, sources
from space.memory import measure

ORDER = [list(PLANS), list(reversed(PLANS)), ["stream", "memory", "fused", "tree"]]


def pins():
    files = ("trace.py", "space/memory.py")
    return dict(sources(), **{p: digest((HERE / p).read_bytes()) for p in files})


def verify(data):
    require(data["sha256"] == digest(encoded({k: v for k, v in data.items() if k != "sha256"})),
            "record digest")
    ids, work, truth = details("transfer")
    require(data["ids"] == ids and data["sources"] == pins(), "trace programs or fixture")
    for order, runs in zip(ORDER, data["rounds"], strict=True):
        for plan, record in zip(order, runs, strict=True):
            require(record["plan"] == plan, "trace order")
            require(type(record["peak_bytes"]) is type(record["final_bytes"]) is int
                    and 0 <= record["final_bytes"] <= record["peak_bytes"]
                    and record["peak_bytes"] > 0, "trace counts")
            require(record["all"] == truth["lines"]["all"]
                    and record["snapshots"] == truth["lines"]["snapshots"], "trace output")
            require(encoded(record["work"]) == encoded(work["memory" if plan == "memory" else "tree"]),
                    "trace work")


def collect(repo):
    ids, _, _ = details("transfer")
    require(sources() == read(HERE / "sources.json"), "worker programs")
    record = dict(**environment(), ids=ids, sources=pins(), rounds=[])
    for order in ORDER:
        samples = []
        for plan in order:
            run = measure(repo, ids, plan)
            print(plan, run["peak_bytes"], flush=True)
            samples.append(run)
        record["rounds"].append(samples)
    record["sha256"] = digest(encoded(record))
    verify(record)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="transfer fixture repository")
    parser.add_argument("--out", type=Path, help="a fresh path for measurements")
    parser.add_argument("--verify", type=Path, help="audit a recording offline")
    args = parser.parse_args()
    if args.verify:
        verify(read(args.verify.resolve()))
    else:
        if not args.repo or not args.out or args.out.exists():
            parser.error("provide --repo and a new --out path")
        data = collect(args.repo)
        with args.out.open("xb") as f:
            f.write(encoded(data) + b"\n")
    print("Verified all traced sessions.")
