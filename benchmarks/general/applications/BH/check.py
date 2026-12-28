"""Independent adjacent-pair oracle and split, merge and online checks."""

from random import Random

from workload import cases, merge, scan, special


def oracle(data):
    counts = [0] * 128
    distance = [0] * 128
    for a, b in zip(data, data[1:]):
        if a & 128 and not b & 128:
            counts[a & 127] += 1
            distance[a & 127] += b
    rows = tuple((k, counts[k], distance[k]) for k in range(128) if counts[k])
    if not data:
        return None, None, ()
    return data[0], data[-1], rows


def exact(answer, expected):
    assert answer == expected and type(answer) is tuple
    assert len(repr(answer)) <= 8192
    a, b, rows = answer
    assert a is None or type(a) is int
    assert b is None or type(b) is int
    assert type(rows) is tuple
    for row in rows:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int and 0 <= x < 1 << 256 for x in row)


def splits(data, points):
    expected = oracle(data)
    exact(scan(data), expected)
    for p in points:
        q = (p + len(data)) // 2
        x, y, z = scan(data[:p]), scan(data[p:q]), scan(data[q:])
        exact(merge(x, scan(data[p:])), expected)
        exact(merge(merge(x, y), z), expected)
        exact(merge(x, merge(y, z)), expected)


def online(windows):
    left, right = special(), special()
    saved = []
    for front, back in zip(windows, reversed(windows)):
        for engine, data in ((left, front), (right, back)):
            answer = engine.apply(data)
            expected = oracle(data)
            exact(answer, expected)
            saved.append((answer, expected))
    del left, right, engine
    for answer, expected in saved:
        exact(answer, expected)


def edges():
    demo = bytes((5, 130, 10, 131, 9, 130, 7, 133))
    exact(scan(demo), (5, 133, ((2, 2, 17), (3, 1, 9))))
    tiny = (b"", b"\x00", b"\xff", demo, b"\xff\x80\x7f\x00\x80\x00", b"")
    for data in tiny:
        splits(data, range(len(data) + 1))

    # All slots, unaligned cuts at both ends and insertions inside a window.
    frames = bytes(x for k in range(128) for x in (128 + k, 127 - k))
    splits(frames, range(257))
    # The 32-byte anchor appears in a different context.
    suffix = frames[-32:]
    first = b"\x80\x05" * 24 + suffix
    collision = b"\x81\x10" * 16 + suffix + b"\xff\x03"
    online(tiny + (frames[:190], frames[7:223], frames[12:255],
                   frames[13:], frames[13:], frames[45:], first, collision,
                   frames * 512, b"", b"\x80\x7f" * 65536))


def main():
    edges()
    previous = None
    for seed in (1, 2):
        suite = cases(seed)
        assert type(suite) is dict and len(suite) == 1 and suite == cases(seed)
        ((name, windows),) = suite.items()
        assert type(name) is str and 0 < len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(windows) is tuple and 4 <= len(windows) <= 64
        assert all(type(data) is bytes and len(data) <= 131072 for data in windows)
        size = sum(map(len, windows))
        assert 80000 <= size <= 1600000 and b"" in windows
        if previous:
            assert name == previous[0] and windows != previous[1]
        previous = name, windows
        online(windows)
        for data in windows:
            exact(scan(data), oracle(data))
        rng = Random(seed)
        for n in (33, 89, 129):
            binary = bytes(int(rng.random() * 256) for _ in range(n))
            splits(binary, range(n + 1))
            online((binary, binary[1:] + b"\xff", binary[4:], b"", binary))
        splits(windows[-1], (0, 1, 16, 31, 32, 103, 1025, 4095, 4799, 4800))
        print(seed, len(windows), "snapshots", size, "bytes")
    print("All checks passed")


if __name__ == "__main__":
    main()
