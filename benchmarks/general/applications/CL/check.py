"""Independent sequential oracle, composition tests and online checks."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    customers = agents = ends = answered = missed = 0
    run = peak = leading = 0
    first = None
    for byte in data:
        if byte > 2:
            continue
        if first is None:
            first = byte
        if byte == 1:
            customers += 1
            run += 1
            if not agents and not ends:
                leading += 1
            peak = max(peak, run)
        else:
            if byte == 2:
                agents += 1
                if run:
                    answered += 1
            else:
                ends += 1
                if run:
                    missed += 1
            run = 0
    return customers, agents, ends, answered, missed, peak, leading, run, first


def exact(reply, expected):
    assert type(reply) is tuple and reply == expected, (reply, expected)
    assert all(type(x) is type(y) for x, y in zip(reply, expected))
    assert all(x is None or x.bit_length() <= 256 for x in reply)
    assert len(repr(reply)) <= 8192


def splits(data, points):
    expected = reference(data)
    exact(scan(data), expected)
    for i in points:
        left = scan(data[:i])
        right = scan(data[i:])
        exact(merge(left, right), expected)
        j = (i + len(data)) // 2
        middle, end = scan(data[i:j]), scan(data[j:])
        exact(merge(merge(left, middle), end), expected)
        exact(merge(left, merge(middle, end)), expected)


def main():
    edge = (b"", b"body only", b"\x01", b"\x01text\x03note", b"\x01text\x03note\x02",
            b"\x01edit\x02", b"\x01edit\x02\x01more", b"\x00", b"", bytes(range(256)),
            b"\x01\x03\xff\x01\x02\x02\x01\x00\x01", b"\x00\x02\x01\x01")
    for data in edge:
        splits(data, range(len(data) + 1))
    for size in range(5):
        for raw in product((0, 1, 2, 3, 255), repeat=size):
            data = bytes(raw)
            splits(data, range(size + 1))

    saved = []
    left, right = special(), special()
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and cases(seed) == jobs
        name, = jobs
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        batch = jobs[name]
        assert type(batch) is tuple and 4 <= len(batch) <= 64
        assert all(type(x) is bytes and len(x) <= 131072 for x in batch)
        total = sum(map(len, batch))
        assert 80000 <= total <= 1600000
        if seed == 1:
            previous = name, batch
        else:
            assert previous[0] == name and previous[1] != batch
        print("Seed", seed, len(batch), "snapshots,", total, "bytes")
        draw = Random(seed).random
        noise = bytes(int(draw() * 256) for _ in range(2049))
        splits(noise, range(0, len(noise) + 1, 17))
        for data in batch:
            n = len(data)
            splits(data, (0, 1, 7, 31, 127, n // 2, n - 1, n))
        streams = edge + batch + (noise, noise, b"", b"\x01" * 131072, b"\x02" * 131072)
        for a, b in zip(streams, reversed(streams)):
            for panel, data in ((left, a), (right, b)):
                expected = reference(data)
                exact(scan(data), expected)
                answer = panel.apply(data)
                exact(answer, expected)
                saved.append((answer, expected))
    del panel, left, right
    for actual, expected in saved:
        exact(actual, expected)
    print("Composition, binary data, interleaved panels and retained replies passed")


if __name__ == "__main__":
    main()
