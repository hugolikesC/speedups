"""Run python3 -B check.py PATH_TO_TRIAL to check the full public interface."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
import sys


def load(name, filename):
    spec = spec_from_file_location(name, filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b) or a != b:
        raise AssertionError("answer differs in value or type")
    if type(a) is tuple:
        for x, y in zip(a, b):
            same(x, y)


def raw(kind, row, x):
    if kind == "wrap":
        chars, padding, cell = row
        columns = max(1, (x - padding) // cell)
        return -(-chars // columns)
    if kind == "ship":
        units, waste, stock, carton, pallet = row
        required = -(-(units * x * (1000 + waste)) // 1000)
        boxes = -(-max(0, required - stock) // carton)
        return -(-boxes // pallet)
    if kind == "next":
        return next((record for record in row if record[0] > x), None)
    start, trim, rate, num, den, size = row
    sample = trim + (x - start) * rate * num // (1000 * den)
    return max(0, min(sample, size - 1))


def verify(trial, impl, payload, saved=None):
    kind, rows, positions = payload
    expected = tuple(tuple(raw(kind, r, x) for r in rows) for x in positions)
    actual = impl.competitor(payload)
    same(actual, expected)
    same(impl.competitor((kind, rows, iter(positions))), expected)
    for method in (trial.direct, trial.strong, trial.optimized):
        same(method(payload), expected)
    if saved is not None:
        saved.append((actual, expected))


def count(trial, impl, payload):
    # Count a fused pass as one formula evaluation per row. These counters
    # exclude compiler work and data structure costs and have no timing role.
    kind, rows, positions = payload
    probe = getattr(impl, "_" + kind)
    data, fused, bound = trial._compile(kind, rows)
    ours = theirs = 0

    def observe(row, x):
        nonlocal ours
        ours += 1
        return probe(row, x)

    def one(row, x):
        nonlocal theirs
        theirs += 1
        return bound(row, x)

    def full(x):
        nonlocal theirs
        theirs += len(rows)
        return fused(x)

    same(impl._reports(rows, positions, observe), trial._sweep(data, full, one, positions))
    return ours, theirs


def generated(seed):
    rng = Random(seed)
    r = rng.randrange
    large = 10**48
    for n in (0, 1, 7, 8, 17, 32):
        rows = {
            "wrap": tuple((r(1, 200), r(60), r(1, 30)) for _ in range(n)),
            "ship": tuple((r(1, 9), r(5000), r(100), r(1, 15), r(1, 6)) for _ in range(n)),
            "next": tuple(tuple((t, r(15)) for t in sorted(r(-9, 10) for _ in range(r(10))))
                          for _ in range(n)),
            "audio": tuple((r(-50, 50), r(40), r(1, 6000), r(1, 50), r(1, 30), r(1, 80))
                           for _ in range(n)),
        }
        path = (0, large, -large, 8, -6, -large, 0, 1, -1) + tuple(r(-80, 80) for _ in range(50))
        for kind, data in rows.items():
            yield kind, data, path
            yield kind, data, tuple(range(40, -41, -1))
            yield kind, data, ()


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py PATH_TO_TRIAL")
    trial = load("subject", sys.argv[1])
    impl = load("challenge", Path(__file__).with_name("competitor.py"))
    saved = []
    print("seed operation competitor_row_calls original_row_calls")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            verify(trial, impl, payload, saved)
            if payload[0] != "audio":
                print(seed, payload[0], *count(trial, impl, payload))
        for payload in generated(seed):
            verify(trial, impl, payload)
    fixtures = {
        "wrap": ((1, 0, 8), (7, 0, 1), (5, 2, 1)),
        "ship": ((1, 0, 0, 1, 1), (4, 250, 2, 2, 1), (10, 1, 23, 3, 2)),
        "next": ((), ((0, 3), (0, 1), (3, 2), (5, 1)), ((-1, 8), (1, 2))),
        "audio": ((2, 1, 1000, 1, 1, 1), (-3, 3, 23, 1, 3, 10), (0, 0, 3000, 1, 1, 7)),
    }
    for kind, rows in fixtures.items():
        for positions in product((-2, 0, 1, 3, 8), repeat=4):
            verify(trial, impl, (kind, rows, positions))
    dense = ("ship", ((1, 0, 0, 1, 1),) * 80, tuple(range(84)))
    verify(trial, impl, dense)
    assert count(trial, impl, dense) == (6720, 6720)
    for answer, expected in saved:
        same(answer, expected)
    print("OK all 8 supplied jobs, 144 generated jobs, 2500 short paths, dense control and saved answers")


if __name__ == "__main__":
    main()
