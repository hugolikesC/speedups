"""Standalone differential and composition checks."""

import random
from itertools import chain, product

from workload import cases, special


def naive(data):
    state = 0
    counts = [0, 0, 0, 0]
    for byte in data:
        if byte == 34:
            state ^= 1
        elif byte == 44:
            counts[2 * state] += 1
        elif byte == 10:
            counts[2 * state + 1] += 1
    return (state, *counts)


def toys(scan, merge):
    engine = special(scan, merge)
    assert scan(b'a,"b,c\nd",e\n') == (0, 2, 1, 1, 1)
    assert merge(scan(b'"'), scan(b',')) != merge(scan(b','), scan(b'"'))
    for size in range(6):
        for symbols in product(b'",\n\x00', repeat=size):
            data = bytes(symbols)
            expected = naive(data)
            assert scan(data) == engine.apply(data) == expected
            for i in range(size + 1):
                assert merge(scan(data[:i]), scan(data[i:])) == expected


def edges(rng):
    yield bytes(range(256))
    yield b'\xff\\",\r\n""\x00,'
    for n in (1023, 1024, 1025, 2047, 2048, 2049):
        yield b"x" * (n - 1) + b'",\n'
        yield b'"' * n + b",\n"
        yield (b',"",",' * 400)[:n]
    row = b"," * 1023 + b"\n"
    yield row * 6
    yield b'"' + row[1:] + row * 5
    yield row * 6
    yield b""
    yield b'"' + row * 6
    for _ in range(12):
        size = int(rng.random() * 10000)
        yield bytes(int(rng.random() * 256) for _ in range(size))


def verify(seed):
    workload = cases(seed)
    assert list(workload) == ["quote-toggle"]
    scan, merge, docs = workload["quote-toggle"]
    assert docs == cases(seed)["quote-toggle"][2]
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1000000 <= sum(map(len, docs)) <= 8000000
    assert len(set(map(len, docs))) > 1
    if seed == 1:
        toys(scan, merge)

    rng = random.Random(seed)
    first = special(scan, merge)
    second = special(scan, merge)
    saved = []
    for data in chain(edges(rng), docs):
        expected = naive(data)
        answer = first.apply(data)
        assert answer == scan(data) == expected
        saved.append((answer, expected))

        i, j = sorted(int(rng.random() * (len(data) + 1)) for _ in range(2))
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        assert merge(merge(a, b), c) == merge(a, merge(b, c)) == expected
        assert second.apply(data[i:j]) == b
    return saved


if __name__ == "__main__":
    for test_seed in (1, 2):
        history = verify(test_seed)
        assert all(answer == expected for answer, expected in history)
    print("All quote-toggle checks passed.")
