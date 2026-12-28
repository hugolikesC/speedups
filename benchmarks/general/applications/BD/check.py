"""Independent order accounting, split checks and snapshot replay."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    groups = [0] * 8
    first = None
    count = units = totes = mask = 0
    for code in data:
        if code:
            if count % 12 == 0:
                totes += 1
            if code <= 3:
                mask |= 1 << (code - 1)
            count += 1
            units += 1
        else:
            if first is None:
                first = (count, mask)
            if count:
                groups[mask] += 1
            count = mask = 0
    if count:
        groups[mask] += 1
    last = (count, mask)
    return first is not None, first or last, last, units, totes, tuple(groups)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert actual == expected


def cuts(data, positions):
    wanted = reference(data)
    exact(scan(data), wanted)
    for p in positions:
        left = scan(data[:p])
        right = scan(data[p:])
        exact(merge(left, right), wanted)
        q = (len(data) + p) // 2
        middle, end = scan(data[p:q]), scan(data[q:])
        exact(merge(left, merge(middle, end)), wanted)
        exact(merge(merge(left, middle), end), wanted)


def replay(snapshots):
    engines = special(), special()
    saved = []
    for a, b in zip(snapshots, reversed(snapshots)):
        for engine, data in zip(engines, (a, b)):
            wanted = reference(data)
            answer = engine.apply(data)
            exact(answer, wanted)
            exact(scan(data), wanted)
            assert len(repr(answer)) <= 8192
            saved.append((answer, wanted))
    del engines, engine
    for answer, wanted in saved:
        exact(answer, wanted)


def main():
    edges = (b"", b"\0", b"\0\0", b"\xff", b"\1\1\2", b"\1\1\0\1\1",
             b"\0\2\0\0\3\0", b"\4" * 12, b"\1" * 13, b"\2" * 24 + b"\3",
             b"\xff\0\x80\n\0\2\3\1\0", bytes(range(256)) * 2)
    for data in edges:
        cuts(data, range(len(data) + 1))
    large = b"\1" * 131072
    cuts(large, (0, 1, 11, 12, 13, 65535, 65536, 131071, 131072))
    replay(edges + (large, b"", b"\1\0" * 65536, b"\0", b"\0"))

    previous = None
    for seed in (1, 2):
        rng = Random(seed)
        binary = bytes(int(rng.random() * 256) for _ in range(4097))
        cuts(binary, (int(rng.random() * 4098) for _ in range(64)))
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        (label, snapshots), = jobs.items()
        assert type(label) is str and 1 <= len(label) <= 60 and label.isascii()
        assert all(c.isalnum() or c in " -" for c in label)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(data) is bytes and len(data) <= 131072 for data in snapshots)
        size = sum(map(len, snapshots))
        assert 80000 <= size <= 1600000 and b"" in snapshots
        if previous is not None:
            assert label == previous[0] and snapshots != previous[1]
        previous = label, snapshots
        replay(snapshots)
        cuts(snapshots[1], (int(rng.random() * (len(snapshots[1]) + 1))
                            for _ in range(32)))
        print(seed, len(snapshots), "snapshots,", size, "bytes")
    print("Exact replies, retained results and merge checks passed.")


if __name__ == "__main__":
    main()
