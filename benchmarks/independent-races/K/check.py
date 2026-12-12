"""Check the trip aggregate, generator contract and per-advance access bounds."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import partial
from random import Random
from statistics import median
from time import perf_counter_ns
from types import GeneratorType

from fixtures import (PAGE_ROWS, SCAN_ROWS, SEARCHES, _direct, _scan, _seek,
                      _stream, cases)


def reference(rows):
    # This oracle also works on unsorted input.
    groups = defaultdict(list)
    for trip, t in rows:
        groups[trip].append(t)
    return sum(max(times) - min(times) for times in groups.values())


class CountReads:
    def __init__(self, rows):
        self.rows = rows
        self.reads = 0

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        result = self.rows[i]
        self.reads += len(result) if isinstance(i, slice) else 1
        return result


def steps(rows):
    seek = 0
    for lo in range(0, len(rows), PAGE_ROWS):
        stop = min(lo + PAGE_ROWS, len(rows))
        runs = 1 + sum(rows[i - 1][0] != rows[i][0] for i in range(lo + 1, stop))
        seek += (runs + SEARCHES - 1) // SEARCHES
    return (len(rows) + SCAN_ROWS - 1) // SCAN_ROWS, seek


def verify_rows(rows):
    expected = reference(rows)
    for method in (_stream, _direct):
        answer = method(rows)
        assert type(answer) is int and answer == expected

    limits = (1 + SCAN_ROWS, 4 + SEARCHES * (2 + (PAGE_ROWS - 1).bit_length()))
    for method, limit, count in zip((_scan, _seek), limits, steps(rows)):
        source = CountReads(rows)
        it = method(source)
        assert source.reads == 0
        for _ in range(count):
            source.reads = 0
            assert next(it) is None
            assert 0 < source.reads <= limit
        source.reads = 0
        try:
            next(it)
        except StopIteration as end:
            assert type(end.value) is int and end.value == expected
            assert source.reads == 0
        else:
            raise AssertionError("extra yield")
        # Cancellation before starting, mid-run and just before returning.
        for prefix in {0, count // 2, count}:
            it = method(source)
            for _ in range(prefix):
                assert next(it) is None
            reads = source.reads
            it.close()
            assert source.reads == reads
    return expected


def finish(it):
    try:
        while True:
            next(it)
    except StopIteration as end:
        return end.value


def verify_factories(rows, direct, factories):
    expected = verify_rows(rows)
    assert direct() == expected
    assert type(factories) is dict and list(factories) == ["scan", "seek"]
    for make, count in zip(factories.values(), steps(rows)):
        assert make.args[0] is rows
        a, b = make(), make()
        assert type(a) is type(b) is GeneratorType and a is not b
        for _ in range((count + 1) // 2):
            assert next(a) is None and next(b) is None
        a.close()
        assert finish(b) == finish(make()) == expected
    assert direct() == expected
    return expected


def boundaries():
    # Singletons, exact and split pages, long continuations and skipped IDs.
    for lengths in [(), (1,), (31, 32, 33), (255, 1, 257), (4095, 2, 1),
                    (4096, 1), (4097,), (17000,), (1,) * 4097,
                    (1, 511) * 8, (32,) + (1,) * 2000, (1, 255, 3, 4096, 10000)]:
        rows = tuple((3 * trip - 1, 7 * j + j * j)
                     for trip, length in enumerate(lengths) for j in range(length))
        verify_rows(rows)
    # Every possible trip boundary pattern on nine observations.
    for bits in range(256):
        rows = [(0, 0)]
        for i in range(8):
            rows.append((rows[-1][0] + ((bits >> i) & 1), (i + 1) ** 2))
        verify_rows(tuple(rows))


def measure(rows, direct, factories, expected, rng):
    methods = {"stream": partial(_stream, rows), "direct": direct}
    for label, make in factories.items():
        methods[label] = lambda make=make: finish(make())
    times = {name: [] for name in methods}
    for _ in range(5):
        for name in rng.sample(list(methods), len(methods)):
            method = methods[name]
            start = perf_counter_ns()
            answer = method()
            times[name].append(perf_counter_ns() - start)
            assert answer == expected
    print("  Median microseconds", *(f"{k}={median(v)/1000:.1f}" for k, v in times.items()))


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--time", action="store_true", help="time isolated methods")
    parser.add_argument("--seed", type=int, default=417)
    args = parser.parse_args()
    boundaries()
    rng = Random(args.seed)
    specs = list(cases(args.seed))
    assert [item[0] for item in specs] == ["k-trips-a", "k-trips-b", "k-trips-c"]
    for name, direct, factories in specs:
        rows = direct.args[0]
        assert type(rows) is tuple and len(rows) == 18000
        assert all(x < y for x, y in zip(rows, rows[1:]))
        expected = verify_factories(rows, direct, factories)
        print(name, "seconds", expected, "scan and seek yields", *steps(rows))
        if args.time:
            measure(rows, direct, factories, expected, rng)
    print("Checks passed.")


if __name__ == "__main__":
    main()
