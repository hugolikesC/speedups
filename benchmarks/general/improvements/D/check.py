"""Compare complete immutable replies and audit the sweep with source labels."""

import importlib.util
from itertools import chain
from random import Random
import sys

import improved as solution


TAGS = ("flow", "peak", "lines", "rejects")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalize(jobs):
    if jobs and len(jobs[0]) == 5:
        return tuple((((a, b, patch),), lo, hi) for a, b, patch, lo, hi in jobs)
    return jobs


def oracle(tag, data, jobs):
    results = []
    for edits, lo, hi in jobs:
        for a, b, patch in edits:
            assert 0 <= a <= b <= len(data)
            data = data[:a] + patch + data[b:]
        assert 0 <= lo <= hi <= len(data)
        part = data[lo:hi]
        if tag == "flow":
            net = top = 0
            for value in part:
                net += value
                top = max(net, top)
            result = net, top
        elif tag == "peak":
            result = max(map(abs, part), default=0)
        elif tag == "lines":
            widths = list(map(len, part.split(b"\n")))
            result = len(widths) - 1, widths[0], widths[-1], max(widths)
        else:
            result = sum(value != 0 for value in part)
        results.append(result)
    return tuple(results)


def same(x, y):
    if type(x) is not type(y):
        return False
    if isinstance(y, tuple):
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    return x == y


def audit_sources(initial, jobs):
    # Give every position its own name, even on repeated insertion of
    # exactly the same object. Concatenation exposes reordering at joins.
    original = live = tuple(range(len(initial)))
    next_id = len(live)
    labeled, views = [], []
    for edits, lo, hi in jobs:
        changes = []
        for a, b, patch in edits:
            ids = tuple(range(next_id, next_id + len(patch)))
            next_id += len(patch)
            live = live[:a] + ids + live[b:]
            changes.append((a, b, ids))
        labeled.append((tuple(changes), lo, hi))
        views.append(live[lo:hi])
    scans = []

    def scan(ids, a, b):
        assert 0 <= a < b <= len(ids)
        scans.extend(ids[a:b])
        return ids[a:b]

    replies = solution._sweep(original, labeled, scan, tuple.__add__,
                              lambda parts: tuple(chain.from_iterable(parts)))
    assert replies == tuple(views)
    assert len(scans) == len(set(scans)) and set(scans) == set(chain.from_iterable(views))
    return len(scans)


def verify(name, payload, methods, labels=False):
    tag, data, raw = payload
    jobs = normalize(raw)
    expected = oracle(tag, data, jobs)
    for method in methods:
        actual = method(payload)
        if not same(actual, expected):
            raise AssertionError((name, tag, method.__name__, expected, actual))
    scan, join, fold, _ = solution._operations(tag)
    spans = []
    binary = 0

    def recording(src, a, b):
        assert 0 <= a < b <= len(src)
        spans.append(b - a)
        return scan(src, a, b)

    def merge(left, right):
        nonlocal binary
        binary += 1
        return join(left, right)

    def reduce_parts(parts):
        nonlocal binary
        binary += max(0, len(parts) - 1)
        return fold(parts)

    swept = solution._sweep(data, jobs, recording, merge, reduce_parts)
    assert same(swept, expected), (name, tag, "forced sweep")
    if labels:
        assert audit_sources(data, jobs) == sum(spans), (name, tag, "coverage")
    return sum(hi - lo for _, lo, hi in jobs), sum(spans), len(spans), binary


