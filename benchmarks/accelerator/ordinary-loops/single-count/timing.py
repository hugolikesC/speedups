"""Time isolated private copies before and after the single-count test."""
from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cohort import (GROUPS, NAMES, SIZES, CONTROL, TRIAL, fingerprint, readers, members, task)
from wider import BUILD, TURNS, VERSIONS, encode

MODES = ("call", "empty", "prepared")
COUNT = {"call": 9, "empty": 3, "prepared": 3}
PREFIX = """import sys, json
sys.path[:0] = sys.argv[1:3]
from workload import total
args = json.loads(sys.stdin.buffer.read())
"""
DIRECT = PREFIX + "print(total(*args))"
WRAPPER = PREFIX + """from speedups.accelerator import Accelerator
print(Accelerator().run_loop(total, *args))"""


def plan(turn, mode, subset):
    pairs = [(g, k) for g in GROUPS for k in NAMES] if mode == "call" else subset
    rng = Random(391051 + MODES.index(mode))
    jobs = []
    for group, key in pairs:
        for n in SIZES:
            order = []
            for _ in range(COUNT[mode]):
                block = [0, 1, 2]
                rng.shuffle(block)
                order.extend(block)
            jobs.append((group, key, n, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def launch(root, mode, folder, j, data, prime=False):
    package = root / (TRIAL if j == 2 else CONTROL)
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(root / mode), "-c", DIRECT if j == 0 else WRAPPER,
           str(folder), str(package)]
    start = perf_counter_ns()
    child = run(cmd, input=data, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    assert child.returncode == 0 and not child.stderr, (folder, j, child.stderr)
    return elapsed, child.stdout


def prime(engines, root, turn, subset):
    for mode in ("empty", "prepared"):
        (root / mode).mkdir()
    for group, key in subset:
        for n in SIZES:
            _, _, folder, _, _, data, expected = task(engines, 3-turn, group, key, n)
            for j in range(3):
                _, output = launch(root, "prepared", folder, j, data, True)
                assert output == (str(expected) + "\n").encode("ascii")
    for stem, count in (("workload", 31), ("accelerator", 2), ("loops", 2), ("_loop_plan", 2)):
        assert len(list((root / "prepared").rglob(stem + ".*.pyc"))) == count, stem


def record(turn, dest):
    with TemporaryDirectory() as temp, dest.open("x", encoding="ascii") as out:
        root = Path(temp)
        engines = readers(root)
        Old, New = engines[:2]
        subset = members()
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=fingerprint())
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for mode in MODES:
            if mode == "empty":
                prime(engines, root, turn, subset)
            for g, key, n, order in plan(turn, mode, subset):
                tag, path, folder, fn, args, data, want = task(engines, turn, g, key, n)
                expected = (str(want) + "\n").encode("ascii")
                times = []
                for j in order:
                    if mode == "call":
                        if j == 0:
                            start = perf_counter_ns()
                            value = fn(*args)
                        elif j == 1:
                            start = perf_counter_ns()
                            value = Old().run_loop(fn, *args)
                        else:
                            start = perf_counter_ns()
                            value = New().run_loop(fn, *args)
                        elapsed = perf_counter_ns() - start
                        assert type(value) is int and value == want and encode(args) == data
                    else:
                        elapsed, output = launch(root, mode, folder, j, data)
                        assert output == expected, (tag, j, output, expected)
                    assert type(elapsed) is int and elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, path, times], separators=(",", ":")), file=out, flush=True)
            print("Checked", mode, dest.name, flush=True)
        assert not any((root / "empty").rglob("*.pyc"))


def reference(engines, turn):
    return {(g, k, n): task(engines, turn, g, k, n)[:2] for g in GROUPS for k in NAMES for n in SIZES}


def replay(version, turn, subset, reference_rows):
    file = HERE / "measurements" / f"counts-{version}-{turn}.jsonl"
    lines = file.read_bytes().splitlines()
    assert len(lines) == 893
    head = json.loads(lines[0])
    assert head["system"] == "Darwin" and head["cpu"] == "arm64" and head["turn"] == turn
    assert head["sources"] == fingerprint() and head["python"].startswith(f"3.{version[1:]}.")
    rows = {}
    for mode in MODES:
        for g, k, n, order in plan(turn, mode, subset):
            seen, tag, decision, ts = json.loads(lines[len(rows)+1])
            original, path = reference_rows[g, k, n]
            assert seen == mode and tag == original
            # 3.14 added an implicit small-constant interval to the old test.
            # Recheck the recorded path on the corresponding Python minor.
            if version == BUILD:
                assert decision == path, (g, k, n, decision, path)
            old, hit = decision
            assert type(hit) is bool and old in ("small", "plan", "other")
            assert not hit or old == "plan"
            assert (old == "plan" and not hit) or tag[-2] == "original"
            assert len(ts) == len(order) and all(type(t) is int and t > 0 for t in ts)
            assert all(order.count(j) == COUNT[mode] for j in range(3))
            medians = [median(x for x, p in zip(ts, order) if p == j) for j in range(3)]
            rows[mode, g, k, n] = (medians, old, hit, tag[-2])
    assert len(rows) == 892
    return head["python"], rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=TURNS, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    record(args.turn, args.dest / f"counts-{BUILD}-{args.turn}.jsonl")
