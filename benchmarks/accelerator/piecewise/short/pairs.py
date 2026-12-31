"""Two-point totals over independently derived boundary cases."""
from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit
import model
from speedups.piecewise import _at, _validate, piecewise_sum


def direct(n, e):
    return _at(e, 0) + _at(e, 1)


def checked(fn):
    def call(n, e):
        _validate(n, e)
        return fn(n, e)
    return call


KEYS = ("Kernel", "Direct", "D", "CJ")
ALL = KEYS + tuple("Checked" + name for name in KEYS)


def problems():
    solvers = audit.functions()
    solvers["Direct"] = direct
    for key in KEYS:
        solvers["Checked" + key] = piecewise_sum if key == "Kernel" else checked(solvers[key])
    rows = {}
    for team in model.NAMES:
        cases = audit.load(HERE / "edges" / team / "stress.py").cases()
        assert len(cases) == 3
        for label, e, answer in cases:
            name = team + "/" + label
            assert name not in rows and type(answer) is int
            model.validate(2, e)
            assert model.value(e, 0) + model.value(e, 1) == answer == model.oracle(2, e)
            for key, fn in solvers.items():
                actual = fn(2, e)
                assert type(actual) is int and actual == answer, (name, key, actual, answer)
            rows[name] = (e, answer)
    assert len({expr for expr, _ in rows.values()}) == len(rows) == 72
    return solvers, rows


def schedule(rows, turn):
    jobs = []
    for i, name in enumerate(rows):
        rnd = Random(551421 + i)
        order = []
        for _ in range(7):
            block = list(ALL)
            rnd.shuffle(block)
            order.extend(block)
        jobs.append((name, order if turn == 1 else order[::-1]))
    Random(175210).shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def measure(turn, dest):
    solvers, rows = problems()
    with dest.open("x", encoding="ascii") as out:
        print(json.dumps([turn, platform.system(), platform.machine(), platform.python_version()]), file=out)
        for name, order in schedule(rows, turn):
            expr, want = rows[name]
            times = []
            for key in order:
                fn = solvers[key]
                start = perf_counter_ns()
                value = fn(2, expr)
                elapsed = perf_counter_ns() - start
                assert type(value) is int and value == want and elapsed > 0
                times.append(elapsed)
            print(json.dumps([name, audit.digest(expr, want), times], separators=(",", ":")), file=out)


def replay(rows, turn):
    data = (HERE / "measurements" / f"pairs-{turn}.jsonl").read_bytes().splitlines()
    assert len(data) == 73
    meta = json.loads(data[0])
    assert meta[:3] == [turn, "Darwin", "arm64"]
    assert meta[3].startswith("3.13." if turn == 1 else "3.15.")
    result = []
    for (key, order), line in zip(schedule(rows, turn), data[1:]):
        name, digest, times = json.loads(line)
        assert name == key and digest == audit.digest(*rows[name])
        assert len(times) == len(order) == 56 and all(type(t) is int and t > 0 for t in times)
        result.append({k: median(t for f, t in zip(order, times) if f == k) for k in ALL})
    return result


def report():
    _, rows = problems()
    text = [
        "# Two positions with and without validation", "",
        "[Methods](README.md) · [Cases](edges) · [First pass](measurements/pairs-1.jsonl) · [Second pass](measurements/pairs-2.jsonl)", "",
        "The earlier experiment selected [D](python/D/README.md) for length two and [CJ](python/CJ/README.md) across lengths. "
        "This follow-up adds 72 distinct trees written after those choices. All 24 candidates, the released solver, a loop and the "
        "direct sum of two evaluations agree with the supplied answers, direct interpretation and the independent interval calculation.", "",
        "The checked rows include validation of the full tree on every call. Their baseline is the public 0.28.0 piecewise_sum function. "
        "The arithmetic rows start with a valid tree and use its internal solver as baseline. Direct evaluates the tree twice without a loop. "
        "Each comparison divides the sum of baseline medians by the sum of method medians. A ratio above one favors the method.", "",
        "| Pass | Scope | Method | Total µs | Ratio | Wins | Ties | Losses | Lowest | Highest |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn in (1, 2):
        results = replay(rows, turn)
        for prefix, scope in (("", "Arithmetic"), ("Checked", "Checked")):
            base = prefix + "Kernel"
            for method in KEYS:
                key = prefix + method
                ratios = [row[base] / row[key] for row in results]
                total = sum(row[key] for row in results)
                ratio = sum(row[base] for row in results) / total
                wins = sum(r > 1 for r in ratios)
                ties = ratios.count(1)
                losses = len(rows) - wins - ties
                text.append(f"| {turn} | {scope} | {method} | {total / 1000:.3f} | {ratio:.3f}× | "
                            f"{wins} | {ties} | {losses} | {min(ratios):.3f}× | {max(ratios):.3f}× |")
    text.extend(["", "The 8,064 timed calls used seven shuffled blocks per case. CPython 3.13 ran first, then 3.15 in reverse job and method order on one Apple Silicon Mac. "
                 "The process had already loaded and exercised these functions. Input construction, imports, source reading and answer checks are outside the clock. "
                 "Small times can be sensitive to measurement noise. These are synthetic boundary cases at exactly two positions."])
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("measure", "verify", "report"))
    parser.add_argument("--turn", type=int, choices=(1, 2))
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    if args.mode == "measure":
        if not args.turn or not args.dest:
            parser.error("supply --turn and --dest")
        measure(args.turn, args.dest)
    elif args.mode == "verify":
        assert report().encode() == (HERE / "PAIRS.md").read_bytes()
        print("Verified 72 pairs and 8,064 timings")
    else:
        print(report(), end="")
