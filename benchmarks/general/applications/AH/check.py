"""Check complete snapshots and unaligned concatenation against a record decoder."""

from itertools import zip_longest
from random import Random
from struct import iter_unpack

from workload import cases, merge, scan, special


def reference(data):
    whole = len(data) // 4
    grams = volume = 0
    for mass, size in iter_unpack("<HH", data[:4 * whole]):
        grams += mass
        volume += size
    columns = [0, 0, 0, 0]
    for i, value in enumerate(data):
        columns[i % 4] += value
    return (whole, grams, volume), len(data), tuple(columns), data[max(0, len(data) - 3):]


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            equal(a, b)
    else:
        assert actual == expected


def splits(data, cuts):
    expected = reference(data)
    equal(scan(data), expected)
    for i in cuts:
        equal(merge(scan(data[:i]), scan(data[i:])), expected)
        if len(data) <= 12:
            for j in range(i, len(data) + 1):
                a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                equal(merge(merge(a, b), c), expected)
                equal(merge(a, merge(b, c)), expected)
    return expected


def edges():
    prefix = bytes.fromhex("e2 04 23 00 f4 01 0c")
    assert scan(prefix)[0] == (1, 1250, 35)
    assert merge(scan(prefix), scan(b"\x00"))[0] == (2, 1750, 47)
    for n in range(13):
        for data in (bytes(n), b"\xff" * n, (prefix * 2)[:n]):
            splits(data, range(n + 1))
    for data in (bytes(range(256)), bytes(reversed(range(256)))):
        splits(data, range(len(data) + 1))


def changes(rng):
    yield b""
    buf = bytearray(int(rng.random() * 256) for _ in range(7169))
    yield bytes(buf)
    for _ in range(4):
        buf.append(int(rng.random() * 256))
        yield bytes(buf)
    for _ in range(4):
        buf.pop()
        yield bytes(buf)
    for i in (0, 1023, 1024, 3071, 3072, -3, -1):
        buf[i] ^= 255
        yield bytes(buf)
    buf[1] ^= 127
    buf[-2] ^= 128
    yield bytes(buf)
    yield bytes(buf)
    yield bytes(buf[2:]) + b"\x00"
    yield b"\xff" * 131072
    yield b"\xff" * 131071
    yield b"\x01"
    yield b""


def exercise(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
    name, docs = next(iter(batch.items()))
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(docs) is tuple and 4 <= len(docs) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in docs)
    volume = sum(map(len, docs))
    assert 80000 <= volume <= 1600000
    repeats = sum(a == b for a, b in zip(docs, docs[1:]))
    assert repeats > len(docs) // 2
    assert any(len(d) % 4 for d in docs)

    rng = Random(seed)
    primary, secondary = special(), special()
    saved = []
    for left, right in zip_longest(docs, changes(rng)):
        for engine, data in ((primary, left), (secondary, right)):
            if data is None:
                continue
            n = len(data)
            cuts = (0, 1, 2, 3, n // 2, int(rng.random() * (n + 1)), n - 1, n)
            expected = splits(data, (i for i in cuts if 0 <= i <= n))
            answer = engine.apply(data)
            equal(answer, expected)
            assert len(repr(answer)) <= 8192
            saved.append((answer, expected))
    del engine, primary, secondary
    for answer, expected in saved:
        equal(answer, expected)
    print(seed, len(docs), volume, repeats)
    return name, docs


if __name__ == "__main__":
    edges()
    a, first = exercise(1)
    b, second = exercise(2)
    assert a == b and first != second
    print("Manifest checks passed.")
