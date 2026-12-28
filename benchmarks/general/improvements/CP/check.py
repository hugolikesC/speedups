"""Differential checks for the three occurrence interfaces."""

import importlib.util
from itertools import product
import sys

from improved import _Directory, improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b, label):
    if type(a) is not type(b):
        raise AssertionError((label, type(a), type(b)))
    if type(a) is tuple:
        if len(a) != len(b):
            raise AssertionError((label, len(a), len(b)))
        for i, (left, right) in enumerate(zip(a, b)):
            same(left, right, (label, i))
    elif a != b:
        raise AssertionError((label, a, b))


def oracle(payload):
    op, column, data, requests = payload
    if op == "line":
        lines = column.split(b"\n")
        return tuple(lines[i] if i < len(lines) else None for i in requests)
    out = []
    for key, a, b in requests:
        hits = [row for code, row in zip(column, data) if code == key]
        if op == "gap":
            out.append(None if b >= len(hits) else hits[b] - hits[a])
        else:
            out.append(tuple(hits[a:] if b is None else hits[a:a + b]))
    return tuple(out)


def pages(labels, requests):
    # Equal records, repeated references and bool/int distinctions count.
    cycle = ((3, False), (3, 0), (3, False), b"x", None, 11)
    records = tuple(cycle[i % len(cycle)] for i in range(len(labels)))
    return "page", labels, records, requests


def extra():
    huge = 1 << 80
    for op, src, data in (("line", b"", None), ("gap", b"", ()), ("page", (), ())):
        yield op, src, data, ()
    yield "line", b"", None, (0, 1, huge, 0)
    yield "gap", b"", (), ((0, 0, 0), (255, 0, huge))
    yield pages((), ((1, 0, None), ("1", 0, 1)))
    for size in range(6):
        for bits in product((0, 1), repeat=size):
            yield "line", bytes(10 if v else 0 for v in bits), None, (5, 3, 2, 0, 1, 4, 0, 6)
            yield "gap", bytes(bits), tuple(-v for v in range(size)), (
                (1, 1, 2), (1, 0, 0), (0, 0, 1), (0, 0, 0), (1, 0, 1))
            yield pages(bits, ((1, 0, 1), (0, 0, 0), (0, 1, None), (1, 0, None)))
    for length in (1023, 1024, 1025, 1535, 1536, 2049):
        for sep in (b"", b"\n", b"\n\n\n"):
            src = b"x" * length + sep + b"z" * 1700 + b"\r\n\0\n"
            yield "line", src, None, (3, 0, 6, 5, 1, huge, 0, 4, 2, 7)
    # Empty blocks in the rank directory, trailing LF and reversed ranks.
    text = b"\n" * 1024 + b"d" * 2048 + b"\nq\n" * 700 + b"\n" * 1024
    yield "line", text, None, (3449, 3448, 3447, 1400, 1023, 1024, 1025, 2200, 0, 1400)
    yield "line", b"\n" * 8192, None, (8192, 8193, 8191, 4096, 511, 1024)
    src = b"\xff" * 1000 + b"\x00" * 2100 + bytes(range(256)) * 9 + b"\xff\x00" * 900
    ticks = tuple((i % 17 - 8) * huge + i for i in range(len(src)))
    yield "gap", src, ticks, (
        (255, 1, 63), (255, 0, 64), (255, 63, 999), (255, 64, 1000),
        (255, 990, 1908), (255, 1, 1909), (255, 10, 10), (255, 3, 69),
        (0, 1050, 1051), (0, 0, 0), (0, 40, 3008), (0, 0, huge),
        (17, 1, 64), (17, 0, 8), (17, 0, 9), (1, 2, 11), (1, 1, 1))
    yield "gap", src, ticks, tuple((code, 0, 0) for code in range(256))
    # A partial group gets a private suffix. Then the shared frontier
    # overtakes the cut and the next page straddles both sources.
    labels = (1,) * 3 + ("1",) * 425 + (1, "1") * 1000 + (2,) * 530
    yield pages(labels, (
        (1, 0, 1), (1, 0, 9), ("1", 0, 120), ("1", 100, 90),
        ("1", 200, 110), ("1", 310, 120), (1, 1, 550), (1, 500, 512),
        (2, 0, 1), (2, 128, None), (3, 0, 1), (1, 2, 4), (1, 0, None),
        (2, 0, None), (1, 0, None), (1, huge, huge), (2, 0, 0)))
    yield pages(labels, ((2, 0, None),))
    yield pages(labels, ((1, 0, huge),))
    yield pages(labels, ((2, 128, 16), (2, 516, None), (1, huge, 1)))
    yield pages((7,) * 2500, ((7, 128, 30), (7, 511, 1028), (7, 2498, None)))
    yield pages((7,) * 2500, ((7, 0, 128), (7, 256, 2), (7, 128, 128),
                               (7, 200, 400), (7, 40, 2100), (7, 0, None)))
    yield pages(tuple(range(2000)), ((1999, 0, 1), (1999, 0, 3), (0, 0, 1)))
    # Adverse. Three remote singleton queues force a dense drain after
    # two separate probes. A direct seek need never group unrelated records.
    yield pages(tuple(range(3000)), ((2999, 0, 1), (2998, 0, 1), (2997, 0, 1)))
    yield pages(("k",) + (1,) * 1024, (
        ("k", 0, 2), ("k", 0, 3), (2, 0, 1), (1, 0, 200), ("k", 0, 5)))
    for interval in (5, 127, 128, 129, 512, 513):
        source = tuple("far" if i % interval == 0 else i % 4 for i in range(2113))
        yield pages(source, (
            ("far", 0, 2), (2, 100, 11), (2, 236, 9), ("far", 1, 14),
            (0, 190, 3), (1, 300, 1), (3, 20, 5), ("far", 3, None),
            (0, 0, None), ("far", 0, 0), (2, 0, None)))


def structural():
    # Exactly 4,096 matches. Two endpoint blocks suffice for a late gap.
    src = b"\x07\x00" * 4096
    index = _Directory(src, 7)
    assert index.position(4095) == 8190 and index.position(0) == 0
    assert len(index.counts) == 17 and set(index.decoded) == {0, 15}
    assert sum(map(len, index.decoded.values())) == 512
    assert index.position(4096) == -1 and index.position(777) == 1554
    ticks = tuple(range(len(src)))
    return "gap", src, ticks, ((7, 0, 4095), (7, 0, 4096), (7, 777, 777))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py TRIAL_FILE COMPETITOR_FILE")
    original = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (original.direct, original.strong, original.optimized, rival.competitor, improved)
    checks = replies = 0
    retained = []

    def verify(name, payload, save=False):
        nonlocal checks, replies
        expected = oracle(payload)
        for method in methods:
            result = method(payload)
            label = name, method.__name__
            same(result, expected, label)
            if save:
                retained.append((result, expected, label))
        checks += 1
        replies += len(expected)

    for seed in (1, 2):
        for name, job in original.cases(seed).items():
            verify((seed, name), job, True)
    for i, job in enumerate(extra()):
        verify(("edge", i), job)
    verify("late endpoints", structural())
    exports = pages((7,) * 2500, ((7, 0, None),) * 8)
    verify("repeated export", exports)
    result = improved(exports)
    assert all(page is result[0] for page in result)
    for result, expected, label in retained:
        same(result, expected, label)
    print(checks, "jobs,", replies, "answers per method,", len(methods),
          "methods,", len(retained), "saved tuples rechecked")


if __name__ == "__main__":
    main()
