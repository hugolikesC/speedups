"""Small exact comparisons against direct inspection of every legal start."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(data, queries):
    return tuple(sum(data[pos:pos + len(word)] == word
                     for pos in range(lo, hi - len(word) + 1))
                 for lo, hi, word in queries)


def check(data, queries, expected=None):
    queries = tuple(queries)
    direct = reference(data, queries)
    if expected is not None:
        assert direct == expected
    got = solve(data, queries)
    assert type(got) is tuple and len(got) == len(queries)
    for query, value, wanted in zip(queries, got, direct):
        assert type(value) is int and value == wanted, (data, query, value, wanted)


def boundaries():
    check(b"", (), ())
    check(b"", [(0, 0, b"x")], (0,))
    check(b"z", [(0, 1, b"z")], (1,))
    check(b"aaaaa", [(0, 5, b"aa"), (1, 5, b"aaa"), (1, 4, b"aaa"),
                     (1, 3, b"aaa"), (2, 2, b"a"), (0, 5, b"aa")], (4, 2, 1, 0, 0, 4))
    check(b"abababa", [(0, 7, b"aba"), (1, 7, b"aba"), (0, 6, b"aba"),
                        (1, 6, b"aba"), (0, 7, b"ab")], (3, 2, 2, 1, 3))
    check(b"\0\xff\0\xff\0", [(0, 5, b"\0\xff\0"), (0, 4, b"\0\xff\0"),
                                (1, 5, b"\xff\0"), (0, 5, b"\xff")], (2, 1, 2, 2))
    check(b"x" * 127, [(0, 127, b"x" * 64), (21, 85, b"x" * 64),
                       (22, 85, b"x" * 64)], (64, 1, 0))
    check(b"a" * 128 + b"b", [(0, 129, b"a" * 64), (0, 129, b"ab")], (65, 1))
    check(b"ababa!", [(0, 6, b"aba")] * 1024, (2,) * 1024)
    check(b"xyxy", [(0, 4, b"xy")] * 513, (2,) * 513)
    check(b"\0" * 203, [(0, 203, b"\0" * 64)] * 9, (140,) * 9)
    block = bytes(range(64))
    shifted = block[-1:] + block[:-1]
    check(block * 2, [(0, 128, block), (1, 128, block), (0, 127, block),
                      (0, 128, shifted), (63, 127, shifted)], (2, 1, 1, 1, 1))


def indexed():
    # Demand enough distinct wide searches to exercise every index width.
    data = b"tail" + b"aaaa" * 16 + bytes(range(256)) * 2 + b"aaaatail" * 4
    n = len(data)
    words = [data[i:i + m] for i in range(68, 324) for m in (1, 2, 3, 4, 5, 64)]
    words += [b"aaaa" + bytes((x,)) + b"tail" for x in range(256)]
    words += [b"aaaatail", b"tailllll", b"tailaaaa", b"aaaaa", b"aaaaaaaa",
              b"\x00\x01\x02\x03aaaa", b"\xff" * 64]
    queries = [(0, n, word) for word in words]
    queries += [(7, n - 3, word) for word in words[::8]]
    queries += [(n - 32, n, b"aaaatail"), (n - 31, n - 1, b"aaaatail"),
                (n - 32, n - 1, b"tailaaaa"), (18, 63, b"aaaaa")]
    check(data, queries[::-1])


def common_anchors():
    # The middle break defeats a whole-input period. Even 16-byte ends
    # can be common while the complete words differ by one byte.
    data = b"a" * 149 + b"b" + b"a" * 147 + b"tail"
    words = []
    for m in range(4, 65):
        a = b"a" * m
        words.extend((a, b"b" + a[1:], a[1:] + b"b",
                      a[:m // 2] + b"b" + a[m // 2 + 1:],
                      a[:m // 2] + b"c" + a[m // 2 + 1:]))
    queries = [(0, len(data), word) for word in words]
    queries.extend((101, 231, word) for word in words[::2])
    queries.extend([(0, 160, b"aaaaab"), (145, 232, b"aaaaab"),
                    (0, 288, b"aaaaatail"), (98, len(data), b"aaaaatail")])
    check(data, queries)

    for seed in (31, 57, 103):
        rng = Random(seed)
        data = bytes(rng.choices((0, 1, 2, 255), k=281))
        queries = []
        for _ in range(245):
            start = rng.randrange(210)
            word = data[start:start + rng.randrange(4, 65)]
            queries.extend(((0, len(data), word), (start + 1, len(data), word)))
        check(data, queries)


def seeded(seed):
    rng = Random(seed)
    alphabet = rng.sample(range(256), rng.choice((1, 2, 3, 7, 26, 256)))
    n = rng.randrange(201)
    data = bytes(rng.choices(alphabet, k=n))
    if seed % 4 == 0:
        period = rng.choice((1, 2, 3, 7, 16, 31, 63, 64))
        unit = bytes(rng.choices(alphabet, k=period))
        n = rng.randrange(128, 241)
        data = (unit * (1 + n // period))[:n]
    queries = []
    for i in range(32):
        lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        if i % 4 == 0:
            lo, hi = 0, n
        length = rng.choice((1, 2, 3, 4, 5, 64, rng.randrange(1, 65)))
        if i % 5 == 1:
            word = rng.choice(queries)[2]
        elif n >= length and i % 2 == 0:
            start = rng.randrange(n - length + 1)
            word = data[start:start + length]
        else:
            word = bytes(rng.choices(alphabet, k=length))
        queries.append((lo, hi, word))
    rng.shuffle(queries)
    check(data, queries)


if __name__ == "__main__":
    boundaries()
    indexed()
    common_anchors()
    for case in range(1, 241):
        seeded(case)
