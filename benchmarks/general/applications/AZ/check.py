"""Check the summary against a byte-at-a-time reference and arbitrary splits."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    bins = [[0] * 7 for _ in range(3)]
    for i, value in enumerate(data):
        bins[i % 3][value if value < 6 else 6] += 1
    return len(data) // 3, len(data) % 3, tuple(tuple(row) for row in bins)


def exact(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            exact(a, b)
    else:
        assert type(got) is int and got.bit_length() <= 256 and got == expected


def splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        a, b = scan(data[:i]), scan(data[i:])
        exact(merge(a, b), expected)
    for i, j in zip(cuts, cuts[1:]):
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        exact(merge(merge(a, b), c), expected)
        exact(merge(a, merge(b, c)), expected)


def online(engine, snapshots, saved):
    for data in snapshots:
        expected = reference(data)
        exact(scan(data), expected)
        actual = engine.apply(data)
        exact(actual, expected)
        assert len(repr(actual)) <= 8192
        saved.append((actual, expected))


def main():
    engines = special(), special()
    saved = []
    generated = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        (name, snapshots), = jobs.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in snapshots)
        size = sum(map(len, snapshots))
        assert 80000 <= size <= 1600000 and b"" in snapshots
        generated.append((name, snapshots))
        online(engines[seed - 1], snapshots, saved)
        assert jobs == cases(seed)
        print(seed, len(snapshots), "snapshots", size, "bytes")

        draw = Random(seed).random
        for n in (0, 1, 2, 3, 4, 17, 64, 257):
            mixed = bytes(int(draw() * (256 if i % 5 == 0 else 6)) for i in range(n))
            splits(mixed, list(range(n + 1)))
        data = snapshots[-1]
        cuts = [0, 1, 2, 3, 767, 768, 769, len(data) - 1, len(data)]
        cuts += [int(draw() * len(data)) for _ in range(24)]
        splits(data, sorted(cuts))

    assert generated[0][0] == generated[1][0] and generated[0][1] != generated[1][1]
    splits(bytes(range(256)), list(range(257)))
    # Changes in disjoint blocks and a partial tail, followed by replacement,
    # truncation, growth and an empty catalog. Revisit both live instances.
    for tail in (1, 2):
        original = bytes(range(256)) * 18 + bytes(tail)
        edited = bytearray(original)
        edited[767] = 1
        edited[-1] = 255
        changed = bytes(edited)
        online(engines[0], (original, changed, changed), saved)
        online(engines[1], (b"\x01", b"\x05\x02", b""), saved)
        online(engines[0], (original, bytes(len(original)), changed[:3],
                            bytes(131072), b""), saved)
    for actual, expected in saved:
        exact(actual, expected)
    print("All checks passed.")


if __name__ == "__main__":
    main()
