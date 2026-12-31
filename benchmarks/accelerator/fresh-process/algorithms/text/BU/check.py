"""Compare with an independent, exhaustive scan of every legal start."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(data, requests):
    return tuple(sum(data[i:i + len(w)] == w for i in range(l, r - len(w) + 1))
                 for l, r, w in requests)


def check(data, requests):
    actual = solve(data, requests)
    expected = reference(data, requests)
    assert type(actual) is tuple and len(actual) == len(requests)
    assert all(type(x) is int for x in actual)
    assert actual == expected, (data, requests, actual, expected)


def boundaries():
    check(b"", ())
    check(b"", ((0, 0, b"x"),))
    check(b"abc", ())
    sample = ((0, 5, b"aaa"), (2, 5, b"aaa"), (2, 4, b"aaa"),
              (0, 4, b"aaa"), (1, 4, b"a"), (0, 0, b"a"), (0, 5, b"aaa"))
    assert solve(b"aaaaa", sample) == (3, 1, 0, 2, 3, 0, 3)
    check(b"aaaaa", sample)
    check(b"ababababa", ((0, 9, b"aba"), (1, 8, b"aba"), (2, 5, b"aba"),
                         (4, 9, b"aba"), (0, 9, b"abab"), (0, 3, b"aba")))
    check(b"aabaaabaa", ((0, 9, b"aabaa"), (0, 5, b"aabaa"), (4, 9, b"aabaa")))
    check(b"x" * 200, ((0, 200, b"x" * 64), (0, 63, b"x" * 64),
                       (7, 71, b"x" * 64), (9, 199, b"x" * 64)))
    # A three-byte period does not divide this 64-byte word's length.
    long_word = b"xyz" * 21 + b"x"
    check(b"xyz" * 5000, ((0, 15000, long_word), (1, 14999, long_word)))
    check(bytes(range(256)), tuple((0, 256, bytes([b])) for b in range(256)))
    check(b"\x00\xff" * 28, ((0, 56, b"\xff\x00\xff"),) * 512)
    check(b"x" * 513, tuple((i, 513 - i, b"xx") for i in range(202)))
    check(b"ab" * 128 + b"!" + b"ab" * 64,
          ((0, 385, b"ababa"), (5, 382, b"ababa"), (6, 257, b"ababa"),
           (0, 385, b"ab"), (2, 256, b"ab"), (0, 385, b"b"), (1, 370, b"b")))
    check(b"abc_" * 18, ((0, 3, b"abc"), (4, 12, b"abc"), (5, 15, b"abc"),
                         (16, 23, b"abc"), (68, 72, b"abc"), (2, 3, b"abc")))
    # Windows touch in byte space but leave holes among valid starts.
    check(b"a" * 12, ((0, 4, b"aaa"), (4, 8, b"aaa"), (8, 12, b"aaa")))


def binary_windows():
    words = [bytes(p) for m in range(1, 5) for p in product((0, 1), repeat=m)]
    requests = tuple((a, b, w) for w in words for a in range(7) for b in range(a, 7))
    for p in product((0, 1), repeat=6):
        check(bytes(p), requests)


def differential(seed):
    rng = Random(seed)
    n = rng.randrange(81)
    values = (1, 2, 4, 256)[seed % 4]
    block = bytes(rng.randrange(values) for _ in range(rng.randint(1, 19)))
    data = (block * (n // len(block) + 1))[:n]
    words = [block, b"\x00", b"\xff", b"\x00\x00", b"abc"]
    for _ in range(5):
        width = rng.randint(1, 64)
        if width <= n and rng.randrange(2):
            a = rng.randrange(n - width + 1)
            words.append(data[a:a + width])
        else:
            words.append(bytes(rng.randrange(values) for _ in range(width)))
    queries = []
    for _ in range(rng.randrange(60)):
        if queries and rng.randrange(5) == 0:
            queries.append(rng.choice(queries))
        else:
            a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            queries.append((a, b, rng.choice(words)))
    rng.shuffle(queries)
    check(data, tuple(queries))


if __name__ == "__main__":
    boundaries()
    binary_windows()
    for seed in range(240):
        differential(seed)
    print("Boundary, exhaustive binary and 240 seeded cases passed")
