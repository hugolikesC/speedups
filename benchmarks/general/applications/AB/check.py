"""Run python3 -B check.py in this directory."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    totals = [0, 0, 0, 0]
    for i, value in enumerate(data):
        totals[i % 4] += value
    return (len(data), *totals)


def exact(reply, expected):
    assert type(reply) is tuple and len(reply) == 5
    assert all(type(x) is int and 0 <= x < 2**256 for x in reply)
    assert len(repr(reply)) <= 8192 and reply == expected


def cuts(data, points):
    expected = reference(data)
    exact(scan(data), expected)
    for cut in points:
        exact(merge(scan(data[:cut]), scan(data[cut:])), expected)


def triples(data, points):
    expected = reference(data)
    for i in points:
        for j in points:
            if i <= j:
                a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                exact(merge(merge(a, b), c), expected)
                exact(merge(a, merge(b, c)), expected)


def check_stream(pages):
    forward, backward = special(), special()
    saved = []
    for a, b in zip(pages, reversed(pages)):
        for engine, data in ((forward, a), (backward, b)):
            answer = engine.apply(data)
            expected = reference(data)
            exact(answer, expected)
            exact(scan(data), expected)
            saved.append((answer, expected))
    del engine, forward, backward
    for reply, expected in saved:
        exact(reply, expected)


def edges():
    exact(scan(b""), (0, 0, 0, 0, 0))
    exact(scan(bytes((10, 20, 30, 40, 50))), (5, 60, 20, 30, 40))
    triples(b"", [0])
    triples(bytes(range(19)), range(20))
    cuts(bytes(range(256)), range(257))
    for seed in (1, 2):
        draw = Random(seed).random
        data = bytes(int(draw() * 256) for _ in range(4101))
        boundaries = [0, 1, 2, 3, 4, 2047, 2048, 2049, 4095, 4096, 4101]
        cuts(data, boundaries + [int(draw() * 4102) for _ in range(100)])
        triples(data, boundaries)
        changes = tuple(data[:i] + bytes((255 - data[i],)) + data[i+1:]
                        for i in (0, 1, 2047, 2048, 4096, 4100))
        check_stream((b"", b"\x00", b"\xff", b"\x00\x01", b"xyz", data,
                      bytes(bytearray(data)), *changes, data[:-1], data[:2048],
                      data[:2047], data[:2049], b"!" + data[:-1], b"",
                      b"\xff" * 131072, b"\x00" * 131072, b""))


def generated(seed):
    job = cases(seed)
    assert type(job) is dict and len(job) == 1 and job == cases(seed)
    name, snapshots = next(iter(job.items()))
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
    assert all(type(d) is bytes and 0 <= len(d) <= 131072 for d in snapshots)
    total = sum(map(len, snapshots))
    assert 80000 <= total <= 1600000
    check_stream(snapshots)
    for i, data in enumerate(snapshots):
        cut = (3011 * i + 1) % (len(data) + 1)
        exact(merge(scan(data[:cut]), scan(data[cut:])), scan(data))
    print("Seed", seed, "snapshots", len(snapshots), "bytes", total)
    return name, snapshots


if __name__ == "__main__":
    edges()
    one, two = generated(1), generated(2)
    assert one[0] == two[0] and one[1] != two[1]
    print("Split laws, ordered replies and saved values passed")
