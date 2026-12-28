"""Differential checks for the seat report, splits and online updates."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    counts = [[0] * 5, [0] * 5]
    for i in range(len(data) - 1):
        row = counts[i % 2]
        before, after = data[i], data[i + 1]
        row[0] += before
        row[1] += after
        if before and not after:
            row[2] += 1
        if 0 < after < before:
            row[3] += 1
        if before > after:
            row[4] += before - after
    return (len(data), data[0] if data else None, data[-1] if data else None,
            tuple(counts[0]), tuple(counts[1]))


def exact(value, expected):
    assert type(value) is type(expected)
    if type(expected) is tuple:
        assert len(value) == len(expected)
        for x, y in zip(value, expected):
            exact(x, y)
    else:
        assert value == expected


def splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for cut in cuts:
        exact(merge(scan(data[:cut]), scan(data[cut:])), expected)


def association(data, i, j, expected):
    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
    exact(merge(merge(a, b), c), expected)
    exact(merge(a, merge(b, c)), expected)


def edges():
    sample = bytes((40, 32, 24, 0, 48, 56))
    exact(scan(sample), (6, 40, 56, (112, 88, 1, 1, 32), (32, 72, 0, 1, 8)))
    board = special()
    for n in range(6):
        for fields in product((0, 1, 255), repeat=n):
            data = bytes(fields)
            expected = reference(data)
            exact(board.apply(data), expected)
            splits(data, range(n + 1))
            for i in range(n + 1):
                for j in range(i, n + 1):
                    association(data, i, j, expected)
    binary = bytes(range(256)) + bytes(range(255, -1, -1))
    splits(binary, range(len(binary) + 1))
    data = bytearray(binary + b"\xff\x00\xff")
    for i in (0, 1, 255, 256, 257, 511, 512, 513, 514):
        data[i] ^= 255
        exact(board.apply(bytes(data)), reference(data))
    for n in (515, 513, 512, 511, 257, 256, 255, 2, 1, 0, 256, 257, 515):
        exact(board.apply(bytes(data[:n])), reference(data[:n]))
    largest = binary * 256
    exact(board.apply(largest), reference(largest))
    exact(board.apply(b""), reference(b""))
    exact(board.apply(b"\x00"), reference(b"\x00"))


def check_seed(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
    name, snapshots = next(iter(batch.items()))
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    changed = [abs(len(a) - len(b)) + sum(x != y for x, y in zip(a, b))
               for a, b in zip(snapshots, snapshots[1:])]
    assert sum(n > 6 for n in changed) == 2
    assert any(0 < n <= 6 for n in changed)

    rand = Random(seed).random
    a, b = special(), special()
    kept = []
    for data in snapshots:
        expected = reference(data)
        exact(scan(data), expected)
        assert len(repr(expected)) <= 8192
        i, j = sorted(int(rand() * (len(data) + 1)) for _ in range(2))
        association(data, i, j, expected)
        answer = a.apply(data)
        exact(answer, expected)
        kept.append((answer, expected))
        unrelated = bytes(int(rand() * 256) for _ in range(int(rand() * 850)))
        exact(b.apply(unrelated), reference(unrelated))
        exact(a.apply(bytes(bytearray(data))), expected)
    del a, b
    for old, expected in kept:
        exact(old, expected)
    print("seed", seed, len(snapshots), "snapshots,", total, "bytes,",
          changed.count(0), "unchanged polls")
    return name, snapshots


if __name__ == "__main__":
    edges()
    name1, first = check_seed(1)
    name2, second = check_seed(2)
    assert name1 == name2 and first != second
    print("All seat totals, merge laws and online checks passed.")
