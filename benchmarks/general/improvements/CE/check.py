"""Compare complete replies. Supply only the two inspected Python sources."""

import importlib.util
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def examples():
    # An absent root exhausts the source before a second root expands.
    rows = (("v", ("x", "r")), ("r", ("v", "z", "r")), ("v", ("hidden",)),
            ("z", ("missing", "x")))
    yield ("dependencies", rows, ("missing", "r", "r")), (
        ("missing", -1), ("r", 1), ("v", 0), ("z", 3), ("x", -1))

    rows = ((0, 2), ("0", 1), (0, 4), (0, 2))
    orders = ((0, 1), ("0", 3), (0, 3), ("0", 2), (0, 6))
    yield ("picking", rows, orders), (
        (((0, 1),), 0), (((1, 1),), 2), (((0, 1), (2, 2)), 0),
        ((), 2), (((2, 2), (3, 2)), 2))

    rows = (("a", 2), ("b", 2), ("a", 7), ("a", 11))
    searches = ((2, ("a", "a")), (0, ("a", "a")), (1, ("b", "a")),
                (0, ("a", "b", "b")), (3, ("a",)), (1, ()), (4, ("b",)))
    yield ("transcript", rows, searches), ((7, 11), (2, 7), (2, 7), (), (11,), (), ())

    # Positive fractional quantities also exercise the type of the residual.
    yield ("picking", (("flour", 1.5),), (("flour", 0.5),)), ((((0, 0.5),), 0.0),)


def streams(alphabet, limit):
    for length in range(limit + 1):
        yield from product(alphabet, repeat=length)


def small():
    decls = tuple(product(("a", "b"), ((), ("a",), ("b", "a"))))
    for rows in streams(decls, 3):
        yield "dependencies", rows, ("a", "a", "missing")
    lots = ((1, 1), (1, 2), ("1", 1), ("1", 2))
    demands = ((1, 1), (1, 3), ("1", 2), ("missing", 1))
    for rows in streams(lots, 2):
        for orders in streams(demands, 3):
            yield "picking", rows, orders

    for keys in streams((0, "0"), 4):
        rows = tuple((key, i // 2) for i, key in enumerate(keys))
        queries = tuple((start, words)
                        for start in reversed(range(len(keys) + 2))
                        for words in streams((0, "0"), 3))
        yield "transcript", rows, queries


def stress():
    for kind in ("dependencies", "transcript", "picking"):
        yield kind, (), ()

    # Deep chain discovered in reverse row order, including duplicate edges.
    yield "dependencies", tuple((i, (i - 1, i, i - 1))
                                for i in range(160)), (159, 159)
    children = tuple(range(40)) * 4
    yield "dependencies", tuple((i, children) for i in range(40)), children
    huge = 10 ** 80
    yield "picking", (("x", huge), ("x", 2)), (("x", huge + 1), ("x", 3))
    yield "picking", ((0, 1),) * 257, tuple((i, 1) for i in range(1, 25))
    yield "picking", ((0, 1),) * 192, ((0, 140), (0, 12), (0, 80))
    yield "picking", ((0, 220),), ((0, 1),) * 260

    rows = tuple((i, i * 10) for i in range(257))
    yield "transcript", rows, ((256, (256,)),)
    # An impossible first search expires after row zero. Re-open at row 250.
    yield "transcript", rows, ((0, (1,) * len(rows)), (250, (250, 251)))
    # All queries must advance on every row. A shared hit advances the
    # horizon by exactly one even when many searches are waiting for it.
    yield "transcript", rows, ((0, tuple(range(len(rows)))),) * 3
    yield "transcript", rows, ((huge, (1,)), (0, (0,)), (254, (256,)),
                               (0, (252, 255, 256)), (1, (256,)), (77, (77,)))
    # Many unfinished matches retain their prefixes together through failure.
    yield "transcript", (("a", 1),) * 96, ((0, ("a",) * 95 + ("b",)),) * 48
    # Each search starts at a distinct row and finishes there.
    yield "transcript", rows, tuple(((i * 19) % 257, ((i * 19) % 257,))
                                    for i in range(257))


def main(trial_path, competitor_path):
    trial = load("original", trial_path)
    rival = load("rival", competitor_path)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    failures = []
    saved = []
    total = 0

    def check(label, payload, known=None, retain=False):
        nonlocal total
        total += 1
        expected = trial.direct(payload)
        if known is not None and not same(expected, known):
            failures.append((label, "direct", expected, known))
        for method in methods:
            try:
                actual = method(payload)
            except Exception as exc:
                failures.append((label, method.__name__, repr(exc)))
                continue
            if not same(actual, expected):
                failures.append((label, method.__name__, actual, expected))
            if retain:
                saved.append((label, method.__name__, actual, expected))

    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            check((seed, name), job, retain=True)
    for i, (job, expected) in enumerate(examples()):
        check(("example", i), job, expected)
    for i, job in enumerate(small()):
        check(("small", i), job)
    for i, job in enumerate(stress()):
        check(("stress", i), job, retain=True)
    for label, method, result, expected in saved:
        if not same(result, expected):
            failures.append((label, method, "saved answer differs"))

    errors = sum(f[1] in ("direct", "improved") for f in failures)
    print("Jobs", total, "saved replies", len(saved),
          "reference or improved failures", errors,
          "other method discrepancies", len(failures) - errors)
    for failure in failures:
        print(failure)
    # The exit code tests the implementation and the hand-checked oracle.
    # Report disagreements by every independent comparison separately.
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected trial.py and competitor.py as arguments")
    main(*sys.argv[1:])
