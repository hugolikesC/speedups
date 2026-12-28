"""Offline checks for the shelf replenishment summary."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    if not data:
        return (0, -1, -1, 0, 0, 0, 0)
    totals = []
    for phase in (0, 1):
        count = units = 0
        for i in range(phase, len(data) - 1, 2):
            missing = data[i + 1] - data[i]
            if missing > 0:
                count += 1
                units += missing
        totals.extend((count, units))
    return (len(data) % 2, data[0], data[-1], *totals)


def exact(actual, expected):
    assert type(actual) is tuple and actual == expected
    assert all(type(n) is int and n.bit_length() <= 256 for n in actual)
    assert len(repr(actual)) <= 8192


def splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for cut in cuts:
        left, right = scan(data[:cut]), scan(data[cut:])
        exact(merge(left, right), expected)
        exact(merge(right, left), reference(data[cut:] + data[:cut]))


def replay(stream):
    a, b = special(), special()
    saved = []
    for x, y in zip(stream, reversed(stream)):
        for engine, data in ((a, x), (b, y)):
            expected = reference(data)
            answer = engine.apply(data)
            exact(answer, expected)
            exact(scan(data), expected)
            saved.append((answer, expected))
    del a, b
    for answer, expected in saved:
        exact(answer, expected)


def edge_checks():
    for data in (b"", b"\xff", b"\0\xff", b"\xff\0\xff", b"\0\x01\xff\xfe\x03\x03\0"):
        expected = reference(data)
        for i in range(len(data) + 1):
            for j in range(i, len(data) + 1):
                a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                exact(merge(merge(a, b), c), expected)
                exact(merge(a, merge(b, c)), expected)
    splits(bytes(range(256)), range(257))

    # Every possible (stock, target) combination, at each byte alignment.
    pairs = bytes(v for a in range(256) for b in range(256) for v in (a, b))
    exact(scan(pairs), (0, 0, 255, 32640, 2796160, *reference(pairs)[5:]))
    replay((b"", pairs, pairs[1:], pairs[:-1], b"", b"\xff", b"\x00"))

    page = bytearray(b"\x06\x08" * 1537)
    revisions = [bytes(page)]
    for offset in (1024, 1023, 1025, 2048, 0, 3073):
        page[offset] ^= 255
        revisions.extend((bytes(page), bytes(page)))
    replay(revisions + [bytes(page[:1024]), bytes(page[:1025]), b""])


def main():
    edge_checks()
    old = None
    for seed in (1, 2):
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        name, = job
        assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        docs = job[name]
        assert type(docs) is tuple and 4 <= len(docs) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in docs)
        assert 80000 <= sum(map(len, docs)) <= 1600000
        assert len(set(docs)) > 1
        assert all(docs[i] == docs[i - 1] for i in range(1, len(docs)) if i % 4)
        if old:
            assert old[0] == name and old[1] != docs
        old = name, docs
        replay(docs)
        rng = Random(seed)
        random_data = []
        for n in (1, 2, 15, 33, 257, 1023, 1024, 1025, 2053, 4096):
            data = bytes(int(rng.random() * 256) for _ in range(n))
            random_data.append(data)
            cuts = (0, 1, n // 2, n - 1, n, int(rng.random() * n))
            splits(data, cuts)
        replay(random_data)
        for i, data in enumerate(docs):
            cut = int(rng.random() * len(data))
            exact(merge(scan(data[:cut]), scan(data[cut:])), reference(data))
            if i == 0:
                print(name, "seed", seed, "polls", len(docs), "bytes", sum(map(len, docs)))
    print("Shelf summary checks passed.")


if __name__ == "__main__":
    main()
