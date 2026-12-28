"""Compare four batch implementations on complete ordered replies."""

import importlib.util
from itertools import combinations_with_replacement
import sys

import improved


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            exact(a, b) for a, b in zip(actual, expected))
    return actual == expected


def snapshot(answer):
    return tuple(None if row is None else tuple(x for x in row) for row in answer)


def cases():
    jobs = ((40, 0), (0, 15), (80, 10), (2, 30), (0, 0), (500, 4), (1, 6))
    readings = (8, -11, 20, 18, -25, 5, -1)
    data = (("queue", jobs), ("pressure", readings), ("lines", "\n\rA\n\nx\0"))
    small = [(a, b) for a in range(4) for b in range(a, 4)]
    for kind, source in data:
        yield "no requests", (kind, source, ())
        yield "no data", (kind, source[:0], ((0, 0), (0, 0)))
        yield "singleton", (kind, source, ((1, 6),))
        yield "empty inside", (kind, source, ((0, 7), (3, 3), (0, 7)))
        yield "touching", (kind, source, ((3, 7), (0, 3), (1, 2), (2, 3)))
        yield "separated", (kind, source, ((4, 7), (0, 3), (5, 7), (0, 2), (1, 3)))
        for x, y, z in combinations_with_replacement(small, 3):
            yield "small triples", (kind, source[:3], (z, x, y))

    huge = 10**45
    for kind, source in (
        ("pressure", (-huge, 4, 4, huge, -1, -huge, huge)),
        ("pressure", (4,) * 7),
        ("pressure", tuple(range(-8, 13))),
        ("pressure", tuple(range(12, -20, -1))),
        ("queue", ((huge, 0), (1, huge), (0, 0), (2 * huge + 1, huge),
                   (5, 100), (1, 0), (4, 3))),
    ):
        n = len(source)
        yield "all ranges", (kind, source, tuple(
            (a, b) for b in range(n, -1, -1) for a in range(b + 1)))
        yield "shared pivot", (kind, source, tuple(
            (a, b) for a in range(n // 2 + 1) for b in range(n // 2 + 1, n + 1)))

    for text in ("t" * 700, "\n" * 700, "a" * 130 + "\n" + "b" * 569,
                 "A\n\0\n\r\n\v" * 100, "c" * 160 + "\n" * 3 + "x" * 537):
        yield "split edges", ("lines", text,
                              ((0, 700), (130, 131), (130, 500), (0, 131), (130, 131)))
        yield "several runs", ("lines", text,
                               ((420, 700), (10, 300), (421, 601), (0, 200), (0, 300)))
        yield "short then long", ("lines", text,
                                  ((0, 5), (500, 502), (0, 129), (0, 128), (4, 5)))
        yield "scattered", ("lines", text,
                            ((0, 700), (7, 7), (1, 500), (3, 64), (350, 645), (700, 700)))
    text = "x" * 300 + "\n" + "z\nword\n\n" * 140
    yield "wide line outside", ("lines", text, tuple((305 + i, 1390 - i) for i in range(24)))
    for kind, source in (("pressure", tuple((i * 73) % 209 - 94 for i in range(256))),
                         ("queue", tuple(((7 * i) % 333, i % 9) for i in range(256))),
                         ("lines", "x\nyy\n\na\n" * 32)):
        crossing = tuple(w for i in range(64) for w in ((i, i + 1), (i, len(source))))
        yield "long suffixes", (kind, source, crossing)
        crowded = tuple((i, 192 + i) for i in range(64))
        yield "interrupted common core", (kind, source, crowded + ((96, 96),))
        yield "repeated", (kind, source, ((2, 202),) * 56)


def span_cost(windows, descending):
    # Source spans for the two existing numeric grouping rules.
    pairs = sorted(set(windows), reverse=descending)
    total = groups = i = 0
    while i < len(pairs):
        lo, hi = pairs[i]
        left, right = lo, hi
        i += 1
        while i < len(pairs):
            a, b = pairs[i]
            if max(a, lo) >= min(b, hi):
                break
            lo, hi = max(lo, a), min(hi, b)
            left, right = min(left, a), max(right, b)
            i += 1
        total += right - left
        groups += 1
    return groups, total


def check_coverage():
    windows = tuple(w for i in range(64) for w in ((i, i + 1), (i, 256)))
    covered = []
    combinations = 0

    def scan(_, a, b):
        covered.extend(range(a, b))
        return b - a

    def join(x, y):
        nonlocal combinations
        combinations += 1
        return x + y

    actual = improved._tree(None, windows, scan, join, 0)
    assert actual == tuple(b - a for a, b in windows)
    assert sorted(covered) == list(range(256))
    print("Suffix family, modeled numeric (groups, total span) ascending",
          span_cost(windows, False), "descending", span_cost(windows, True))
    print("Lazy tree with a counting reducer, positions", len(covered),
          "joins", combinations)

    # Concatenating positions exposes reversed joins. A hole between two
    # clusters should remain unread, even with empty requests in that hole.
    covered.clear()
    sparse = ((1, 15), (98, 124), (2, 8), (64, 64), (6, 25), (98, 124),
              (107, 129), (8, 21), (99, 103), (120, 135))

    def sequence(_, a, b):
        covered.extend(range(a, b))
        return tuple(range(a, b))

    result = improved._tree(None, sparse, sequence, join, ())
    assert result == tuple(tuple(range(a, b)) for a, b in sparse)
    assert sorted(covered) == list(range(1, 25)) + list(range(98, 135))
    print("Sparse ordered concatenation passed with", len(covered), "positions")


def main():
    if len(sys.argv) != 3 or not __debug__:
        raise SystemExit("Run with assertions enabled and supply trial.py and competitor.py")
    original = load_module("original", sys.argv[1])
    challenger = load_module("challenger", sys.argv[2])
    methods = (original.direct, original.strong, original.optimized,
               challenger.competitor, improved.improved)
    saved = []
    checked = requests = 0

    def compare(name, payload):
        nonlocal checked, requests
        results = [method(payload) for method in methods]
        expected = snapshot(results[0])
        assert len(expected) == len(payload[2]), name
        for method, result in zip(methods, results):
            if not exact(result, expected):
                raise AssertionError((name, payload, method.__name__, result, expected))
        saved.append((name, expected, results))
        checked += 1
        requests += len(expected)

    for seed in (1, 2):
        for title, payload in original.cases(seed).items():
            compare((seed, title), payload)
            print("Seed", seed, title, len(payload[2]), "ordered replies agree")
    for name, payload in cases():
        compare(name, payload)
    for name, expected, results in saved:
        assert all(exact(result, expected) for result in results), name
    print("Passed", checked, "batches and", requests, "replies per method, including rechecks")
    check_coverage()


if __name__ == "__main__":
    main()
