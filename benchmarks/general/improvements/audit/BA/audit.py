"""Independent audit of record filters with many sparse users."""

import importlib.util
import sys
from bisect import bisect_left
from fractions import Fraction
from hashlib import sha256
from itertools import combinations_with_replacement, product
from pathlib import Path


# Only load the two inspected versions.
_SOURCE = "5ce85a7814b1b8970b033d557c03b8a456cf2f092524f5c1a68161b4adcb2b35"
_METHOD = "a00d88e7d63e7863f0ab692d5182143742fc7a00c0e4778f313b743f0666086c"


def load(filename, name, digest):
    path = Path(filename)
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("The supplied source differs from the reviewed " + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    """Construct every predicate's truth value from its definition."""
    kind, checks, rules, records = payload
    rows = []
    for record in records:
        if kind == "calendar":
            truth = [not any(a <= t < b for t in record) for a, b in checks]
        elif kind == "search":
            truth = [any(record[j:j + len(p)] == p
                         for j in range(len(record) - len(p) + 1)) for p in checks]
        elif kind == "kits":
            truth = [record[k] >= need for k, need in checks]
        else:
            raise ValueError(kind)
        rows.append(bytes(all(truth[i] for i in rule) for rule in rules))
    return tuple(rows)


def sparse_calendar(payload):
    """Row alternative with lazy condition results and no packed rule masks."""
    _, checks, rules, records = payload
    width = len(rules)
    yes = b"\x01" * width
    answers = []
    for times in records:
        if not times:
            answers.append(yes)
            continue
        memo = {}
        row = bytearray(width)
        for j, rule in enumerate(rules):
            for i in rule:
                if i not in memo:
                    a, b = checks[i]
                    k = bisect_left(times, a)
                    memo[i] = k == len(times) or times[k] >= b
                if not memo[i]:
                    break
            else:
                row[j] = 1
        answers.append(bytes(row))
    return tuple(answers)


def compare(label, got, expected):
    if type(got) is not tuple or len(got) != len(expected):
        raise AssertionError((label, "outer container", type(got), len(expected)))
    for j, (row, want) in enumerate(zip(got, expected)):
        if type(row) is not bytes or len(row) != len(want):
            raise AssertionError((label, j, "row", type(row), len(want)))
        if row != want:
            k = next(k for k, value in enumerate(row) if value != want[k])
            raise AssertionError((label, j, k, row[k], want[k]))


def short_rules(n):
    return ((),) + tuple((i,) for i in range(n)) + tuple(product(range(n), repeat=2))


def cases():
    for kind in ("calendar", "search", "kits"):
        yield kind + " no rows", (kind, (), ((), ()), ())
        row = b"" if kind == "search" else ()
        yield kind + " no rules", (kind, (), (), (row, row))
        yield kind + " empty rules", (kind, (), ((), ()), (row, row))

    # Every interval with endpoints in [0,3], every ordered rule of length
    # at most two and every sorted schedule of at most three times in [-1,3].
    windows = tuple(combinations_with_replacement(range(4), 2))
    rules = short_rules(len(windows))
    schedules = tuple(s for k in range(4)
                      for s in combinations_with_replacement(range(-1, 4), k))
    yield "small calendars", ("calendar", windows, rules, schedules)

    def relabel(t):
        return 10007 * t - 2**75

    # Same answer after a strictly increasing map and reversed row order.
    wide = tuple((relabel(a), relabel(b)) for a, b in windows)
    shifted = tuple(tuple(map(relabel, s)) for s in reversed(schedules))
    yield "shifted calendars", ("calendar", wide, rules, shifted)
    yield "fractional appointments", ("calendar", windows, rules, (
        (0, 1, 2), (0, Fraction(1, 2), 1, 3), (), (2, 3), (Fraction(5, 2),)))

    windows = ((-1, 2), (2, 3), (1, 2), (3, 3))
    for depth in (1, 2, 7, 127, 128, 255, 256, 32767, 32768):
        rule = (0,) * (depth - 1) + (2,)
        users = ((), rule, (1,), rule, (3,), (0,), (2,))
        yield "counter " + str(depth), ("calendar", windows, users,
                                       ((), (-2,), (0,), (1,), (2,), (1, 2), (3,)))
    for extra in (-1, 0, 1):
        # Three used windows, two records. Switch threshold is 24 points.
        yield "schedule " + str(extra), ("calendar", windows,
            ((2,), (0, 1, 2), (0,), (), (1,), (1,)),
            ((-1, 2), tuple(range(-5, 17 + extra))))

    phrases = tuple(bytes(p) for k in range(3) for p in product((0, 255), repeat=k))
    pair_rules = short_rules(len(phrases))
    for triple in product(phrases, repeat=3):
        yield "binary reports " + repr(triple), ("search", phrases, pair_rules, triple)
    for n in (255, 256):
        reports = (b"x",) * n + (b"x" * n,)
        yield "crossings " + str(n), ("search", (b"x" * n,), ((0,),), reports)
    yield "repeated empty reports", ("search", phrases, pair_rules,
                                      (b"",) * 258 + phrases + (b"",) * 5)
    bounds = tuple(product(range(2), (0, 1, 255, 256, 2**80)))
    stocks = tuple(product((0, 1, 255), repeat=2))
    users = short_rules(len(bounds))
    yield "byte stocks", ("kits", bounds, users, stocks)
    yield "ragged stocks", ("kits", bounds, users, stocks + ((2**80, 256, 0),))
    yield "large stocks", ("kits", bounds, users, stocks + ((2**80, 256),))


def gated(width, empty=False):
    """A universal first check and a different second window per user."""
    windows = ((0, 1),) + tuple((2 * j + 2, 2 * j + 3) for j in range(width))
    rules = tuple((0, i + 1) for i in range(width))
    schedules = ((), (), ()) if empty else ((0,), (0, 0), (-1, 0, 1))
    return "calendar", windows, rules, schedules


def probes(fn, payload, expected):
    """Separate diagnostic run. Count indexed window fetches only."""
    kind, checks, rules, records = payload
    count = 0

    class Windows(tuple):
        def __getitem__(self, i):
            nonlocal count
            count += 1
            return super().__getitem__(i)

    result = fn((kind, Windows(checks), rules, records))
    compare(fn.__name__, result, expected)
    return count


def main(original, candidate):
    direct = load(original, "trial", _SOURCE).direct
    improved = load(candidate, "candidate", _METHOD).improved
    saved = []
    batches = rows = cells = 0

    def verify(name, payload):
        nonlocal batches, rows, cells
        expected = reference(payload)
        methods = (direct, improved, sparse_calendar) if payload[0] == "calendar" else (
            direct, improved)
        for method in methods:
            actual = method(payload)
            label = (name, method.__name__)
            compare(label, actual, expected)
            saved.append((label, actual, expected))
        batches += 1
        rows += len(expected)
        cells += len(expected) * len(payload[2])
        return expected

    for name, payload in cases():
        result = verify(name, payload)
        if name == "small calendars":
            base = result
        if name == "shifted calendars":
            compare(name, result, base[::-1])
        if name.startswith("crossings "):
            n = len(result) - 1
            compare(name, result, (b"\x00",) * n + (b"\x01",))
            print("short reports, matched bytes, eligible reports", n, n * (n + 1), 1)

    print("rules  rows-empty  weight-bytes  direct-fetches  packed-fetches  lazy-fetches")
    for width in (32, 128, 512):
        for empty in (False, True):
            payload = gated(width, empty)
            expected = verify(("shared gate", width, empty), payload)
            counts = tuple(probes(fn, payload, expected)
                           for fn in (direct, improved, sparse_calendar))
            # Depth two gives one byte per lane. Each private check owns
            # one bit at 8*j, and the shared check reaches the last lane.
            payload_bytes = width * (width + 1) // 2 + width
            print(width, empty, payload_bytes, *counts)
    for label, result, expected in saved:
        compare(label, result, expected)
    print("Verified batches, rows, rule bytes, saved results", batches, rows, cells, len(saved))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and improved module filenames")
    main(*sys.argv[1:])
