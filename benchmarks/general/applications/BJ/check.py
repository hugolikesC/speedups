"""Check raw decoding, concatenation, stream updates and result stability."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    views = []
    for offset in (0, 1):
        order = bytearray()
        latest = [None] * 256
        for i in range(offset, len(data) - 1, 2):
            slot = data[i]
            if latest[slot] is None:
                order.append(slot)
            latest[slot] = data[i + 1]
        views.append((bytes(order), bytes(latest[slot] for slot in order)))
    return (views[0], views[1], len(data) % 2,
            data[0] if data else None, data[-1] if data else None)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert actual == expected


def split_checks(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        assert 0 <= i <= len(data)
        left, right = scan(data[:i]), scan(data[i:])
        exact(merge(left, right), expected)
        j = i + (len(data) - i) // 2
        mid, end = scan(data[i:j]), scan(data[j:])
        exact(merge(merge(left, mid), end), expected)
        exact(merge(left, merge(mid, end)), expected)


def generated(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
    name, = batch
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    snapshots = batch[name]
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    runner = special()
    saved = []
    active = set()
    extensions = 0
    previous = b""
    for i, data in enumerate(snapshots):
        expected = reference(data)
        result = runner.apply(data)
        exact(result, expected)
        exact(scan(data), expected)
        assert len(repr(result)) <= 8192
        saved.append((result, expected))
        active.add(frozenset(k for k, v in zip(*expected[0]) if v))
        if i and len(data) > len(previous) and data.startswith(previous):
            extensions += 1
        previous = data
        if i % 9 == 0:
            n = len(data)
            split_checks(data, (0, 1, 3, n // 2, n - 1, n))
    assert len(active) > 1
    exact(runner.apply(b""), reference(b""))
    for answer, expected in saved:
        exact(answer, expected)
    print(seed, len(snapshots), "snapshots,", total, "bytes,", extensions,
          "strict extensions,", len(active), "distinct active sets")
    return name, snapshots


def edges():
    example = bytes((8, 2, 3, 5, 8, 0, 8, 4))
    exact(scan(example)[0], (bytes((8, 3)), bytes((4, 5))))
    for n in range(5):
        for row in product((0, 1, 255), repeat=n):
            split_checks(bytes(row), range(n + 1))

    left, right = special(), special()
    assert left is not right
    for seed in (1, 2):
        draw = Random(seed).random
        raw = bytes(int(draw() * 256) for _ in range(1031))
        split_checks(raw, range(len(raw) + 1))
        # One stream grows through both alignments while another shrinks.
        saved = []
        for i in range(70):
            a, b = raw[:i], raw[70 - i:]
            saved.extend(((left.apply(a), reference(a)), (right.apply(b), reference(b))))
        changed = bytes([raw[0] ^ 1]) + raw[1:]
        for data in (raw, raw, changed, changed[:-1], b"", b"\x00", b"\x00\xff", raw):
            exact(left.apply(data), reference(data))
        for result, expected in saved:
            exact(result, expected)

    all_slots = bytes(v for i in range(256) for v in (i, 255 - i))
    large = all_slots * 256
    assert len(large) == 131072
    split_checks(large, (1, 65535, 65536, 65537, 131071))
    for data in (large[:-1], large, large, b"", large[1:]):
        result = right.apply(data)
        exact(result, reference(data))
        assert len(repr(result)) <= 8192


def main():
    name, first = generated(1)
    other, second = generated(2)
    assert name == other and first != second
    edges()
    print("All checks passed.")


if __name__ == "__main__":
    main()
