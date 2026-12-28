"""Differential checks. Supply the original and the challenger modules in order."""

import importlib.util
import sys
from random import Random

from improved import improved


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    return x == y


def colors(width):
    return tuple(bytes((i * 3 + j * 7) % 256 for j in range(width))
                 for i in range(256))


def records(n):
    return tuple((i - 6, i % 9 - 5, 300 - 10 * i, i % 5 == 1) for i in range(n))


def edges():
    data = bytes([0, 255, 255, 0, 1, 127, 128, 0, 224, 0, 255, 47])
    n = len(data)
    table = tuple(bytes([i]) * (i % 4) for i in range(256))
    all_pairs = tuple((a, b) for b in range(n, -1, -1) for a in range(b + 1))
    windows = all_pairs + ((0, n), (1, 3), (0, 0), (0, n))
    lines = ((True, False, 40, False), (-10**30, True, -3, False)) + records(n - 2)
    for op, source, arg in (("rgb", data, colors(3)), ("sales", lines, None),
                            ("rises", data, 128), ("upper", data, None),
                            ("expand", data, table)):
        yield op + " empty batch", (op, source, arg, ())
        yield op + " empty source", (op, source[:0], arg, ((0, 0), (0, 0)))
        yield op + " zero widths", (op, source, arg, ((0, 0), (n, n)))
        yield op + " singleton", (op, source, arg, ((1, 2),))
        yield op + " all ranges", (op, source, arg, windows)
    yield "untagged all empty", (b"", table, ())
    yield "deleted", (data, (b"",) * 256, windows)
    yield "void", ("sales", ((1, 2, 3, True),) * n, None, windows)
    for threshold in (-100, 0, 1, 127, 128, 255, 256, 1000):
        yield f"boundary {threshold}", ("rises", data, threshold, windows)
    # An isolated first sample, real edges at window starts, a false packed
    # seam, a touching pair and two disjoint regions with left context.
    split = ((8, 9), (0, 1), (1, 2), (4, 6), (10, 12), (3, 3), (1, 2))
    yield "context", ("rises", data, 128, split)
    yield "only seam", ("rises", b"\x00\x00\xff\xff\xff", 1, ((0, 2), (3, 5)))
    yield "no event", ("rises", b"\xff" * 300, 200, ((1, 250), (2, 100)))
    yield "empty threshold window", ("rises", b"\xff", 255, ((0, 1),))
    raw = bytes(range(256)) * 8
    drop = tuple(b"" if i % 5 == 0 else bytes([255 - i]) for i in range(256))
    yield "byte filter", (raw, drop, ((0, 1560), (412, 2020), (1900, 2048)))
    yield "small filter", (raw, drop, ((0, 15), (255, 282), (1890, 2025)))
    yield "adjacent delete", (raw, drop, ((19, 20), (20, 21), (21, 22)))
    for width in (0, 1, 2, 3, 4, 8, 9):
        yield f"width {width}", (raw, colors(width), ((12, 95), (5, 63), (260, 400)))
    yield "mixed case binary", ("upper", raw, None, ((10, 210), (1654, 2000), (10, 210)))
    yield "repeated long text", ("upper", raw, None, ((1, 2015),) * 40)
    yield "short sparse", ("upper", raw, None, ((1900, 1911), (0, 3), (99, 101)))
    # Exercise both transitions between cell joins, packed cells and row cuts.
    for length in (127, 128, 511, 512, 513):
        cuts = tuple((i, length - i) for i in range(16))[::-1]
        yield f"sales plan {length}", ("sales", records(length), None, cuts)
        yield f"book plan {length}", (raw[:length], table, cuts)
    # Right ranks can recur out of order while the left rank stays unchanged.
    alias = ((0, 7), (1, 6), (2, 7), (3, 6), (4, 4), (2, 7))
    yield "interleaved ranks", (b"\0\0\0\0\1\2\3", table, alias)
    yield "interleaved events", ("rises", bytes([0, 0, 0, 0, 2, 0, 2]), 1, alias)
    for size in (24, 72, 384):
        # Revisit a right rank after two intervening nonempty replies and
        # insert an empty request. Try the same projection under each plan.
        raw = b"\0" * (size - 4) + b"\1\2\3\1"
        cuts = tuple((i, size - k) for i, k in enumerate((3, 1, 2, 4, 3, 0, 2)))
        yield f"revisit {size}", (raw, table, cuts[::-1])


