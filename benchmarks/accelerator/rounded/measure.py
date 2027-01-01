"""Measure one call per observation and check every integer before saving its time."""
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
import model
from check import methods

SIZES = (8, 200000, 10**15)
GROUPS = ("applications", "transfer")
BLOCKS = 9
NAMES = tuple(model.NAMES)


def jobs(group):
    assert group in GROUPS
    for j, key in enumerate(NAMES):
        seed = (722139 if group == "applications" else 931771) + j
        app = model.load(group, key)
        spec = model.load("specialists", key).solve if group == "transfer" else None
        for n in SIZES:
            args = app.generate(seed, n)
            model.validate(*args)
            want = model.oracle(*args)
            assert args[0] == n
            controls = {}
            if n <= 200000:
                controls["Loop"] = app.direct
            if spec is not None:
                controls["Tailored"] = spec
            yield (key, n, seed), args, want, controls


def schedule(block, turn, rows):
    rand = Random(401701 + block)
    order = list(range(len(rows)))
    rand.shuffle(order)
    plan = []
    for index in order:
        labels = list(NAMES) + list(rows[index][3])
        rand.shuffle(labels)
        plan.append((index, labels))
    if turn == 2:
        return [(idx, labels[::-1]) for idx, labels in reversed(plan)]
    return plan


def digest(args, want):
    return sha256(json.dumps([args, want], separators=(",", ":")).encode("ascii")).hexdigest()


def measure(turn, group, dest):
    if not __debug__:
        raise RuntimeError("enable assertions")
    solvers = methods()
    rows = list(jobs(group))
    assert len(rows) == 72
    meta = dict(turn=turn, group=group, python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), blocks=BLOCKS, methods=NAMES)
    with dest.open("x", encoding="ascii") as file:
        print(json.dumps(meta, separators=(",", ":")), file=file)
        for block in range(BLOCKS):
            for index, labels in schedule(block, turn, rows):
                case, args, want, controls = rows[index]
                times = []
                for label in labels:
                    solve = controls[label] if label in controls else solvers[label]
                    start = perf_counter_ns()
                    got = solve(*args)
                    elapsed = perf_counter_ns() - start
                    assert got == want and type(got) is int, (group, case, label, want, got)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([block, index, case, digest(args, want), times],
                                 separators=(",", ":")), file=file)
            file.flush()
    print("Recorded", group, turn, flush=True)


def replay(turn, group):
    rows = list(jobs(group))
    path = HERE / "measurements" / f"{group}-{turn}.jsonl"
    lines = path.read_bytes().splitlines()
    assert len(rows) == 72 and len(lines) == 1 + BLOCKS * len(rows)
    meta = json.loads(lines[0])
    assert meta["python"].startswith("3.13." if turn == 1 else "3.15.")
    assert [meta[k] for k in ("turn", "group", "blocks", "system", "machine", "methods")] == [
        turn, group, BLOCKS, "Darwin", "arm64", list(NAMES)]
    data = {i: {k: [] for k in (*NAMES, *row[3])} for i, row in enumerate(rows)}
    records = iter(lines[1:])
    for block in range(BLOCKS):
        for index, labels in schedule(block, turn, rows):
            b, i, case, fp, times = json.loads(next(records))
            expected, args, want, _ = rows[index]
            assert (b, i, tuple(case), fp) == (block, index, expected, digest(args, want))
            assert all(type(ns) is int and ns > 0 for ns in times)
            assert len(labels) == len(times)
            for label, elapsed in zip(labels, times):
                data[index][label].append(elapsed)
    assert all(len(v) == BLOCKS for rec in data.values() for v in rec.values())
    return [(row[0], {k: median(v) for k, v in data[i].items()}) for i, row in enumerate(rows)]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--turn", required=True, type=int, choices=(1, 2))
    parser.add_argument("--dest", required=True, type=Path)
    args = parser.parse_args()
    measure(args.turn, args.group, args.dest)
