"""Run with python3 -B check.py."""

from random import Random

from workload import cases, special


def _reference(data):
    # Check every start against its best possible endpoint to the right.
    peak, rise = -1, 0
    for sample in reversed(data):
        if sample > peak:
            peak = sample
        elif peak - sample > rise:
            rise = peak - sample
    return min(data, default=256), peak, rise


def _check(seed):
    rng = Random(seed)
    suite = cases(seed)
    assert list(suite) == ["signal-rise"]
    scan, merge, docs = suite["signal-rise"]
    assert type(docs) is list and len(docs) == 64
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1000000 <= sum(map(len, docs)) <= 8000000
    assert len(set(map(len, docs))) > 1
    assert cases(seed)["signal-rise"][2] == docs

    first, second = special(scan, merge), special(scan, merge)
    saved = []
    toys = [
        b'', b'\xff', b'\x00', b'\xff\x00', b'\x00\xff',
        bytes([255, 9, 240, 0]), bytes([255, 0, 25, 0, 255, 1]),
        bytes([5, 9, 2, 6, 1]), bytes([7, 4, 7, 4, 7]),
    ]
    for data in toys:
        expected = _reference(data)
        brute = max((y - x for i, x in enumerate(data) for y in data[i:]), default=0)
        assert expected[2] == brute
        for i in range(len(data) + 1):
            assert merge(scan(data[:i]), scan(data[i:])) == expected

    signals = toys + [
        bytes(range(256)), bytes(reversed(range(256))),
        b'\x00' * 256, b'\xff' * 257, b'\x75' * 1024,
        b'\xff' * 500 + b'\x09' * 256 + b'\xf0' * 512 + b'\x00' * 500,
        b'\xff' + b'\x01' * 255 + b'\x00' + b'\xfe' * 255,
        b''.join(bytes([v]) * 256 for v in reversed(range(256))),
    ]
    for n in (1, 64, 254, 255, 256, 257, 511, 512, 1025, 4096):
        for _ in range(4):
            data = bytes(int(rng.random() * 256) for _ in range(n))
            signals.extend((data, bytes(sorted(data, reverse=True)), data[::-1]))

    for data in signals + docs + [docs[0], docs[0], b'']:
        expected = _reference(data)
        assert scan(data) == expected
        answer = first.apply(data)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected
        saved.append((answer, expected))

        a, b = sorted(int(rng.random() * (len(data) + 1)) for _ in range(2))
        x, y, z = scan(data[:a]), scan(data[a:b]), scan(data[b:])
        middle = second.apply(data[a:b])
        assert middle == y
        saved.append((middle, y))
        assert merge(merge(x, y), z) == merge(x, merge(y, z)) == expected

    del first, second
    assert all(answer == expected for answer, expected in saved)


if __name__ == "__main__":
    for seed in (1, 2):
        _check(seed)
    print("OK")
