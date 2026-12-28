"""Differential tests for complete manifests, partial rows and arbitrary bytes."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # A final piece without a newline is still in progress.
    complete = data.split(b"\n")[:-1]
    held = [i for i, line in enumerate(complete, 1) if line.endswith(b"|HOLD")]
    return (len(complete), len(held), held[0] if held else 0,
            held[-1] if held else 0, data[:5], data[-5:])


def exact(answer, expected):
    assert type(answer) is tuple and answer == expected, (answer, expected)
    assert tuple(map(type, answer)) == (int, int, int, int, bytes, bytes)
    assert len(repr(answer)) <= 8192


def check_splits(data, cuts, expected):
    for i in cuts:
        left, right = scan(data[:i]), scan(data[i:])
        exact(merge(left, right), expected)


def small(data, reader):
    expected = reference(data)
    exact(reader.apply(data), expected)
    exact(scan(data), expected)
    check_splits(data, range(len(data) + 1), expected)
    for i in range(len(data) + 1):
        a = scan(data[:i])
        for j in range(i, len(data) + 1):
            b, c = scan(data[i:j]), scan(data[j:])
            exact(merge(a, merge(b, c)), expected)
            exact(merge(merge(a, b), c), expected)


def fold(data, rng):
    leaves = [scan(b"")]
    i = 0
    while i < len(data):
        j = i + 1 + rng.getrandbits(6)
        leaves.append(scan(data[i:j]))
        i = j
    while len(leaves) > 1:
        joined = [merge(a, b) for a, b in zip(leaves[::2], leaves[1::2])]
        if len(leaves) % 2:
            joined.append(leaves[-1])
        leaves = joined
    return leaves[0]


def check_waves(snapshots):
    seen, pending = set(), {}
    for data in snapshots:
        assert data.endswith(b"\n")
        current = {}
        carried = {}
        for line in data.split(b"\n")[:-1]:
            parcel, route, door, weight, status = line.split(b"|")
            assert parcel not in current
            assert status in (b"LOAD", b"WAIT", b"HOLD")
            current[parcel] = route, door, weight
            if status != b"LOAD":
                carried[parcel] = current[parcel]
        assert len(current) - len(pending) in range(800, 900)
        assert seen.intersection(current) == pending.keys()
        assert all(current[p] == detail for p, detail in pending.items())
        seen.update(current)
        pending = carried


def main():
    reader, other = special(), special()
    assert reader is not other
    examples = (b"", b"\n", b"|HOLD", b"|HOLD\n", b"\n\n", b"abc|HOLD\r\n",
                b"|HOLD\n|HOLD\n|HOLD\n", b"X|HOLD\nY|WAIT\nZ|HOLD",
                b"\xff|HO\x00LD\n\t|HOLD\n\n|HOLD\x80\n", b"|HOLD|HOLD\n")
    for data in examples:
        small(data, reader)

    saved = []
    previous = None
    for seed in (1, 2):
        rng = Random(seed)
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        name, = batch
        assert type(name) is str and name.isascii() and 0 < len(name) <= 60
        assert all(ch.isalnum() or ch in " -" for ch in name)
        snapshots = batch[name]
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(data) is bytes and len(data) <= 131072 for data in snapshots)
        total = sum(map(len, snapshots))
        assert 80000 <= total <= 1600000
        if previous is not None:
            assert name in previous and snapshots != previous[name]
        previous = batch
        check_waves(snapshots)
        print("Seed", seed, "snapshots", len(snapshots), "total bytes", total)
        for data in snapshots:
            expected = reference(data)
            answer = reader.apply(data)
            exact(answer, expected)
            exact(scan(data), expected)
            exact(fold(data, rng), expected)
            saved.append((answer, expected))
            cuts = [0, 1, 4, 5, 6, 63, 64, 65, len(data) - 1, len(data)]
            cuts.extend(rng.randrange(len(data) + 1) for _ in range(24))
            start = data.find(b"|HOLD\n")
            while start >= 0:
                cuts.extend(range(start, start + 7))
                start = data.find(b"|HOLD\n", start + 6)
            check_splits(data, cuts, expected)
            exact(other.apply(data[::-1]), reference(data[::-1]))

        for _ in range(36):
            parts = [bytes(rng.getrandbits(8) for _ in range(rng.randrange(64)))
                     for _ in range(4)]
            data = b"|HOLD\n".join(parts) + b"|HOL"
            expected = reference(data)
            exact(scan(data), expected)
            exact(reader.apply(data), expected)
            exact(fold(data, rng), expected)
            check_splits(data, range(len(data) + 1), expected)
        for data in reversed(snapshots):
            exact(other.apply(data), reference(data))

    for answer, expected in saved:
        exact(answer, expected)
    print("All snapshots, binary splits, merge orders and saved replies matched.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
