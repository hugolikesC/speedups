"""Run the two deterministic workload checks and boundary cases."""

from random import Random

from workload import cases, special


def reference(data):
    values = [b if b < 128 else b - 256 for b in data]
    return len(data), sum(values), sum(i * v for i, v in enumerate(values, 1))


def verify(engine, data, scan, saved):
    expected = reference(data)
    assert scan(data) == expected
    answer = engine.apply(data)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == expected
    saved.append((answer, expected))
    return expected


def check(seed):
    key = "signed-row-totals"
    workload = cases(seed)
    assert list(workload) == [key]
    scan, merge, docs = workload[key]
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    size = sum(map(len, docs))
    assert 1_000_000 <= size <= 8_000_000
    assert docs == cases(seed)[key][2]
    assert len(docs[0]) != len(docs[2])
    assert sum(x != y for x, y in zip(docs[0], docs[1])) == 1
    assert sum(x != y for x, y in zip(docs[31], docs[32])) > 8192

    main = special(scan, merge)
    other = special(scan, merge)
    saved = []
    rng = Random(seed)
    low, high = b"\x80" * 256, b"\x7f" * 256
    row = bytes(range(256))
    base = low + high + row + low
    toys = [
        b"", b"\x80\xff\x00\x7f", b"\xff\x01", b"\x01\xff",
        row, row[:-1], row + b"\x80", low, high, base, base,
        high + base, base, high + low + row + low,
        b"\x01" + base, base[1:], base[:-1] + b"\x00", b"",
    ]
    assert scan(toys[1]) == (4, -2, 378)
    for data in toys:
        expected = verify(other, data, scan, saved)
        for i in range(len(data) + 1):
            assert merge(scan(data[:i]), scan(data[i:])) == expected

    for data in docs:
        expected = verify(main, data, scan, saved)
        i, j = sorted(int(rng.random() * (len(data) + 1)) for _ in range(2))
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        assert merge(merge(a, b), c) == merge(a, merge(b, c)) == expected
        count = int(rng.random() * 1025)
        noise = bytes(int(rng.random() * 256) for _ in range(count))
        verify(other, noise, scan, saved)

    del main, other
    assert all(answer == expected for answer, expected in saved)
    print(f"seed {seed} passed, {len(docs)} documents, {size} bytes")


if __name__ == "__main__":
    check(1)
    check(2)
