"""Replay with python3 -B check.py."""

import random

from workload import cases, special


def _check(scan, merge, documents, rng):
    forward = special(scan, merge)
    backward = special(scan, merge)
    saved = []
    expected = [sum(byte == 0 for byte in data) for data in documents]
    for i, data in enumerate(documents):
        count = expected[i]
        assert scan(data) == count
        if len(data) <= 256:
            cuts = range(len(data) + 1)
        else:
            cuts = (0, 1, int(rng.random() * (len(data) + 1)), len(data) - 1, len(data))
        for cut in cuts:
            assert merge(scan(data[:cut]), scan(data[cut:])) == count

        for engine, j in ((forward, i), (backward, -1 - i)):
            answer = engine.apply(documents[j])
            assert type(answer) is int and answer == expected[j]
            saved.append((answer, expected[j]))
    del engine, forward, backward
    assert all(answer == count for answer, count in saved)


def main():
    first = None
    for seed in (1, 2):
        rng = random.Random(seed)
        workload = cases(seed)
        assert list(workload) == ["binary-zero-count"]
        scan, merge, documents = workload["binary-zero-count"]
        assert type(documents) is list and len(documents) == 64
        assert all(type(d) is bytes and len(d) <= 196608 for d in documents)
        assert 1000000 <= sum(map(len, documents)) <= 8000000
        assert documents == cases(seed)["binary-zero-count"][2]
        assert documents != first
        first = documents
        assert len({len(d) for d in documents}) > 2
        for i in (11, 51):
            a, b = documents[i - 1:i + 1]
            assert len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
            assert abs(scan(a) - scan(b)) == 1
        a, b = documents[30:32]
        assert len(b) == len(a) + 1 and scan(b) == scan(a) + 1
        _check(scan, merge, documents, rng)

        full = bytes(range(256))
        toys = [b"", b"", b"\x00", b"\xff", full, full, b"\x00" + full,
                full, full + b"\x00", full[1:], b"\x00" * 196608,
                b"\xff" * 196608, b"\x00\xff" * 2049, b""]
        toys.extend(rng.randbytes(n) for n in range(65))
        _check(scan, merge, toys, rng)
    print("Checks passed for seeds 1 and 2.")


if __name__ == "__main__":
    main()
