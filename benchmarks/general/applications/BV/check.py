"""Independent record-by-record checks for the photo metadata summary."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    stars, colors = [0] * 7, [0] * 7
    for i in range(0, len(data) - 1, 2):
        r, c = data[i], data[i + 1]
        stars[r if r <= 5 else 6] += 1
        colors[c if c <= 5 else 6] += 1
    return len(data), tuple(stars), tuple(colors), data[-1] if data else None


def check_reply(actual, expected):
    assert type(actual) is tuple and actual == expected
    n, stars, labels, last = actual
    assert type(n) is int and (last is None if not n else type(last) is int)
    for counts in (stars, labels):
        assert type(counts) is tuple and len(counts) == 7
        assert all(type(value) is int and value >= 0 for value in counts)
        assert sum(counts) == n // 2
    assert len(repr(actual)) <= 8192


def splits(data, positions):
    expected = reference(data)
    check_reply(scan(data), expected)
    for i in positions:
        check_reply(merge(scan(data[:i]), scan(data[i:])), expected)


def samples(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    name, snapshots = next(iter(jobs.items()))
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    print("seed", seed, "snapshots", len(snapshots), "bytes", total)
    return name, snapshots


def main():
    name, first = samples(1)
    other, second = samples(2)
    assert name == other and first != second
    left, right = special(), special()
    saved = []
    for i in range(max(len(first), len(second))):
        for engine, inputs in ((left, first), (right, second)):
            if i >= len(inputs):
                continue
            data = inputs[i]
            n = len(data)
            splits(data, (0, 1, 2, 3, 37, 256, 1023, n // 2, n - 2, n - 1, n))
            expected = reference(data)
            answer = engine.apply(data)
            check_reply(answer, expected)
            check_reply(engine.apply(data), expected)
            saved.append((answer, expected))

    edges = (b"", b"\x00", b"\xff", b"\x05\x03", b"\x02\x00\x04",
             b"\x02\x00\x05", b"\x06\xfe", bytes(range(256)))
    for seed in (1, 2):
        draw = Random(seed).random
        raw = bytes(int(draw() * 256) for _ in range(513))
        for data in (*edges, raw, raw[::-1], raw[:512], b""):
            splits(data, range(len(data) + 1))
            check_reply(left.apply(data), reference(data))
    for a, b, c in product(edges, repeat=3):
        x, y, z = scan(a), scan(b), scan(c)
        expected = reference(a + b + c)
        check_reply(merge(merge(x, y), z), expected)
        check_reply(merge(x, merge(y, z)), expected)
    maximum = bytes(range(256)) * 512
    splits(maximum, (1, 65535, 65536, 131071))
    check_reply(right.apply(maximum), reference(maximum))
    del left, right
    for answer, expected in saved:
        check_reply(answer, expected)
    print("OK: whole snapshots, split records, 512 triples and saved replies")


if __name__ == "__main__":
    main()
