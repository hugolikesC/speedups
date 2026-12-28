"""Check full scans, split records, associative joins and online polling."""

from itertools import product
from random import Random

import workload


def reference(data):
    sizes = []
    start = 0
    for i, value in enumerate(data):
        if value == 12:
            sizes.append(i - start)
            start = i + 1
    tail = len(data) - start
    if not sizes:
        return 0, 0, 0, 0, tail, tail
    winner = max(range(len(sizes)), key=sizes.__getitem__)
    return (len(sizes), sum(n == 0 for n in sizes), sizes[winner],
            winner + 1, sizes[0], tail)


def exact(got, expected):
    assert type(got) is tuple and len(got) == 6
    assert all(type(v) is int and v.bit_length() <= 256 for v in got)
    assert got == expected, (got, expected)


def splits(data, cuts):
    expected = reference(data)
    exact(workload.scan(data), expected)
    for i in cuts:
        left = workload.scan(data[:i])
        exact(workload.merge(left, workload.scan(data[i:])), expected)
        for j in cuts:
            if j >= i:
                middle = workload.scan(data[i:j])
                right = workload.scan(data[j:])
                exact(workload.merge(workload.merge(left, middle), right), expected)
                exact(workload.merge(left, workload.merge(middle, right)), expected)


def replay(stream):
    forward, backward = workload.special(), workload.special()
    saved = []
    for a, b in zip(stream, reversed(stream)):
        for monitor, data in ((forward, a), (backward, b)):
            expected = reference(data)
            exact(workload.scan(data), expected)
            answer = monitor.apply(data)
            exact(answer, expected)
            saved.append((answer, expected))
    del forward, backward
    for answer, expected in saved:
        exact(answer, expected)


def main():
    previous = None
    for seed in (1, 2):
        job = workload.cases(seed)
        assert type(job) is dict and len(job) == 1 and job == workload.cases(seed)
        (name, stream), = job.items()
        assert type(name) is str and 0 < len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(stream) is tuple and 4 <= len(stream) <= 64
        assert all(type(data) is bytes and len(data) <= 131072 for data in stream)
        total = sum(map(len, stream))
        assert 80000 <= total <= 1600000
        if previous is not None:
            assert name == previous[0] and stream != previous[1]
        previous = name, stream
        pairs = tuple(zip(stream, stream[1:]))
        repeats = sum(a == b for a, b in pairs)
        assert repeats > len(pairs) // 2
        assert any(b != a and b.startswith(a) for a, b in pairs)
        assert any(not b.startswith(a) for a, b in pairs)
        replay(stream)
        splits(stream[-1], (0, 1, 127, 1025, 4093, len(stream[-1])))
        rng = Random(seed)
        binary = bytes(int(rng.random() * 256) for _ in range(4097))
        cuts = (0, 1, 17, 255, 513, 1023, 2049, 4095, 4096, 4097)
        splits(binary, cuts)
        replay((b"", binary[:9], binary, binary, binary[:1], b"", binary[::-1]))
        print(seed, len(stream), total, repeats)

    for n in range(6):
        for word in product((0, 12, 255), repeat=n):
            splits(bytes(word), range(n + 1))
    edge = (b"", b"x", b"xy", b"xy\f", b"xy\f\f", b"xy\f\fab",
            b"xy\f\fab\f", b"xx\f\fab\f", b"\f", b"\f\f", b"")
    replay(edge)
    exact(workload.scan(b"xy\f\fab\f"), (3, 1, 2, 1, 2, 0))
    exact(workload.scan(b"\f\f"), (2, 2, 0, 1, 0, 0))
    replay((bytes(range(256)) * 512, bytes(131072), b"\f" * 4096))
    print("ok")


if __name__ == "__main__":
    main()
