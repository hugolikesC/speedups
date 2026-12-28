"""Run from this directory with the reviewed trial.py path as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def _oracle(payload):
    kind, rules, rows = payload
    if kind == "message":
        return tuple(not any(part in text for part in rules) for _, text in rows)
    if kind == "point":
        return tuple(all(a*x + b*y <= c for a, b, c in rules) for _, (x, y) in rows)
    if kind == "demand":
        return tuple(all(v <= cap for v, cap in zip(row, rules)) for _, row in rows)
    raise ValueError(kind)


def _check(trial, payload):
    wanted = _oracle(payload)
    for method in (competitor, trial.direct, trial.strong, trial.optimized):
        got = method(payload)
        if type(got) is not tuple or any(type(x) is not bool for x in got) or got != wanted:
            raise AssertionError((payload[0], method.__name__, wanted, got))
    return wanted


def _edges():
    for op, item in (("demand", ()), ("message", ""), ("point", (0, 0))):
        yield op, (), ()
        yield op, (), ((-1, item),)
    yield "message", ("", "ab", "b", "b"), ((1, "abc"), (1, ""))
    yield "message", ("a", "aa", "b", "c"), tuple(
        (src, text) for src, text in ((1, "aaa"), (129, "b"), (1, "c"),
                                      (1, "c"), (1, "aaa"), (129, "none"))) * 16
    wide = 2**210 + 11
    grid = tuple((128*(x+y), (x, y)) for x, y in product(range(-6, 7), repeat=2))
    for rules in (
        ((0, 0, 0), (0, 0, 1)), ((0, 0, -1),),
        ((3, 4, 25), (1, 0, 6), (0, -2, 10), (0, 0, 2)),
        ((1, 2, 0), (-1, 0, -1), (0, -1, 0), (0, 0, 0)),
        ((1, 1, 3), (2, -1, 5), (-1, -1, 3), (1, 1, 3)),
    ):
        yield "point", rules, grid
    yield "point", ((wide, 1, wide), (0, wide, wide), (-wide, 0, wide)), (
        (5, (1, 0)), (5, (1, 1)), (5, (0, 1)), (-5, (wide, -wide)))
    for length in (1, 7, 8, 9, 31, 32, 33, 128):
        caps = (-3, 0, 10, wide)
        items = (caps, (-2, 0, 10, wide), (-4, 0, 10, wide+1), (-3, 0, 11, 0))
        for quiet in (True, False):
            yield "demand", caps, tuple(
                (128*(i % 3), items[0 if quiet and i < 8 else i % 4])
                for i in range(length))
    # Repeated outliers, two hot sources with the same low bits, and index zero.
    caps = (0,) * 32
    yield "demand", caps, tuple(
        (i % 2 * 128, tuple(int(j == 30 + i % 2) for j in range(32)))
        for i in range(128))


def _mixed(seed):
    rng = Random(seed)
    for width in (1, 3, 4, 17):
        ids = [128*rng.randrange(-4, 5) for _ in range(79)]
        words = tuple(str(rng.randrange(100)) for _ in range(width))
        yield "message", words, tuple((s, str(rng.randrange(10**9))) for s in ids)
        for offset in (-3, 5):
            planes = tuple((rng.randrange(-8, 9), rng.randrange(-8, 9),
                            rng.randrange(offset, 16)) for _ in range(width))
            yield "point", planes, tuple((s, (rng.randrange(-5, 6), rng.randrange(-5, 6)))
                                         for s in ids)
        caps = tuple(rng.randrange(-3, 10) for _ in range(width))
        yield "demand", caps, tuple(
            (s, tuple(v + rng.randrange(-10, 2) for v in caps)) for s in ids)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        cases = trial.cases(seed)
        if tuple(cases) != ("first", "second", "third", "adverse"):
            raise AssertionError("unexpected cases")
        for label, payload in cases.items():
            expected = _check(trial, payload)
            saved.append((competitor(payload), expected))
            print(seed, label, sum(expected), "passes of", len(expected))
    extra = 0
    for group in (_edges(), _mixed(1), _mixed(2)):
        for payload in group:
            _check(trial, payload)
            extra += 1
    if any(result != expected for result, expected in saved):
        raise AssertionError("saved answers changed")
    print("passed", len(saved), "submitted cases and", extra, "extra cases")


if __name__ == "__main__":
    main(sys.argv[1])
