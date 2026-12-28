"""Compare full replies using the two reviewed source modules supplied on the CLI."""

import importlib.util
from itertools import product
from random import Random
import sys

from improved import improved


def load(name, path):
    # Use only the inspected sources. Importing arbitrary Python executes it.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def check(label, payload, impls, failures, report=False):
    expected = impls[0](payload)
    assert type(expected) is tuple
    assert len(expected) == sum(type(e) is int for e in payload[2])
    for fn in impls[1:]:
        try:
            answer = fn(payload)
            if not exact(answer, expected):
                bad = next((j for j, (a, b) in enumerate(zip(answer, expected))
                            if not exact(a, b)), None)
                detail = ((bad, answer[bad], expected[bad]) if bad is not None
                          else ("outer type or length", type(answer), len(answer)))
                raise AssertionError(detail)
        except Exception as exc:
            name = fn.__name__
            if not failures.get(name):
                print("First failure", name, label, repr(exc))
            failures[name] = failures.get(name, 0) + 1
    if report:
        hits = [row[0] for row in expected if row is not None]
        furthest = len(payload[1]) if len(hits) < len(expected) else max(hits, default=-1) + 1
        print(label, "rows", len(payload[1]), "edits", len(payload[2])-len(expected),
              "answers", len(expected), "misses", len(expected)-len(hits),
              "furthest required prefix", furthest)
    return len(expected)


def numeric(i, value, revision=0):
    return i * 100 + revision, max(0, value), max(0, -value)


def row(kind, i, value, revision=0):
    if kind == "host":
        return "h" + str(i) + "_" + str(revision), max(value, 0), max(-value, 0)
    if kind == "stock":
        return numeric(i, value, revision)
    return b"a" * value + (b"\t" if revision & 1 else b"")


def small():
    for kind in ("wrap", "stock", "host"):
        choices = (0, 64, 129) if kind == "wrap" else (-2, 0, 3)
        qs = (2, 20, 1, 4, 3) if kind == "wrap" else (0, 10, -7, 3, 1, -1)
        for length in range(4):
            for data in product(choices, repeat=length):
                initial = tuple(row(kind, i, v) for i, v in enumerate(data))
                events = list(qs)
                for revision, v in enumerate(choices, 1):
                    for i in reversed(range(length)):
                        events.append((i, row(kind, i, v, revision)))
                        events.extend(qs)
                yield kind, initial, tuple(events)


def pending_pairs():
    # Every order of two outstanding replacements, including the same index.
    for kind in ("wrap", "stock", "host"):
        choices = (0, 65) if kind == "wrap" else (-2, 3)
        targets = (2, 1, 4, 6, 3, 5, 7) if kind == "wrap" else (1, 0, -2, 2, 3, 6, 9)
        edits = tuple(product(range(3), choices))
        for values in product(choices, repeat=3):
            initial = tuple(row(kind, i, v) for i, v in enumerate(values))
            for (i, a), (j, b) in product(edits, repeat=2):
                events = (10, (i, row(kind, i, a, 1)), (j, row(kind, j, b, 2)))
                yield kind, initial, events + targets


def boundary():
    huge = 1 << 120
    for kind in ("stock", "host"):
        rows = tuple(row(kind, i, v) for i, v in enumerate((-huge, 0, huge, 1, -2, 5)))
        events = ((3, row(kind, 3, 1, 1)), -huge, 0, 1, huge, huge + 1,
                  (2, row(kind, 2, huge, 1)), (0, row(kind, 0, -huge, 2)),
                  -huge, 0, huge, (1, row(kind, 1, huge, 3)), huge, huge+1,
                  (0, row(kind, 0, huge, 4)), huge * 3, huge + 1, huge)
        yield kind, rows, events
        yield kind, rows, ((0, rows[0]), (0, rows[1]))
    lines = (b"", b"\t" * 16, b"x" * 63 + b"\tZ", b" " * 65, b"\t" * 33)
    yield "wrap", lines, ((4, b"q" * 64), (4, lines[4]), 1, 2, 3, 4, 5, 10,
                           (2, b"x" * 64 + b"Y"), 4, (0, b"\t" * 17),
                           (4, b""), 2, 3, 4, 5, 6, 7, 8, 9, huge)
    # A raise can hide a later raise. A subsequent cut can expose it again.
    hosts = tuple(row("host", i, i) for i in range(19))
    yield "host", hosts, (40, (3, ("a", 20, 0)), (7, ("b", 28, 0)), 15, 25,
                          (3, ("c", 1, 0)), 20, (7, ("d", 0, 0)), 15, 28, 3)
    # Positive tail translation can reveal a hit suppressed by an old maximum.
    yield "stock", ((1, 8, 0), (2, 0, 6), (3, 5, 0)), (
        9, (1, (2, 0, 3)), 9, 8, 11, (0, (1, 7, 0)), 9, 10)


