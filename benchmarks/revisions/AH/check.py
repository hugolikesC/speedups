"""Standalone differential checks for the device log workload."""

from itertools import product
from random import Random

from workload import cases, special


def naive(data):
    head = tail = best = 0
    for i, code in enumerate(data):
        if code == 0:
            tail += 1
            if i == head:
                head += 1
            if tail > best:
                best = tail
        else:
            tail = 0
    return len(data), head, tail, best


def toys():
    for n in range(8):
        for codes in product((0, 255), repeat=n):
            yield bytes(codes)
    for code in range(256):
        yield bytes([0, code, 0, 0, code, 0])
    yield bytes(range(256))
    yield bytes(reversed(range(256)))


def revisions(rng):
    # Exact block boundaries, tied maxima, shifted suffixes and long joins.
    block = bytes(2048)
    base = block * 3 + b"\x80" + block * 3
    yield from (block[:-1], block, block + b"\xff", base, base,
                block * 6, block * 3 + b"\x00\xff" + block * 3,
                b"\x01" + base, base, base + b"\x02", base,
                b"\x7f" * len(base), b"", base, block, block * 4, b"")
    # Remove an entire block, then insert tiny pieces at either end.
    joined = b"\x05" + block[1:] + block
    yield joined[:2048] + b"\x06" * 2048 + block
    yield joined
    yield b"\x07" + joined
    yield b"\x07" + joined + b"\x08"
    # A noisy log with edits of unrelated lengths and locations.
    buf = bytearray(rng.randbytes(12000))
    yield bytes(buf)
    for _ in range(32):
        start = int(rng.random() * (len(buf) + 1))
        end = start + int(rng.random() * 3000)
        size = int(rng.random() * 3000)
        buf[start:end] = bytes(size) if rng.random() < 0.5 else rng.randbytes(size)
        yield bytes(buf)


def verify(scan, merge, engine, data, cuts):
    expected = naive(data)
    assert scan(data) == expected
    for cut in cuts:
        assert merge(scan(data[:cut]), scan(data[cut:])) == expected
    result = engine.apply(data)
    assert result == expected
    return result, expected


def check(seed):
    workload = cases(seed)
    assert list(workload) == ["device-success-run"]
    scan, merge, docs = workload["device-success-run"]
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1_000_000 <= sum(map(len, docs)) <= 8_000_000
    assert docs == cases(seed)["device-success-run"][2]

    rng = Random(seed)
    main = special(scan, merge)
    other = special(scan, merge)
    saved = []
    for data in toys():
        saved.append(verify(scan, merge, other, data, range(len(data) + 1)))
    edits = iter(revisions(rng))
    for data in docs:
        cut = int(rng.random() * (len(data) + 1))
        saved.append(verify(scan, merge, main, data, (0, cut, len(data))))
        test = next(edits, None)
        if test is not None:
            cut = int(rng.random() * (len(test) + 1))
            saved.append(verify(scan, merge, other, test, (0, cut, len(test))))
    assert next(edits, None) is None
    del main, other
    assert all(actual == expected for actual, expected in saved)


if __name__ == "__main__":
    check(1)
    check(2)
    print("Device log checks passed.")
