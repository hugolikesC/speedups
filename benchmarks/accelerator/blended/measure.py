"""Measure individual fresh calculations. Regenerate the answers before each pass."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from control import load, check, validate, oracle, NAMES, FAMILIES, total

SIZES = (8, 200000, 10**15)
SEEDS = (970331, 1729047)
BLOCKS = 7
LABELS = (*NAMES, "specialist", "loop")


def jobs():
    for family, seed in zip(FAMILIES, SEEDS):
        for i, key in enumerate(NAMES):
            generate = load(family, key)["generate"]
            for n in SIZES:
                args = generate(seed+i, n)
                assert type(args) is tuple and args[0] == n and generate(seed+i, n) == args
                nodes = validate(*args)
                want = oracle(*args)
                input_id = sha256(json.dumps(args, separators=(",", ":")).encode("ascii")).hexdigest()
                yield [family, key, n, nodes, input_id, str(want)], args, want


def plan(turn, labels):
    rng = Random(2165842)
    things = []
    for meta, args, want in jobs():
        methods = labels[:-1] if args[0] == SIZES[-1] else labels
        order = []
        for _ in range(BLOCKS):
            block = list(range(len(methods)))
            rng.shuffle(block)
            order.extend(block)
        things.append((meta, args, want, order if turn == 1 else order[::-1]))
    rng.shuffle(things)
    yield from things if turn == 1 else things[::-1]


def record(turn, dest):
    counts, failures = check()
    print("Screen", counts, failures, flush=True)
    eligible = [key for key in NAMES if key not in failures]
    labels = [*eligible, "specialist", "loop"]
    solvers = [load("solvers", k)["solve"] for k in eligible]
    controls = {}
    for f, folder in zip(FAMILIES, ("specialists", "experts")):
        for k in NAMES:
            controls[f,k] = (load(folder,k)["solve"], load(f,k)["direct"])
    with dest.open("x", encoding="ascii") as f:
        print(json.dumps([turn, platform.python_version(), counts, failures, labels]), file=f)
        for meta, job, want, order in plan(turn, labels):
            app = controls[tuple(meta[:2])]
            funcs = [*solvers, *app]
            arguments = [(*job, total)]*(len(solvers)+1)+[job]
            times = []
            for i in order:
                fn, args = funcs[i], arguments[i]
                start = perf_counter_ns()
                result = fn(*args)
                took = perf_counter_ns()-start
                assert result == want and type(result) is int, (meta, labels[i], result)
                times.append(took)
            print(json.dumps([meta, times], separators=(",", ":")), file=f, flush=True)
    print("Completed", turn, "including all application controls")


def replay(turn):
    rows = (HERE/"measurements"/f"time-{turn}.jsonl").read_bytes().splitlines()
    code, version, counts, failures, labels = json.loads(rows[0])
    assert code == turn and sum(counts.values()) == 3072
    assert labels == [k for k in LABELS if k not in failures]
    results = {}
    calls = 0
    for line, (expected, _, _, order) in zip(rows[1:], plan(turn, labels), strict=True):
        meta, times = json.loads(line)
        assert expected == meta and len(order) == len(times) and all(type(t) is int and t > 0 for t in times)
        calls += len(times)
        per_method = {}
        for i in range(max(order)+1):
            durations = [t for k, t in zip(order, times) if k == i]
            assert len(durations) == BLOCKS
            per_method[labels[i]] = median(durations)
        results[tuple(meta[:3])] = per_method
    assert len(results) == 144
    return version, counts, failures, labels, calls, results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=(1,2), required=True)
    parser.add_argument("--dest", type=Path, required=True)
    opts = parser.parse_args()
    record(opts.turn, opts.dest)
