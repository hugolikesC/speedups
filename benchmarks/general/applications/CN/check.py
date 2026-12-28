"""Compare the dashboard and concatenation law with literal signed prefixes."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    net = low = high = low_at = high_at = 0
    for step, count in enumerate(data, 1):
        net += count if step % 2 else -count
        if net < low:
            low, low_at = net, step
        if net > high:
            high, high_at = net, step
    return len(data), sum(data[::2]), sum(data[1::2]), low, low_at, high, high_at


def exact(got, expected):
    assert type(got) is tuple and len(got) == 7
    assert all(type(n) is int and n.bit_length() <= 256 for n in got)
    assert got == expected and len(repr(got)) <= 8192


def splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        left = scan(data[:i])
        exact(merge(left, scan(data[i:])), expected)
        j = (len(data) + i) // 2
        mid, right = scan(data[i:j]), scan(data[j:])
        exact(merge(merge(left, mid), right), expected)
        exact(merge(left, merge(mid, right)), expected)


def streams(one, two):
    a, b = special(), special()
    saved = []
    for i in range(max(len(one), len(two))):
        for client, snapshots in ((a, one), (b, two)):
            if i < len(snapshots):
                data = snapshots[i]
                expected = reference(data)
                exact(scan(data), expected)
                got = client.apply(data)
                exact(got, expected)
                saved.append((got, expected))
    del client, a, b
    for got, expected in saved:
        exact(got, expected)


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    name, = data
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    snapshots = data[name]
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(x) is bytes and len(x) <= 131072 for x in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    print("Seed", seed, len(snapshots), "snapshots", total, "bytes")
    return name, snapshots


def main():
    name, one = generated(1)
    other, two = generated(2)
    assert name == other and one != two
    streams(one, two[::-1])
    for data in (one[0], two[-1]):
        splits(data, (0, 1, 2, 119, 120, 719, 720, 721, len(data) - 1, len(data)))

    exact(scan(bytes((2, 1, 3, 5))), (4, 5, 6, -1, 4, 4, 3))
    exact(scan(bytes((3, 0, 0, 3, 3, 3))), (6, 6, 6, 0, 0, 3, 1))
    for length in range(6):
        for sample in product((0, 1, 255), repeat=length):
            splits(bytes(sample), range(length + 1))
    for seed in (1, 2):
        draw = Random(seed).random
        raw = bytes(int(256 * draw()) for _ in range(3601))
        splits(raw[:257], range(258))
        repeated = bytes(820) + raw
        edited = repeated[:900] + b"\xff" + repeated[901:]
        samples = (b"", raw[:1], raw[:2], raw[:719], raw[:720], raw[:721],
                   raw, raw, raw[2:], raw[3:], repeated, edited, edited[26:],
                   raw[:997] + b"\0" + raw[997:], b"", b"\xff", b"\0")
        streams(samples, samples[::-1])
    streams((bytes(range(256)) * 512, b""), (bytes(131072), b""))
    print("All platform flow checks passed.")


if __name__ == "__main__":
    main()
