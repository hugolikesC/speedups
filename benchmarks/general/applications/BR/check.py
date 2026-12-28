"""Differential and composition checks for complete and fragmented forecasts."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    stops = late = best = head = run = 0
    offset = -1
    for i, delay in enumerate(data):
        if delay != 255:
            stops += 1
        if 30 <= delay < 255:
            late += 1
            run += 1
            if i == head:
                head += 1
            if run > best:
                best, offset = run, i + 1 - run
        else:
            run = 0
    return len(data), stops, late, best, offset, head, run


def equal(answer, expected):
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (answer, expected)
    assert len(repr(answer)) <= 8192


def check(data, client, cuts):
    expected = reference(data)
    equal(scan(data), expected)
    reply = client.apply(data)
    equal(reply, expected)
    for cut in cuts:
        equal(merge(scan(data[:cut]), scan(data[cut:])), expected)
    return reply, expected


def small(client):
    count = 0
    for size in range(6):
        for values in product((29, 30, 255), repeat=size):
            data = bytes(values)
            _, expected = check(data, client, range(size + 1))
            for i in range(size + 1):
                for j in range(i, size + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    equal(merge(merge(a, b), c), expected)
                    equal(merge(a, merge(b, c)), expected)
                    count += 1
    print("Three-way splits checked", count)


def main():
    client, other = special(), special()
    small(client)
    example = bytes((8, 31, 37, 255, 32, 40))
    equal(scan(example), (6, 5, 4, 2, 1, 0, 2))
    for data in (example, bytes(range(256)), bytes(range(255, -1, -1)),
                 bytes((254, 255, 255, 30, 31, 0, 255)), b"\xff" * 16):
        check(data, other, range(len(data) + 1))
    for data in (b"\x1e" * 131072, b"\x1e\x00" * 65536,
                 b"\x00" * 65536 + b"\xfe" * 65536):
        check(data, client, (0, 1, 65535, 65536, 65537, len(data)))

    saved = []
    previous = None
    for seed in (1, 2):
        draw = Random(seed).random
        binary = bytes(int(draw() * 256) for _ in range(513))
        check(binary, other, range(len(binary) + 1))
        suite = cases(seed)
        assert type(suite) is dict and len(suite) == 1
        name, = suite
        assert type(name) is str and name == "Late stop streaks on transit departure boards"
        snapshots = suite[name]
        assert type(snapshots) is tuple and len(snapshots) == 20
        total = sum(map(len, snapshots))
        assert 80000 <= total <= 1600000
        if previous is not None:
            assert all(a != b for a, b in zip(previous, snapshots))
        for index, data in enumerate(snapshots):
            assert type(data) is bytes and len(data) <= 131072
            trips = data.split(b"\xff")
            assert trips[-1] == b"" and 192 <= len(trips) - 1 <= 256
            assert all(30 <= len(t) <= 56 for t in trips[:-1])
            n = len(data)
            first = len(trips[0])
            cuts = (0, 1, first - 1, first, first + 1, n // 2, n - 1, n)
            saved.append(check(data, client, cuts))
            equal(other.apply(binary), reference(binary))
            combined = scan(b"")
            step = 41 + index
            for start in range(0, n, step):
                combined = merge(combined, scan(data[start:start + step]))
            equal(combined, saved[-1][1])
        assert cases(seed) == suite
        previous = snapshots
        print("Seed", seed, "snapshots", len(snapshots), "bytes", total)
    for reply, expected in saved:
        equal(reply, expected)
    print("All forecast checks passed")


if __name__ == "__main__":
    main()
