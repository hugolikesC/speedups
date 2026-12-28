"""Check the byte summary and the online tally against a line-based oracle."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # A complete status has to be the last field before an LF.
    codes = {b"\tOPEN": 0, b"\tDONE": 1, b"\tCALL": 2, b"\tLEFT": 3}
    counts = [0] * 4
    for line in data.split(b"\n")[:-1]:
        i = codes.get(line[-5:])
        if i is not None:
            counts[i] += 1
    return tuple(counts) + (data[:5], data[-5:])


def expect(answer, wanted):
    assert type(answer) is tuple and answer == wanted
    assert tuple(map(type, answer)) == (int, int, int, int, bytes, bytes)
    assert len(repr(answer)) <= 8192


def splits(data, positions):
    wanted = reference(data)
    expect(scan(data), wanted)
    for p in positions:
        left, right = scan(data[:p]), scan(data[p:])
        expect(merge(left, right), wanted)
        expect(merge(merge(left, scan(b"")), right), wanted)


def grouping():
    data = b"a\tOPEN\n\tDONE\n\xff\tCALL\n\tLEFT\n\tLEF"
    wanted = reference(data)
    for i in range(len(data) + 1):
        for j in range(i, len(data) + 1):
            a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
            expect(merge(merge(a, b), c), wanted)
            expect(merge(a, merge(b, c)), wanted)


def online(snapshots):
    first, second = special(), special()
    saved = []
    for data, other in zip(snapshots, reversed(snapshots)):
        for engine, current in ((first, data), (second, other)):
            wanted = reference(current)
            answer = engine.apply(current)
            expect(answer, wanted)
            saved.append((answer, wanted))
    del first, second, engine
    for answer, wanted in saved:
        expect(answer, wanted)


def edges():
    short = (b"", b"\n", b"\xff\x00", b"\tOPEN", b"\tOPEN\n", b"\tOPEN\r\n",
             b"\tOPEN\n\tOPEN\n\tDONE\n", b"\n\tLEFT\n\x80\tCALL\n\tCALL")
    for data in short:
        splits(data, range(len(data) + 1))
    online(short)

    # A thousand bytes give block boundaries at 200 and 800. Cross both
    # boundaries in every possible alignment, then move and edit the block.
    changes = [b"a" * n for n in (511, 512, 513)]
    for part in range(1, 6):
        data = bytearray(b"x" * 1000)
        for edge, tag in ((200, b"\tDONE\n"), (800, b"\tLEFT\n")):
            data[edge - part:edge - part + 6] = tag
        full = bytes(data)
        changes.extend((b"", full, full, b"new\tCALL\n" + full, full[:-200],
                        full[:500] + b"\tOPEN\n" + full[506:]))
    # False match of the 32-byte probe, then a different middle.
    changes.extend((b"", b"x" * 1000, b"x" * 250 + b"\tOPEN\n" + b"x" * 744))
    changes.append((b"\tOPEN\n\x00\xff" * 16384))
    online(tuple(changes))


def main():
    grouping()
    edges()
    previous = None
    for seed in (1, 2):
        rng = Random(seed)
        raw = bytes(int(rng.random() * 256) for _ in range(700))
        data = raw[:300] + b"\tDONE\n\tLEFT\n" + raw[300:]
        splits(data, range(len(data) + 1))
        online((raw, data, raw + data, b"\x00" + raw, b"", data))
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, views = next(iter(jobs.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(views) is tuple and 4 <= len(views) <= 64
        total = sum(map(len, views))
        assert 80000 <= total <= 1600000 and b"" in views
        if previous is not None:
            assert name == previous[0] and views != previous[1]
        previous = name, views
        for view in views:
            n = len(view)
            assert type(view) is bytes and n <= 131072
            positions = (0, n // 5, n // 2, 4 * n // 5, max(0, n - 3), n)
            splits(view, positions)
        online(views)
        print("seed", seed, len(views), "snapshots", total, "bytes")
    print("checks passed")


if __name__ == "__main__":
    main()
