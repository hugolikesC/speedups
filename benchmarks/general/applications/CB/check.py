"""Independent record decoding, split tests and online replay checks."""

from random import Random

from workload import _status, cases, merge, scan, special


def reference(data):
    views = []
    for phase in range(4):
        padded = bytes(phase) + data
        counts = [0] * 4
        missing = [0] * 4
        for end in range(4, len(padded) + 1, 4):
            priority, units = divmod(padded[end - 1], 64)
            counts[priority] += 1
            missing[priority] += units
        views.append(tuple(zip(counts, missing)))
    return len(data) % 4, tuple(views)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert type(expected) is int and actual == expected
        assert actual.bit_length() <= 256


def check_splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        exact(merge(scan(data[:i]), scan(data[i:])), expected)


def boundaries():
    assert [_status(12, n) for n in (12, 7, 6, 4, 3, 1, 0)] == [
        0, 5, 70, 72, 137, 139, 204
    ]
    example = b"\x00\x00\x2a\x00\x00\x00\x2b\xc8"
    assert scan(example)[1][0] == ((1, 0), (0, 0), (0, 0), (1, 8))
    engine = special()
    for data in (b"", b"\xff", b"\x01\x02", example[:3], example,
                 example[4:] + example[:4], example, bytes(range(256)),
                 b"\xff" * 35, bytes(reversed(range(256))), b""):
        check_splits(data, range(len(data) + 1))
        exact(engine.apply(data), reference(data))
    data = b"\xff\x00\x7f\x80" * 32768
    exact(engine.apply(data), reference(data))
    check_splits(data, (1, 65535, 65536, 65537, len(data) - 1))


def main():
    boundaries()
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        (name, snapshots), = jobs.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(ch.isalnum() or ch in " -" for ch in name)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(x) is bytes and len(x) <= 131072 for x in snapshots)
        total = sum(map(len, snapshots))
        assert 80000 <= total <= 1600000
        if previous:
            assert name == previous[0] and snapshots != previous[1]
        previous = name, snapshots

        draw = Random(seed).random
        a, b = special(), special()
        for data, other in zip(snapshots, reversed(snapshots)):
            expected = reference(data)
            exact(scan(data), expected)
            ans = a.apply(data)
            exact(ans, expected)
            exact(b.apply(other), reference(other))
            assert len(repr(ans)) <= 8192
            saved.append((ans, expected))
        exact(a.apply(b""), reference(b""))
        del a, b

        for _ in range(60):
            data = bytes(int(draw() * 256) for _ in range(int(draw() * 300)))
            i, j = sorted(int(draw() * (len(data) + 1)) for _ in range(2))
            x, y, z = scan(data[:i]), scan(data[i:j]), scan(data[j:])
            expected = reference(data)
            exact(merge(merge(x, y), z), expected)
            exact(merge(x, merge(y, z)), expected)
        check_splits(snapshots[-1], (0, 1, 2, 3, 4, 101, 102, 103, 104))
        print(seed, len(snapshots), "snapshots,", total, "bytes")
    for ans, expected in saved:
        exact(ans, expected)
    print("Checks passed.")


if __name__ == "__main__":
    main()
