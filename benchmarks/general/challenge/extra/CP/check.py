"""Run with a path to the inspected trial.py."""

import importlib.util
import sys
from itertools import product
from random import Random

from competitor import competitor


def exact(actual, expected):
    assert type(actual) is type(expected), (type(actual), type(expected))
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            exact(got, want)
    else:
        assert actual == expected, (actual, expected)


def oracle(job):
    op, column, data, requests = job
    if op == "line":
        rows = column.split(b"\n")
        return tuple(rows[i] if i < len(rows) else None for i in requests)
    out = []
    for key, begin, end in requests:
        values = tuple(data[i] for i, v in enumerate(column) if v == key)
        if op == "gap":
            out.append(values[end] - values[begin] if end < len(values) else None)
        elif end is None:
            out.append(values[begin:])
        else:
            out.append(values[begin:begin + end])
    return tuple(out)


def edges():
    huge = 1 << 120
    for op, empty in (("line", b""), ("gap", b""), ("page", ())):
        yield op, empty, None if op == "line" else (), ()
    for n in range(6):
        for seq in product((10, 0, 255), repeat=n):
            yield "line", bytes(seq), None, (2, 0, 1, 3, 2, 4, 5, huge)
    for size in (2047, 2048, 2049, 8192):
        raw = b"x" * size + b"\n\n\r\n" + b"y\n" * 3100
        yield "line", raw, None, (0, 2, 1, 3103, 3104, 2200, 0, huge)
    yield "gap", b"", (), ((0, 0, 0), (255, 1, 4))
    yield "gap", bytes(range(256)) * 3, tuple(range(768)), tuple(
        (code, lo, hi) for code in range(256)
        for lo, hi in ((0, 1), (2, 2), (1, 4), (0, 2), (0, huge)))
    yield "page", (), (), (("x", 0, None), ("x", huge, 1), (2, 1, 0))
    labels = tuple(i % 11 for i in range(513))
    rows = ((False, 0, b"v"), None, (True, 1, "v")) * 171
    queries = ((4, 0, 1), (4, 7, 13), (4, 6, 17), ("4", 0, 5),
               ("4", 0, 1), (3, huge, 0), (5, 0, huge), (9, 0, 100),
               (4, 6, 20), ("a", 0, 1), (5, 1, None), (8, 0, 3))
    yield "page", labels, rows, queries
    yield "page", labels, rows, queries[::-1]
    yield "page", labels, rows, ((8, 4, None), (4, 100, None), (0, 6, 1))


def varied(seed):
    r = Random(seed).random

    def pick(n):
        return int(r() * n)

    for n in (1, 12, 127, 128, 129, 160, 257, 768):
        events = bytes(pick(17) for _ in range(n))
        ticks = tuple(pick(2000) - 1000 for _ in events)
        spans = []
        for _ in range(60):
            a = pick(20)
            spans.append((pick(20), a, a + pick(12)))
        yield "gap", events, ticks, tuple(spans)
        names = (0, "0", "east", 123, -7, "")
        labels = tuple(names[pick(len(names))] for _ in events)
        records = tuple((i % 3, bool(i & 1), ticks[i]) for i in range(n))
        pages = [(0, 0, 4)]
        for _ in range(48):
            pages.append((names[pick(len(names))], pick(30), pick(17)))
        pages.extend((name, 3, None) for name in names)
        yield "page", labels, records, tuple(pages)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    held = []
    total = 0

    def verify(job):
        nonlocal total
        expected = oracle(job)
        actual = competitor(job)
        for reply in (actual, trial.direct(job), trial.strong(job), trial.optimized(job)):
            exact(reply, expected)
        if total < 8 or total % 41 == 0:
            held.append((actual, expected))
        total += 1

    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for job in jobs.values():
            verify(job)
    for job in edges():
        verify(job)
    for seed in (1, 2):
        for job in varied(seed):
            verify(job)
    for old, expected in held:
        exact(old, expected)
    print("Exact ordered replies and types passed for", total, "jobs.")


if __name__ == "__main__":
    main(sys.argv[1])
