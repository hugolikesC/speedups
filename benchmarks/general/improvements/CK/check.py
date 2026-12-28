"""Compare four controls and the new evaluator on complete Boolean streams."""

import importlib.util
import sys
from random import Random

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extras():
    for kind, cell, row in (("schedule", 4, ()), ("coverage", (1, 1), (0,)),
                            ("automaton", 0, b"")):
        source = (cell,) * (16 if kind == "automaton" else 1)
        yield "no-edits", (kind, source, (row,), ())
        yield "no-candidates", (kind, source, (), ((0, cell),))
        yield "minimal", (kind, source, (row, row), ((0, cell), (0, cell)))

    # Binary assignments, irrelevant edits, empty words and three symbols.
    edits = tuple((k, k // 16 ^ v) for v in (0, 1, 0)
                  for k in range(32))
    for words in ((b"",), (bytes([15]),), (b"\0\1\0", b"\1\0"),
                  (bytes([12, 1, 0]), bytes([0, 1, 12]))):
        yield "binary", ("automaton", (0,) * 32, words, edits)

    # One changed first edge moves the rest of the path to another state.
    # The long alternating run crosses multiple certificate epochs.
    edits = ((0, 2), (33, 1), (0, 0), (33, 2), (1, 1), (1, 1),
             (0, 2), (33, 0), (1, 0), (0, 0)) * 24
    yield "reroute", ("automaton", (0,) * 48, (b"\0\1", b"\1", b"\0\1"), edits)
    yield "repeated-jobs", (
        "schedule", (2, 1),
        (((0, -5, 2), (1, 4, 7), (0, 0, 7)), ((1, 0, 0), (1, 0, 0))),
        ((0, 2), (0, 3), (1, 0), (0, 7), (1, 2), (0, 1), (0, 2), (0, 2)))
    yield "delayed-retry", (
        "schedule", (9, 2, 0), (((0, 0, 4),), ((1, 0, 4),), ((2, 0, 1),)),
        ((1, 2), (0, 1), (1, 6), (2, 7), (0, 7), (1, 1), (0, 1), (1, 9)))

    square = ((-2, -2), (2, -2), (2, 2), (-2, 2))
    rings = ((0, 1, 2, 3), (3, 2, 1, 0), (2, 2, 0, 2), (3,), (0, 1, 0))
    yield "boundary", ("coverage", square, rings,
                       ((3, (0, 0)), (0, (0, -1)), (1, (0, 0)), (2, (0, 0)),
                        (1, (2, -2)), (0, (-1, -1)), (2, (2, 2))))
    for sign in (-1, 1):
        start = tuple((sign * (x + 3), y) for x, y in square)
        yield "later-crossing", ("coverage", start, rings,
                                 ((0, (-sign, -1)), (3, (-sign, 1)), (0, start[0])))
    big = 1 << 100
    yield "exact-ray", ("coverage", ((big, big), (-big, -big), (0, -1)),
                        ((0, 1, 2),), tuple((1, (-big + i, -big)) for i in (0, 1, -1)))
    # One local change per query, all plans always fail.
    size = 64
    rows = tuple(((i, 0, 0),) for i in range(size))
    edits = tuple((i, v) for v in (1, 2, 1, 2, 1) for i in range(size))
    yield "local-losses", ("schedule", (2,) * size, rows, edits)
    yield "shared-prefix", (
        "schedule", (0, 33), (((0, 0, 0), (1, 0, 0)),) * size,
        ((0, 0), (0, 1)) + tuple((1, j) for j in range(32, 0, -1)))
    # Large candidate sets exercise exact sparse deregistration in all domains.
    many = 151
    yield "many-plans", (
        "schedule", (1, 0), (((0, 0, 0), (1, 0, 0)),) * many + (((1, 0, 1),),),
        ((0, 1), (1, 1), (0, 0), (1, 2), (1, 0), (1, 3), (1, 3)))
    yield "many-words", (
        "automaton", (0,) * 48, (b"\0\1", b"\0", b"") * many,
        ((0, 2), (33, 1), (0, 0), (33, 2), (1, 1), (0, 2), (0, 0)))
    yield "many-rings", (
        "coverage", square, ((0, 1, 2, 3), (0, 0), (1, 2)) * many,
        ((0, (2, -2)), (3, (2, 2)), (3, (-2, 2)), (0, (-2, -2))))
    yield "shared-edges", (
        "coverage", square, ((0, 1, 2, 3), (3, 2, 1, 0)) * 32,
        tuple((0, (x, -2)) for x in (3, -2) * 32))
    # An adversary against individual certificates. Every path is invalidated.
    words = tuple(bytes([0, j, 0, j]) for j in range(16))
    edits = tuple((0, v) for v in (2, 0) * 40)
    yield "shared-root", ("automaton", (0,) * 48, words, edits)


def mixed(seed):
    rng = Random(seed)
    draw = rng.randrange
    for _ in range(14):
        n = draw(1, 11)
        r = draw(1, 9)
        symbols = draw(1, 17)
        yield "random-machine", (
            "automaton", tuple(draw(n) for _ in range(16 * n)),
            tuple(bytes(draw(symbols) for _ in range(draw(15))) for _ in range(r)),
            tuple((draw(n) * 16 + draw(symbols), draw(n)) for _ in range(68)))
        yield "random-plans", (
            "schedule", tuple(draw(8) for _ in range(n)),
            tuple(tuple((draw(n), draw(-4, 15), draw(35)) for _ in range(draw(1, 9)))
                  for _ in range(r)),
            tuple((draw(n), draw(10)) for _ in range(41)))
        yield "random-rings", (
            "coverage", tuple((draw(-2, 3), draw(-2, 3)) for _ in range(n)),
            tuple(tuple(draw(n) for _ in range(draw(1, 12))) for _ in range(r)),
            tuple((draw(n), (draw(-3, 4), draw(-3, 4))) for _ in range(39)))


def main(original, challenger):
    trial = load("trial", original)
    rival = load("challenger", challenger)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    tests = []
    for seed in (1, 2):
        tests.extend((f"seed-{seed}-{label}", data) for label, data in trial.cases(seed).items())
        tests.extend(mixed(seed))
    tests.extend(extras())
    saved = []
    failures = 0
    for index, (name, payload) in enumerate(tests):
        expected = trial.direct(payload)
        assert type(expected) is tuple and len(expected) == len(payload[3])
        assert all(type(v) is bool for v in expected)
        for method in methods:
            try:
                actual = method(payload)
                if (type(actual) is not tuple or len(actual) != len(expected)
                        or any(x is not y for x, y in zip(actual, expected))):
                    raise AssertionError((actual, expected))
                saved.append((actual, expected))
            except Exception as error:
                print("FAIL", index, name, method.__name__, repr(error))
                failures += 1
    assert all(a == b for a, b in saved)
    print(len(tests), "jobs,", sum(len(p[3]) for _, p in tests), "edits per method,",
          len(saved), "saved tuples,", failures, "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
