"""Standalone differential and replay checks for terrain-tiles."""

from random import Random

from workload import cases, special


def _reference(data):
    counts = [0] * 32
    for pixel in data:
        counts[pixel // 8] += 1
    return tuple(counts)


def _toys(rng):
    a = b"\x00" * 1024
    b = b"\xff" * 1024
    c = bytes(range(256)) * 4
    mixed = a * 4 + b * 2 + c
    yield from (
        b"", b"\x07", b"\x08", bytes(range(256)), a[:-1], a, a + b"x",
        mixed, c + b + a * 4 + b, a * 2 + b * 4 + c, b * 4 + c,
        b * 4 + c + a, b * 4 + c + a + b"x", b * 4 + c + a + b"y",
        mixed, mixed.translate(bytes(i ^ 7 for i in range(256))),
        mixed[1:] + mixed[:1], mixed[::-1], c * 8, b"", b"",
    )
    for _ in range(24):
        size = int(rng.random() * 6145)
        yield bytes(int(rng.random() * 256) for _ in range(size))


def _check(seed):
    case = cases(seed)
    assert list(case) == ["terrain-tiles"]
    scan, merge, docs = case["terrain-tiles"]
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1_000_000 <= sum(map(len, docs)) <= 8_000_000
    assert len(set(map(len, docs))) > 1
    assert docs == cases(seed)["terrain-tiles"][2]

    ramp = bytes(range(256))
    for cut in range(len(ramp) + 1):
        assert merge(scan(ramp[:cut]), scan(ramp[cut:])) == (8,) * 32

    rng = Random(seed)
    stream = list(_toys(rng)) + docs
    expected = [_reference(data) for data in stream]
    forward = special(scan, merge)
    backward = special(scan, merge)
    saved = []
    for i, data in enumerate(stream):
        want = expected[i]
        x, y = sorted(int(rng.random() * (len(data) + 1)) for _ in range(2))
        a, b, c = scan(data[:x]), scan(data[x:y]), scan(data[y:])
        assert merge(merge(a, b), c) == merge(a, merge(b, c)) == want
        result = forward.apply(data)
        assert scan(data) == result == want
        assert type(result) is tuple and all(type(n) is int for n in result)
        saved.append((result, want))

        j = len(stream) - 1 - i
        other = backward.apply(stream[j])
        assert other == expected[j]
        saved.append((other, expected[j]))
    del forward, backward
    assert all(answer == want for answer, want in saved)


if __name__ == "__main__":
    _check(1)
    _check(2)
    print("terrain-tiles checks passed")
