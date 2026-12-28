"""Exact reply checks for two supplied reference modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from math import isqrt
from random import Random
import sys

from improved import improved


def load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(actual, expected, path=()):
    if type(actual) is not type(expected):
        raise AssertionError((path, type(actual), type(expected)))
    if type(actual) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((path, len(actual), len(expected)))
        for i, (left, right) in enumerate(zip(actual, expected)):
            exact(left, right, path + (i,))
    elif actual != expected:
        raise AssertionError((path, actual, expected))


def _crossings(kind, raw, age):
    """Number of underlying boundaries passed, including complete cycles."""
    if kind == "frames":
        cycles, phase = divmod(age, sum(raw))
        return cycles * len(raw) + sum(x <= phase for x in accumulate(raw))
    if kind == "levels":
        return (isqrt(1 + 8 * (age // raw)) - 1) // 2
    usage, stock, pack = raw
    return max(0, -((stock - age * usage) // pack))


def model(payload, split):
    """Count transitions by differencing absolute states, outside the methods."""
    kind, initial, rows = payload
    live = [(raw, 0, 0) for _, raw in initial]
    packed = 2 * len(set(live)) <= len(live)
    now = hits = full = 0
    for row, (delta, edit) in enumerate(rows):
        for raw, origin, _ in set(live) if packed else live:
            if not split and kind == "frames" and len(raw) == 1:
                continue
            age = now - origin
            count = _crossings(kind, raw, age + delta) - _crossings(kind, raw, age)
            if count:
                hits += 1
                if split or count > 1 or (kind == "parts" and raw[2] % raw[0]):
                    full += 1
        now += delta
        if edit:
            pos, _, raw = edit
            live[pos] = (raw, now, row + 1 if split else 0)
            if packed and 2 * len(set(live)) > len(live):
                packed = False
    return hits, full


def edges():
    huge = 1 << 150
    for kind in ("frames", "levels", "parts"):
        yield kind + "-empty", (kind, (), ((0, None), (9, None)))
    yield "no-rows", ("levels", ((0, 1), (0, 3)), ())
    yield "skipped-cycles", (
        "frames", ((4, (2, 3)),),
        ((0, None), (5, None), (2, None), (10, None), (3, None),
         (huge, (0, 4, (1,))), (huge, None)))
    yield "zero-and-one", (
        "frames", tuple((i % 2, ((1, 1), (2, 1), (5,))[i % 3]) for i in range(12)),
        ((1, None), (1, None), (2, None), (6, None), (1, None)))
    yield "large-levels", (
        "levels", ((1, huge), (1, huge + 1)),
        ((huge - 1, None), (1, None), (44 * huge, (0, 0, huge)),
         (huge, None), (0, (1, 1, 1))))
    yield "large-packs", (
        "parts", ((1, (huge, 0, 7)), (2, (1, huge, 1)), (3, (6, 4, 5))),
        ((1, None), (huge - 1, None), (1, None), (0, (2, 3, (1, 1, huge))),
         (huge + 1, None)))
    yield "rejoin", (
        "levels", tuple((i, 2 if i % 2 else 5) for i in range(16)),
        tuple((0, (i, 30 + i, 2)) for i in reversed(range(0, 16, 2))) +
        ((2, (9, 81, 3)), (0, (5, 80, 3)), (0, (2, 79, 3)),
         (0, (2, 78, 3)), (3, None), (1, None), (300, None)))
    # Each queue wakes on one new index per row, in reverse slot order.
    n = 128
    for kind in ("frames", "levels", "parts"):
        initial = []
        for i in range(n):
            at = 2 * n - i
            rule = {"frames": (at, 2 * n), "levels": at,
                    "parts": (1, at - 1, 2 * n)}[kind]
            initial.append((i, rule))
        yield kind + "-staggered", (
            kind, tuple(initial), ((n + 1, None),) + ((1, None),) * (n - 1))
    wheel = tuple((i, (1, i, n)) for i in range(n))
    yield "alternating-density", (
        "parts", wheel, ((1, None), (1, None), (n, None)) * 12)
    yield "stale-and-duplicate", (
        "parts", wheel, ((1, None), (1, None)) +
        tuple((0, (9, i, (1, i % 3, n))) for i in range(2 * n)) +
        ((1, None),) * 12 + ((n, None),))
    # Two groups wake together, interleaved across slots. Later resets
    # empty one group, reuse its index and eventually force a flat layout.
    bins = tuple((i % 5, (1, (i % 64) // 2, 80 + i % 64)) for i in range(256))
    shifts = tuple((0, (i, 7, (1, 1, 9))) for i in (198, 134, 70, 6))
    changes = tuple((1, (i, -i, (1, 0, 100 + i))) for i in range(90))
    yield "interleaved", (
        "parts", bins, ((1, None),) * 3 + shifts + ((1, None),) * 9 + changes)
    yield "wide-fanout", (
        "parts", bins + tuple((i, (1, 4, 88)) for i in range(256)),
        ((1, None),) * 9 + ((500, None),))


def generated(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    for kind in ("frames", "levels", "parts"):
        def rule(i):
            if kind == "frames":
                return (1 + i,) + tuple(1 + pick(8) for _ in range(pick(5)))
            if kind == "levels":
                return 1 + i
            return 1 + pick(9), i, 1 + pick(10)

        for n in (1, 2, 7, 16, 39):
            for size in (1, max(2, n // 3), n):
                rules = tuple(rule(i) for i in range(size))
                initial = tuple((pick(5), rules[pick(size)]) for _ in range(n))
                rows = []
                for _ in range(40):
                    delta = (0, 0, 1, pick(8), pick(70))[pick(5)]
                    edit = None
                    if pick(3):
                        raw = rules[pick(size)] if pick(4) else rule(pick(n + 5))
                        edit = pick(n), pick(7), raw
                    rows.append((delta, edit))
                yield f"{kind}-{n}-{size}", (kind, initial, tuple(rows))


def main(original, challenge):
    trial = load("reference", original)
    rival = load("rival", challenge)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    failures = []
    jobs = events = 0

    def check(name, payload, retain=False):
        nonlocal jobs, events
        jobs += 1
        expected = trial.direct(payload)
        events += len(expected[0])
        for fn in methods:
            try:
                actual = fn(payload)
                exact(actual, expected)
                if retain:
                    saved.append((actual, expected))
            except Exception as error:
                failures.append((name, fn.__name__, repr(error)))
        if retain or name.endswith("-staggered") or name == "alternating-density":
            print(name, "rows", len(payload[2]), "events", len(expected[0]),
                  "final", len(expected[1]))

    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            check(f"{seed}-{name}", payload, True)
            print("  modeled (due, full)  rival", model(payload, True),
                  "adaptive", model(payload, False))
        for number, (name, payload) in enumerate(generated(seed)):
            check(f"{seed}-{number}-{name}", payload)
    for name, payload in edges():
        check(name, payload)
    for actual, expected in saved:
        exact(actual, expected)
    print("jobs", jobs, "events", events, "retained replies", len(saved),
          "failures", len(failures))
    if failures:
        for failure in failures:
            print(failure)
        raise AssertionError("reply mismatch")


if __name__ == "__main__":
    main(*sys.argv[1:])
