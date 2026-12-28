"""Verify the ordered local targets of fixed Markdown trees, with optional clocks."""
import argparse
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns as tick

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]

from controls import normal, memo, prefix
from fixtures import CASES, EXPECTED, describe, digest, fixture, links, require

NAMES = ("Normal", "Memo", "Prefix", "Index")
STAGES = ("inventory", "pages")
PINS = ("PLAN.md", "fixtures.py", "controls.py", "trial.py", "tables.py", "check.py",
        "../../speedups/pathindex.py", "../../speedups/__init__.py")
SEED = "280173"


def methods():
    from speedups.pathindex import PathIndex
    return dict(Normal=normal, Memo=memo, Prefix=prefix,
                Index=lambda root: PathIndex(root).contains)


def sources():
    return {str((HERE / p).resolve().relative_to(ROOT)): sha256((HERE / p).read_bytes()).hexdigest()
            for p in PINS}


def runtime():
    require(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
            and sys.dont_write_bytecode and sys.flags.no_site and not sys.flags.ignore_environment
            and not sys.flags.optimize and os.environ.get("PYTHONHASHSEED") == SEED,
            "use PYTHONHASHSEED=280173 python3.13 or 3.15 -B -S")
    return dict(python=list(sys.version_info[:3]), os=platform.system(),
                arch=platform.machine(), hashseed=SEED)


def schedule(case, stage):
    def order(block):
        return sorted(NAMES, key=lambda m: digest([case, stage, block, m]))
    rows = [order("warm")]
    for block in (1, 2):
        methods = order(block)
        for i in range(4):
            rows.append([methods[(i + j) % 4] for j in (0, 1, 3, 2)])
    return rows


def evaluate(make, root, stage, inventory, expected, timed=False):
    if stage == "inventory":
        # Fresh input objects outside timing, with no shared Path hashes.
        pairs = tuple((Path(str(base)), (" " + text)[1:]) for base, text in inventory)
    if timed:
        start = tick()
    contains = make(root)
    if stage == "inventory":
        answers = tuple(contains(base, text) for base, text in pairs)
    else:
        answers = tuple(contains(base, text) for _, _, base, text in links(root))
    del contains
    if timed:
        elapsed = tick() - start
    require(answers == expected and all(type(b) is bool for b in answers),
            "target count, type or order mismatch")
    if timed:
        require(elapsed > 0, "nonpositive clock")
        return elapsed


def run(repo, timed=False):
    env = runtime() if timed else None
    pins = sources() if timed else None
    factories = methods()
    rows = {}
    for case in CASES:
        with fixture(case, repo) as root:
            inventory, meta, expected = describe(case, root)
            require(digest(meta) == EXPECTED[case], "input or answer drift " + case)
            record = dict(metadata=meta, components=len(root.parts) - 1,
                          root_bytes=len(os.fsencode(root)), stages={})
            for stage in STAGES:
                warm, *rounds = schedule(case, stage)
                gc.collect()
                for method in warm:
                    evaluate(factories[method], root, stage, inventory, expected)
                if timed:
                    clocks = []
                    for order in rounds:
                        results = []
                        for method in order:
                            gc.collect(0)
                            ns = evaluate(factories[method], root, stage, inventory, expected, True)
                            results.append([method, ns])
                        clocks.append(results)
                    record["stages"][stage] = dict(warm=warm, rounds=clocks)
            rows[case] = record
    if timed:
        return dict(runtime=env, sources=pins, cases=rows)
    return {name: row["metadata"] for name, row in rows.items()}


def verify(data):
    require(data["sources"] == sources() and set(data["cases"]) == set(CASES),
            "source or case inventory drift")
    env = data["runtime"]
    py = env["python"]
    require(len(py) == 3 and all(type(x) is int and x >= 0 for x in py)
            and py[:2] in ([3, 13], [3, 15]) and env["hashseed"] == SEED
            and all(type(env[x]) is str and env[x] for x in ("os", "arch")), "runtime")
    for name, row in data["cases"].items():
        require(digest(row["metadata"]) == EXPECTED[name]
                and set(row["stages"]) == set(STAGES)
                and all(type(row[x]) is int and row[x] > 0 for x in ("components", "root_bytes")),
                "fixture record " + name)
        for stage, result in row["stages"].items():
            warm, *rounds = schedule(name, stage)
            require(result["warm"] == warm, "warmup")
            for order, scores in zip(rounds, result["rounds"], strict=True):
                for method, (label, ns) in zip(order, scores, strict=True):
                    require(label == method and type(ns) is int and ns > 0, "order or duration")


def encoded(data):
    return (json.dumps(dict(body=data, sha256=digest(data)), sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def read(path):
    raw = path.read_bytes()
    data = json.loads(raw)["body"]
    require(raw == encoded(data), "record encoding or hash mismatch")
    verify(data)
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--verify", nargs="+", type=Path)
    mode.add_argument("--replay", nargs="+", type=Path)
    ap.add_argument("--repo", type=Path, default=ROOT, help="local Git repository for inputs")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.measure != bool(args.out):
        ap.error("only --measure requires --out")
    if args.measure:
        require(not args.out.exists(), "refusing to replace an existing record")
        data = run(args.repo, True)
        verify(data)
        with args.out.open("xb") as out:
            out.write(encoded(data))
        print(args.out.name, digest(data))
    elif args.check:
        for name, meta in run(args.repo).items():
            print(name, meta["pages"], "pages", meta["links"], "links", digest(meta))
    else:
        replay = None
        for path in args.verify or args.replay:
            data = read(path)
            if args.replay:
                if replay is None:
                    replay = run(args.repo)
                require(replay == {k: row["metadata"] for k, row in data["cases"].items()},
                        "replay mismatch")
            print("verified", path.name, digest(data))


if __name__ == "__main__":
    main()
