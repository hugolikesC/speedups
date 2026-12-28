"""Check whole journals, arbitrary binary fragments and online updates."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # Read forward and keep the last command for each asset.
    last = {}
    for op, letter in zip(data, data[1:]):
        if op in b"+-" and 65 <= letter <= 90:
            last[letter - 65] = op
    held = sum(2**i for i in last if last[i] == 43)
    seen = sum(2**i for i in last)
    return held, seen, data[:1], data[-1:]


def exact(actual, expected):
    if (type(actual) is not tuple or actual != expected or
            tuple(map(type, actual)) != (int, int, bytes, bytes)):
        raise AssertionError((actual, expected))


def split_check(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i, j in cuts:
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        exact(merge(merge(a, b), c), expected)
        exact(merge(a, merge(b, c)), expected)
        exact(merge(scan(data[:i]), scan(data[i:])), expected)


def edges():
    single = [scan(bytes([i])) for i in range(256)]
    for x in range(256):
        for y in range(256):
            exact(merge(single[x], single[y]), reference(bytes((x, y))))
    for letters in product(b"+-AZ!\x00\xff", repeat=3):
        split_check(bytes(letters), [(1, 2), (0, 2), (2, 3)])
    journal = b"01 0820 +A\n01 0915 +B\n01 0940 -A\n"
    exact(scan(journal), (2, 3, b"0", b"\n"))
    split_check(journal, [(i, j) for i in range(len(journal) + 1)
                          for j in range(i, len(journal) + 1)])
    desk = special()
    for data in (b"", b"+", b"+A", b"+A-", b"+A-A", b"+A-A+Z", b"+A",
                 b"+B", b"+B", b"", b"\xff+\x00Z", b"+Z\x00Z", b"++Z-A+Z",
                 b"-B" * 65536, b"+A" + b"A" * 400, b""):
        exact(desk.apply(data), reference(data))


def check_seed(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
    name, snapshots = next(iter(batch.items()))
    assert type(name) is str and name.isascii() and 0 < len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(v) is bytes and len(v) <= 131072 for v in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    first, second = special(), special()
    saved = []
    changes = 0
    previous = b""
    random = Random(seed).random
    for data, other in zip(snapshots, reversed(snapshots)):
        changes += not data.startswith(previous)
        previous = data
        for desk, raw in ((first, data), (second, other)):
            answer, expected = desk.apply(raw), reference(raw)
            exact(answer, expected)
            saved.append((answer, expected))
        n = len(data)
        cuts = [(0, n), (1, n - 1)]
        for _ in range(10):
            cuts.append(sorted((int(random() * n), int(random() * n))))
        split_check(data, cuts)
    for n in (0, 1, 2, 13, 67, 997):
        raw = bytes(int(random() * 256) for _ in range(n))
        split_check(raw, [(i, (n + i) // 2) for i in range(0, n + 1, 1 + n // 50)])
        exact(first.apply(raw), reference(raw))
    del first, second
    for answer, expected in saved:
        exact(answer, expected)
    assert batch == cases(seed)
    print("seed", seed, "snapshots", len(snapshots), "bytes", total,
          "non-append changes", changes)
    return name, snapshots


def main():
    edges()
    name, values = check_seed(1)
    other, more = check_seed(2)
    assert name == other and values != more
    print("All checks passed")


if __name__ == "__main__":
    main()
