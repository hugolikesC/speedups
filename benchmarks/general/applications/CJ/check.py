"""Check arbitrary byte boundaries and successive complete snapshots."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # Traverse backwards. Each standard ticket owes one move per later priority.
    standard = priority = moves = 0
    for i in range(len(data) - 3, -1, -1):
        marker = data[i:i+3]
        if marker == b"|P\n":
            priority += 1
        elif marker == b"|S\n":
            standard += 1
            moves += priority
    return standard, priority, moves, data[:2], data[-2:]


def exact(got, expected):
    assert type(got) is tuple and len(got) == 5 and got == expected
    assert all(type(x) is int and x.bit_length() <= 256 for x in got[:3])
    assert type(got[3]) is type(got[4]) is bytes
    assert len(repr(got)) <= 8192


def cuts(data, want, positions):
    for i in positions:
        exact(merge(scan(data[:i]), scan(data[i:])), want)


def samples():
    yield from (b"", b"|", b"S\n", b"|P", b"|S\n", b"|P\n|S\n|P\n",
                b"|S\n|S\n|H\n|P\n|P\n", b"|P\n" + b"x"*14 + b"|S\n",
                b"x"*17 + b"+P\n", b"\xff\x00|S\n|P\n\xfe", bytes(range(256)))
    for n in range(7):
        for symbols in product(b"|PS\n", repeat=n):
            yield bytes(symbols)


def main():
    audit, other = special(), special()
    saved = []
    prior = None
    for seed in (1, 2):
        draw = Random(seed).random
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, snapshots = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
        assert all(c.isalnum() or c in " -" for c in label)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        total = sum(map(len, snapshots))
        assert 80000 <= total <= 1600000
        if prior is not None:
            assert prior[0] == label and prior[1] != snapshots
        prior = label, snapshots
        print("Seed", seed, len(snapshots), "snapshots", total, "bytes")
        for data in snapshots:
            assert type(data) is bytes and len(data) <= 131072 and len(data) % 20 == 0
            assert data[19::20] == b"\n" * (len(data) // 20)
            want = reference(data)
            summary = scan(data)
            reply = audit.apply(data)
            exact(summary, want)
            exact(reply, want)
            exact(audit.apply(data), want)
            saved.append((reply, want))
            i = int(draw() * (len(data) + 1))
            cuts(data, want, (0, 1, 18, 19, 20, i, len(data)-1, len(data)))
            exact(other.apply(data[:i]), reference(data[:i]))
        for _ in range(36):
            noise = bytes(int(draw() * 256) for _ in range(int(draw() * 128)))
            i = len(noise) // 2
            data = noise[:i] + b"|S\n\x00|P\n" + noise[i:]
            want = reference(data)
            exact(audit.apply(data), want)
            exact(scan(data), want)
            cuts(data, want, range(len(data)+1))

    for data in samples():
        want = reference(data)
        exact(scan(data), want)
        exact(other.apply(data), want)
        cuts(data, want, range(len(data)+1))
        if len(data) <= 24:
            for i in range(len(data)+1):
                for j in range(i, len(data)+1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    exact(merge(merge(a, b), c), want)
                    exact(merge(a, merge(b, c)), want)
    # Identical status columns need fresh edges after another ticket moves first.
    for data in (b"a"*17 + b"|S\n", b"b"*17 + b"|S\n", b"", b""):
        exact(audit.apply(data), reference(data))
    for reply, want in saved:
        exact(reply, want)
    print("Snapshot, binary split, associativity and retained reply checks passed")


if __name__ == "__main__":
    main()
