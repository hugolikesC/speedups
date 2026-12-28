"""Differential and split-boundary tests using an independent record parser."""

from random import Random
import re

from workload import cases, merge, scan, special


def reference(data):
    count = 0
    units = {b"N": 0, b"R": 0, b"H": 0}
    for flag, size, done in re.findall(rb"WO#[0-9]{6} ([NRH]) ([0-9]{4}) ([0-9]{4})\n", data):
        remaining = max(0, int(size) - int(done))
        units[flag] += remaining
        count += remaining > 0
    return (count, units[b"N"], units[b"R"], units[b"H"]), data[:21], data[-21:]


def same(got, want):
    assert got == want and type(got) is type(want) is tuple
    assert type(got[0]) is tuple and all(type(x) is int and x.bit_length() <= 256 for x in got[0])
    assert type(got[1]) is type(got[2]) is bytes and len(repr(got)) <= 8192


def splits(data, cuts):
    expected = reference(data)
    same(scan(data), expected)
    for i in cuts:
        left, right = scan(data[:i]), scan(data[i:])
        same(merge(left, right), expected)
        j = min(len(data), i + 1 + i % 23)
        middle, end = scan(data[i:j]), scan(data[j:])
        same(merge(merge(left, middle), end), expected)
        same(merge(left, merge(middle, end)), expected)


def generated(seed):
    samples = cases(seed)
    assert type(samples) is dict and len(samples) == 1 and samples == cases(seed)
    name, = samples
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", name)
    snapshots = samples[name]
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(b) is bytes and len(b) <= 131072 for b in snapshots)
    assert 80000 <= sum(map(len, snapshots)) <= 1600000
    return name, snapshots


def main():
    normal = b"WO#123456 N 0100 0009\n"
    rush = b"WO#654321 R 5000 0499\n"
    held = b"WO#987123 H 0010 0007\n"
    closed = b"WO#000000 R 0004 0004\nWO#111111 H 0000 0005\n"
    broken = b"WO#00000x R 0123 0000\nWO#000001 N 0+03 0000\n"
    separated = normal[:12] + b"\f" + normal[12:]
    block = normal + rush + held
    assert reference(block)[0] == (3, 91, 4501, 3)
    samples = (
        b"", b"WO#", normal[:-1], block, closed, broken, separated, bytes(range(256)),
        b"\f" + block + b"\f" + block + b"\f", b"WO" + normal + b"\x00" + held,
        b"\xff" + normal + b"\f" + broken + b"\f" + rush + b"\f" + closed,
    )
    a, b = special(), special()
    saved = []
    for data in samples:
        splits(data, range(len(data) + 1))
        expected = reference(data)
        same(a.apply(data), expected)
        same(b.apply(data), expected)
        saved.append((a.apply(data), expected))

    for seed in (1, 2):
        draw = Random(seed).random

        def binary(n):
            return bytes(int(draw() * 256) for _ in range(n))

        for i in range(32):
            data = binary(i) + block + binary(96 - i)
            cuts = [int(draw() * (len(data) + 1)) for _ in range(32)]
            splits(data, cuts)
            same(a.apply(data), reference(data))
            same(b.apply(data[::-1]), reference(data[::-1]))

    first, x = generated(1)
    second, y = generated(2)
    assert first == second and x != y
    for seq in x, y:
        splits(seq[0], (0, 1, 17, 21, 64, 257, len(seq[0]) // 2, len(seq[0])))
        for data in seq:
            expected = reference(data)
            same(scan(data), expected)
            got = a.apply(data)
            same(got, expected)
            saved.append((got, expected))
            same(b.apply(b""), reference(b""))
    for data in (b"\x00" * (131072 - len(block)) + block, b"\f" * 131072, b""):
        same(a.apply(data), reference(data))
        same(scan(data), reference(data))
    del a, b
    for got, expected in saved:
        same(got, expected)
    print("OK")


if __name__ == "__main__":
    main()
