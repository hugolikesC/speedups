"""Standalone differential checks for source-newlines."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def naive(data):
    if not data:
        return None
    normalized = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return normalized.count(b"\n"), data.startswith(b"\n"), data.endswith(b"\r")


def check_small():
    engine = special(scan, merge)
    for n in range(7):
        for word in product((0, 10, 13), repeat=n):
            data = bytes(word)
            expected = naive(data)
            assert scan(data) == engine.apply(data) == expected
            for i in range(n + 1):
                a = scan(data[:i])
                assert merge(a, scan(data[i:])) == expected
                for j in range(i, n + 1):
                    b, c = scan(data[i:j]), scan(data[j:])
                    assert merge(merge(a, b), c) == merge(a, merge(b, c)) == expected


def check_stream(docs, rand):
    forward, backward = special(scan, merge), special(scan, merge)
    saved = []
    for data, other in zip(docs, reversed(docs)):
        expected = naive(data)
        assert scan(data) == expected
        i = int(rand() * (len(data) + 1))
        j = i + int(rand() * (len(data) - i + 1))
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        assert merge(merge(a, b), c) == merge(a, merge(b, c)) == expected
        for engine, text, want in ((forward, data, expected), (backward, other, naive(other))):
            answer = engine.apply(text)
            assert answer == want
            saved.append((answer, want))
        assert forward.apply(bytes(bytearray(data))) == expected
    del engine, forward, backward
    assert all(answer == want for answer, want in saved)


def binary_edits(rand):
    # Changes forming or breaking CRLF at both ends of a recounted window.
    head = b"X" * 4095 + b"\r"
    tail = b"\n" + b"Y" * 3071
    docs = [head + gap + tail for gap in
            (b"\n" + b"x" * 1022 + b"\r", b"x" * 1024, b"\n" + b"x" * 1023 + b"\r")]
    block = bytes(range(256)) * 32
    docs.extend([block, block + b"\r", block + b"\r\n", block, b"\n" + block,
                 b"\r\n" + block, b"", b"\r\n" * 4096, b"\r" * 4097, b"\n" * 4095])
    data = bytes(int(rand() * 256) for _ in range(16387))
    docs.append(data)
    for _ in range(40):
        i = int(rand() * (len(data) + 1))
        j = i + int(rand() * 256)
        insert = bytes(int(rand() * 256) for _ in range(int(rand() * 256)))
        data = data[:i] + insert + data[j:]
        docs.append(data)
    return docs


def check_cases(seed):
    rand = Random(seed).random
    check_stream(binary_edits(rand), rand)
    case = cases(seed)
    assert tuple(case) == ("source-newlines",)
    read, join, docs = case["source-newlines"]
    assert read is scan and join is merge
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(doc) is bytes and len(doc) <= 196608 for doc in docs)
    assert 1_000_000 <= sum(map(len, docs)) <= 8_000_000
    assert docs == cases(seed)["source-newlines"][2]
    check_stream(docs, rand)


if __name__ == "__main__":
    check_small()
    for seed in (1, 2):
        check_cases(seed)
    print("ok")
