"""Replay and differential checks for byte-inventory."""

from collections import Counter
from random import Random

from workload import cases, merge, scan, special


def naive(data):
    frequencies = Counter(data)
    return tuple(frequencies[i] for i in range(16))


def check_splits():
    for data in (b"", b"\x00\x0f\x10\xff\x00", bytes(range(256)) * 2):
        answer = naive(data)
        assert scan(data) == answer
        for cut in range(len(data) + 1):
            assert merge(scan(data[:cut]), scan(data[cut:])) == answer


def check_stream(documents):
    forward = special(scan, merge)
    backward = special(scan, merge)
    saved = []
    for i, (data, other) in enumerate(zip(documents, reversed(documents))):
        expected = naive(data)
        assert scan(data) == expected
        cut = (i * 7919) % (len(data) + 1)
        assert merge(scan(data[:cut]), scan(data[cut:])) == expected
        for engine, snapshot, answer in ((forward, data, expected),
                                         (backward, other, naive(other))):
            result = engine.apply(snapshot)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == answer, (i, len(snapshot), result, answer)
            saved.append((result, answer))
    del forward, backward, engine
    assert all(result == answer for result, answer in saved)


def adversarial(seed):
    draw = Random(seed).random
    periodic = bytes(range(256)) * 80
    docs = [b"", b"", b"\xff", b"\x00", b"", periodic, periodic[256:],
            periodic + b"\x00", periodic, b"\x00" * 20000, b"\x00" * 20001,
            b"\x00" * 16384, b"\xff" * 16384, b""]
    for size in (255, 256, 257, 4095, 4096, 4097, 8191, 8192, 8193, 32769):
        data = bytearray(int(draw() * 256) for _ in range(size))
        docs.extend([bytes(data), bytes(data)])
        for position in (0, size - 1, 255, 256, 4095, 4096):
            if position < size:
                data[position] = 0 if data[position] else 15
                docs.append(bytes(data))
        data[0], data[-1] = 1, 2
        docs.append(bytes(data))
        data[0], data[-1] = data[-1], data[0]
        docs.append(bytes(data))
        middle = size // 2
        data[middle:middle] = b"\x0f\x10\xff"
        docs.append(bytes(data))
        del data[middle:middle + 3]
        docs.append(bytes(data))
        docs.append(b"\x01" * 4096 + bytes(data))
        docs.append(bytes(data) + b"\x02" * 4096)
    return docs + [b""]


def check_case(seed):
    case = cases(seed)
    assert list(case) == ["byte-inventory"]
    full, combine, docs = case["byte-inventory"]
    assert full is scan and combine is merge
    assert type(docs) is list and len(docs) == 64
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1_000_000 <= sum(map(len, docs)) <= 8_000_000
    assert docs == cases(seed)["byte-inventory"][2]
    pairs = list(zip(docs, docs[1:]))
    assert all(a is not b for a, b in pairs)
    assert sum(a == b for a, b in pairs) == 34
    assert any(len(a) < len(b) for a, b in pairs)
    assert any(len(a) > len(b) for a, b in pairs)
    check_stream(docs)


if __name__ == "__main__":
    check_splits()
    for seed in (1, 2):
        check_case(seed)
        check_stream(adversarial(seed))
    print("byte-inventory checks passed")