def random_histories(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind in ("host", "wrap", "stock"):
        for size in (1, 2, 5, 8, 15, 17, 32, 63):
            def make(i, rev):
                value = pick(260) if kind == "wrap" else pick(25) - 12
                return row(kind, i, value, rev)
            initial = tuple(make(i, 0) for i in range(size))
            events = []
            for revision in range(1, 121):
                if pick(5) < 3:
                    i = pick(size)
                    events.append((i, make(i, revision)))
                elif kind == "wrap":
                    events.append(1 + pick(4 * size))
                else:
                    events.append(pick(47) - 22)
            yield kind, initial, tuple(events)


def stress():
    # Exact repair budget exhaustion, followed by searches beyond the prior
    # prefix, edits to incomplete pairs, and updates that only change content.
    for kind in ("wrap", "stock", "host"):
        n = 73
        initial = tuple(row(kind, i, i if kind == "host" else 1) for i in range(n))
        events = [32]
        for j in range(10):
            if kind == "host":
                events.extend(((0, ("first", 90, 0)), 20, (0, ("first", 0, 0)), 20, 32))
            else:
                value = (1 if j % 2 else 129) if kind == "wrap" else (1 if j % 2 else -2)
                events.extend(((1, row(kind, 1, value)), (27, row(kind, 27, value)), 16, 32))
        for i in (52, 72, 1, 32, 60, 63, 64, 72, 0, 5):
            events.extend(((i, row(kind, i, 65, 3)), 36, 66, 99, 1, 21, 49))
        yield kind, initial, tuple(events)

    # Early revisions with alternating certified misses and deep crossings.
    n = 512
    ledger = tuple(numeric(i, 1) for i in range(n))
    events = [n+2]
    for j in range(32):
        events.extend(((1, numeric(1, 2 - j % 2, j+1)), n+2, n-1))
    yield "stock", ledger, tuple(events)

    # Lengths certify both heights without expanding either modified version.
    short, long = b"path\tready", b"path\t" + b"x" * 64
    events = [n+2]
    for j in range(32):
        events.extend(((1, short if j % 2 else long), n+2, n-1))
    yield "wrap", (short,) * n, tuple(events)

    # Each early rise hides a growing plateau but stays below every request.
    hosts = tuple(row("host", i, max(0, i-255)) for i in range(n))
    events = [257]
    for j in range(32):
        events.extend(((0, row("host", 0, j+1)), 257, 256))
    yield "host", hosts, tuple(events)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original module and the rival module")
    trial = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    impls = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    failures = {}
    jobs = replies = 0
    for seed in (1, 2):
        for title, payload in trial.cases(seed).items():
            replies += check((seed, title), payload, impls, failures, True)
            jobs += 1
        for j, payload in enumerate(random_histories(seed)):
            replies += check(("history", seed, j), payload, impls, failures)
            jobs += 1
    for group in (small, pending_pairs, boundary, stress):
        for j, payload in enumerate(group()):
            replies += check((group.__name__, j), payload, impls, failures, group is stress)
            jobs += 1
    print("jobs", jobs, "reference replies", replies, "failures", failures)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