def synthetic(seed):
    rng = Random(seed)
    for case in range(12):
        n = rng.randrange(1, 321)
        data = bytes(rng.randrange(256) for _ in range(n))
        windows = tuple(tuple(sorted((rng.randrange(n + 1), rng.randrange(n + 1))))
                        for _ in range(rng.randrange(1, 34)))
        windows += windows[::4]
        table = tuple(bytes([i]) * rng.randrange(8) for i in range(256))
        prefix = f"mixed {seed} {case}"
        yield prefix + " crossing", ("rises", data, rng.choice((1, 32, 128, 255)), windows)
        yield prefix + " text", ("upper", data, None, windows)
        yield prefix + " RGB", ("rgb", data, colors(3), windows)
        yield prefix + " sales", ("sales", records(n), None, windows)
        yield prefix + " book", (data, table, windows)


def challenges():
    # The exterior sentinels force a proper interior slice on each inner query.
    data = b"\1" + b"\0" * 511 + b"\1" * 1024 + b"\0" * 511 + b"\1"
    nested = tuple((i, len(data) - i) for i in range(129))
    yield "interior", (data, (b"", b"rgb") + (b"",) * 254, nested)
    yield "interior sales", ("sales", tuple((7, 1, 2, not b) for b in data), None, nested)
    signal = b"\0\1" + b"\0" * 510 + b"\0\1" * 512 + b"\0" * 510 + b"\0\1"
    yield "interior events", ("rises", signal, 1, nested)
    yield "few cuts", (bytes(range(256)) * 16,
                       tuple(bytes([i]) * (i % 5) for i in range(256)),
                       ((10, 100), (0, 4096), (3, 4000), (60, 1000)))
    strips = tuple((160 * i, 160 * i + 64) for i in range(48))
    yield "far strips", ("rgb", bytes(range(256)) * 30, colors(3), strips[::-1])
    # Sparse hits include one exactly at the first position of a later strip.
    source = bytearray(7680)
    for pos in (2, 44, 160, 318, 6000, 7520):
        source[pos] = 128
    yield "sparse events", ("rises", bytes(source), 128, strips[::-1] + ((1, 3),))
    thin = tuple((i, i + 1) for i in range(0, 4096, 72))
    yield "isolated reads", ("rgb", bytes(range(256)) * 16, colors(3), thin)
    yield "isolated rows", ("sales", records(4096), None, thin)
    yield "no sharing", ("sales", records(256), None, tuple((i, i + 1) for i in range(256)))


def main(original_path, rival_path):
    trial = load_module("trial", original_path)
    rival = load_module("rival", rival_path)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    count = failures = 0
    retained = []
    for seed in (1, 2):
        retained.extend((f"visible {seed} {name}", payload)
                        for name, payload in trial.cases(seed).items())
    retained.extend(edges())
    for seed in (1, 2):
        retained.extend(synthetic(seed))
    retained.extend(challenges())
    for name, payload in retained:
        count += 1
        expected = trial.direct(payload)
        for method in methods:
            try:
                actual = method(payload)
                if not same(actual, expected):
                    raise AssertionError("ordered values or types differ")
                if method is improved and name.startswith("interior"):
                    # An implementation property, separate from value equality.
                    first = 2 if name == "interior events" else 1
                    if not all(x is actual[first] for x in actual[first + 1:]):
                        raise AssertionError("interior reply was rematerialized")
                    print(name, "separate and shared slice lengths",
                          sum(map(len, expected[first:])), len(actual[first]))
                if method is improved and name.startswith("visible"):
                    # Deliberately interleave another operation before rereading.
                    improved(("upper", b"xy", None, ((0, 2),)))
                    if not same(actual, expected) or not same(method(payload), expected):
                        raise AssertionError("saved result or replay changed")
            except Exception as exc:
                failures += 1
                print("FAIL", name, method.__name__, type(exc).__name__, str(exc))
    print(count, "jobs,", len(methods) * count, "comparisons,", failures, "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply trial.py and competitor.py in order")
    main(*sys.argv[1:])
