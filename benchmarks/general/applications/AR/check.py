"""Independent checks for complete snapshots, arbitrary cuts and old replies."""

from itertools import product

from workload import cases, merge, scan, special


def reference(data):
    n = len(data)
    head = tail = total = 0
    first = -1
    while head < min(n, 6) and data[head] == 46:
        head += 1
    while tail < min(n, 6) and data[n - 1 - tail] == 46:
        tail += 1
    for i in range(n - 6):
        if data[i:i + 7] == b".......":
            if first == -1:
                first = i
            total += 1
    return n, head, tail, total, first


def exact(got, expected):
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == expected, (got, expected)


def cuts(data):
    expected = reference(data)
    exact(scan(data), expected)
    for i in range(len(data) + 1):
        a, b = scan(data[:i]), scan(data[i:])
        exact(merge(a, b), expected)
        j = i + (len(data) - i) // 2
        middle, end = scan(data[i:j]), scan(data[j:])
        exact(merge(merge(a, middle), end), expected)
        exact(merge(a, merge(middle, end)), expected)


def edge_checks():
    for size in range(10):
        for seq in product((46, 255), repeat=size):
            cuts(bytes(seq))
    for data in (bytes(range(256)), b"....\n....", b"." * 33,
                 b"\x00.......B.........H.......\xff", b"..\r\n.......\n..."):
        cuts(data)
    poller = special()
    for data in (b"", b".....", b".......", b"." * 131072, b"\x00" * 131072,
                 b".....\xff.......\x00......", b".......", b""):
        exact(poller.apply(data), reference(data))


def main():
    edge_checks()
    primary, secondary = special(), special()
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        (name, snapshots), = jobs.items()
        assert type(name) is str and name.isascii() and 0 < len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(x) is bytes and len(x) <= 131072 for x in snapshots)
        size = sum(map(len, snapshots))
        assert 80000 <= size <= 1600000
        if seed == 1:
            label, first_batch = name, snapshots
        else:
            assert name == label and snapshots != first_batch
        repeats = sum(a == b for a, b in zip(snapshots, snapshots[1:]))
        assert len(snapshots) // 2 < repeats < len(snapshots) - 1
        for i, data in enumerate(snapshots):
            expected = reference(data)
            exact(scan(data), expected)
            answer = primary.apply(data)
            exact(answer, expected)
            saved.append((answer, expected))
            # Feed chunks of varying lengths, including cuts inside a vehicle.
            summary = scan(b"")
            step = 127 + i
            for pos in range(0, len(data), step):
                summary = merge(summary, scan(data[pos:pos + step]))
            exact(summary, expected)
            alternate = snapshots[-1-i]
            exact(secondary.apply(alternate), reference(alternate))
        print(seed, len(snapshots), "snapshots,", size, "bytes,", repeats, "repeats")
    del primary, secondary
    for answer, expected in saved:
        exact(answer, expected)
    print("Full replies, splits, associative merges and saved replies passed.")


if __name__ == "__main__":
    main()