def series(tag, n):
    values = (0, 10, 10, 255, 65, 0, 13) if tag in ("lines", "rejects") else (
        -4, 0, 3, -8, 8, 4, -2)
    items = (values * ((n + len(values) - 1) // len(values)))[:n]
    return bytes(items) if tag in ("lines", "rejects") else items


def edges(tag):
    src = series(tag, 13)
    empty = src[:0]
    full = src[:6]
    other = src[2:9]
    yield empty, ()
    yield empty, (((), 0, 0),)
    yield empty, ((0, 0, full, 0, 6), (1, 4, other, 1, 9),
                  (0, 10, empty, 0, 0), (0, 0, other, 3, 7))
    yield src, (((), 2, 9), ((), 9, 13), ((), 0, 2), ((), 2, 9))
    yield src, (((), 0, 13), (((3, 10, full), (3, 9, other)), 2, 12),
                (((4, 6, empty), (4, 4, full)), 0, 16),
                (((0, 17, empty),), 0, 0), (((0, 0, src),), 0, 13))
    yield src, ((((0, 0, full), (19, 19, full)), 0, 25),
                (((6, 19, empty),), 6, 6), (((6, 6, other),), 6, 13),
                (((6, 13, other),), 0, 6), ((), 13, 19))
    yield src, (((), 0, 13), (((0, 13, full),), 0, 0), (((0, 6, src),), 0, 13))
    yield src, ((((0, 1, other), (1, 5, other), (1, 5, other)), 0, 25),
                ((), 9, 11), (((0, 0, empty),), 9, 11))
    if tag in ("flow", "peak"):
        big = 1 << 180
        yield (big, -big, -big, big), (((), 0, 4), (((0, 3, (-big,)),), 0, 2))
    else:
        yield b"\n\x00\r\xff\n", (((), 0, 5), (((0, 1, b""),), 0, 3),
                                        (((1, 1, b"\n\n"),), 0, 6))


def random_cases(tag, seed):
    rng = Random(seed)
    for _ in range(75):
        n = rng.randrange(24)
        data = series(tag, n)
        jobs = []
        for _ in range(rng.randrange(1, 15)):
            edits = []
            for _ in range(rng.randrange(5)):
                a = rng.randrange(n + 1)
                b = rng.randrange(a, n + 1)
                patch = series(tag, rng.randrange(10))
                edits.append((a, b, patch))
                n += len(patch) - (b - a)
            lo = rng.randrange(n + 1)
            hi = rng.randrange(lo, n + 1)
            if rng.randrange(4) == 0:
                lo, hi = 0, n
            jobs.append((tuple(edits), lo, hi))
        yield data, tuple(jobs)


def moving(tag):
    # A temporary header changes length between observations of the body.
    n = 8192 if tag in ("lines", "rejects") else 1024
    src = series(tag, n)
    length = 0
    jobs = [((), 0, n)]
    for i in range(1, 80):
        header = series(tag, i % 9)
        pos = len(header) + (i * 83) % n
        value = src[i:i + 1]
        edits = ((0, length, header), (pos, pos + 1, value))
        length = len(header)
        jobs.append((edits, length, length + n))
    return tag, src, tuple(jobs)


def fragmented(tag):
    # Very cheap disjoint reads with a different cut in every interval.
    src = series(tag, 2048)
    jobs = tuple((((i + 1, i + 3, src[3:5]),), i, i + 8)
                 for i in range(0, len(src), 16))
    return tag, src, jobs


def distant(tag):
    # No overlap. Two short reads would still require a large private copy.
    n = 65536
    src = series(tag, n)
    jobs = ((((n - 8, n, src[:4]),), 2, 19),
            (((0, 0, src[:6]),), n - 18, n + 2))
    assert solution._copy_volume(src, jobs) == n
    return tag, src, jobs


def disjoint(tag):
    # Defeat the admission estimate with many wide windows and no reuse.
    width = 4608 if tag in ("lines", "rejects") else 224
    src = series(tag, 16 * width)
    jobs = tuple((((i + 3, i + 4, src[:1]),), i, i + width)
                 for i in range(0, len(src), width))
    return tag, src, jobs


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass trial.py and competitor.py as the two arguments.")
    trial = load_module("trial", sys.argv[1])
    rival = load_module("competitor", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, solution.improved)
    count = 0
    print("Requested units, forced sweep units, scan calls, equivalent binary joins")
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            result = verify(name, payload, methods, True)
            print("seed", seed, payload[0], result)
            count += 1
    for tag in TAGS:
        for i, (src, jobs) in enumerate(edges(tag)):
            verify(("edge", i), (tag, src, jobs), methods, True)
            count += 1
        for seed in (1, 2):
            for i, (src, jobs) in enumerate(random_cases(tag, seed)):
                verify(("generated", seed, i), (tag, src, jobs), methods, True)
                count += 1
        for family in (moving, fragmented, distant, disjoint):
            result = verify(family.__name__, family(tag), methods, True)
            print(family.__name__, tag, result)
            count += 1
    print("Passed full reply and source coverage checks on", count, "batches")


if __name__ == "__main__":
    main()
