"""Check whole-file replies and composition against a byte-by-byte decoder."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    first = last = b""
    n = w = nw = wn = 0
    for i in range(1, len(data)):
        if data[i - 1] != 30:
            continue
        if data[i] == 78:
            n += 1
            if last == b"W":
                wn += 1
            last = b"N"
        elif data[i] == 87:
            w += 1
            if last == b"N":
                nw += 1
            last = b"W"
        else:
            continue
        if not first:
            first = last
    return data[:1], data[-1:], first, last, n, w, nw, wn


def exact(got, expected):
    assert type(got) is tuple and len(got) == 8
    assert all(type(x) is bytes for x in got[:4])
    assert all(type(x) is int for x in got[4:])
    assert got == expected


def verify(engine, data, cuts):
    expect = reference(data)
    assert len(repr(expect)) <= 8192
    whole = scan(data)
    answer = engine.apply(data)
    exact(whole, expect)
    exact(answer, expect)
    parts = scan(b"")
    start = 0
    for stop in sorted(cuts):
        exact(merge(scan(data[:stop]), scan(data[stop:])), expect)
        parts = merge(parts, scan(data[start:stop]))
        start = stop
    exact(merge(parts, scan(data[start:])), expect)
    return answer, whole, expect


def small(engine):
    # Includes isolated separators, partial headers, repeated tags and NUL.
    for size in range(6):
        for seq in product((0, 30, 78, 87), repeat=size):
            data = bytes(seq)
            expect = verify(engine, data, range(size + 1))[2]
            for left in range(size + 1):
                for right in range(left, size + 1):
                    a, b, c = scan(data[:left]), scan(data[left:right]), scan(data[right:])
                    exact(merge(a, merge(b, c)), expect)
                    exact(merge(merge(a, b), c), expect)


def validate(seed):
    items = cases(seed)
    assert type(items) is dict and len(items) == 1 and items == cases(seed)
    name, snapshots = next(iter(items.items()))
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(snapshots) is tuple and len(snapshots) == 35
    assert all(type(s) is bytes and 0 <= len(s) <= 131072 for s in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    previous = []
    for i, data in enumerate(snapshots):
        rows = data.split(b"\n")
        assert rows.pop() == b"" and 320 <= len(rows) <= 480
        for line in rows:
            code, serial, part, qty = line.split(b",")
            assert code == (b"\x1eN" if int(part) < 5000 else b"\x1eW")
            assert len(serial) == 7 and 1 <= int(qty) <= 96
        overlap = set(previous).intersection(rows)
        if i % 7 == 0:
            assert not overlap
        else:
            assert 35 * len(previous) <= 100 * len(overlap) <= 60 * len(previous) + 100
        previous = rows
    print(seed, len(snapshots), total)
    return name, snapshots


def check():
    name, one = validate(1)
    other, two = validate(2)
    assert name == other and one != two
    a, b = special(), special()
    saved = []
    for x, y in zip(one, two):
        for engine, data in ((a, x), (b, y)):
            cuts = (0, 1, 7, len(data) // 2, data.rfind(b"\x1e") + 1, len(data))
            saved.append(verify(engine, data, cuts))
    for seed in (1, 2):
        draw = Random(seed).random
        raw = bytes(int(256 * draw()) for _ in range(512))
        data = raw + b"\x1eN\xff\x1e\x1eW" + bytes(range(256)) + raw[::-1]
        verify(b, data, range(0, len(data), 7))
    small(a)
    verify(b, one[0], (1, 1, 2, 15))
    del a, b
    for answer, whole, expected in saved:
        exact(answer, expected)
        exact(whole, expected)


if __name__ == "__main__":
    check()
    print("ok")
