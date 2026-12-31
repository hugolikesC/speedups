"""Small deterministic checks against direct slice comparisons."""

import random
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(data, requests):
    return tuple(
        sum(data[i:i + len(word)] == word
            for i in range(left, right - len(word) + 1))
        for left, right, word in requests
    )


def check(data, requests, expected=None):
    if expected is None:
        expected = reference(data, requests)
    actual = solve(data, requests)
    assert type(actual) is tuple and len(actual) == len(requests)
    assert all(type(value) is int for value in actual)
    assert actual == expected, (data, requests, actual, expected)


def boundaries():
    check(b"", (), ())
    check(b"", ((0, 0, b"x"),), (0,))
    check(b"x", (), ())
    check(b"x", ((0, 1, b"x"),), (1,))
    check(b"aaaa", ((2, 3, b"aa"),), (0,))
    check(b"abababa", ((0, 7, b"aba"),), (3,))
    check(b"aaabaaab", ((0, 8, b"aaab"),), (2,))
    check(b"aab" * 5, ((0, 15, b"aabaab"), (1, 14, b"aabaab")), (4, 2))
    check(b"\x00\xff\x00", ((0, 3, b"\x00"),), (2,))
    check(b"ababa", ((0, 5, b"aba"), (1, 5, b"aba"), (0, 4, b"aba"),
                     (1, 4, b"aba"), (0, 5, b"ba"), (0, 5, b"aa"),
                     (2, 2, b"b"), (0, 5, b"aba")), (2, 1, 1, 0, 2, 0, 0, 2))
    check(b"aaaaa", ((0, 5, b"aa"), (1, 5, b"aaa"), (0, 5, b"aaaaa"),
                     (0, 4, b"aaaaa")), (4, 2, 1, 0))

    data = bytes(range(256)) * 2
    check(data, ((255, 257, b"\xff\x00"), (256, 257, b"\xff\x00"),
                 (0, 512, bytes(range(64))), (0, 512, b"\x00"),
                 (0, 512, b"\xff")), (1, 0, 2, 2, 2))
    check(data, tuple((0, len(data), bytes([b])) for b in range(256)), (2,) * 256)

    for text in (b"\xff" * 140, b"Z" * 9 + b"ab" * 80,
                 b"ab" * 75 + b"xabaaba", b"abcab" * 33):
        words = (b"\xff" * 64, b"aba", b"ab", b"abcab", b"a", b"x")
        jobs = tuple((i, len(text) - j, word)
                     for i in range(0, 31, 3) for j in (0, 1, 2, 7) for word in words)
        check(text, jobs[::-1])
    check(b"abc" * 40, ((0, 120, b"abcab"),) * 20_000, (39,) * 20_000)


def small_overlaps():
    # Every possible alignment of two copies of a short binary word.
    for size in range(1, 7):
        for letters in product((0, 255), repeat=size):
            word = bytes(letters)
            for gap in range(1, size + 1):
                if word[gap:] == word[:-gap]:
                    data = word + word[-gap:]
                    n = len(data)
                    check(data, ((0, n, word),))
                    check(data, ((0, n, word), (1, n, word), (0, n - 1, word)))


def periodic_edges():
    # The first three and the last starts can line up despite an interior edit.
    for core in (b"ab" * 26, b"ab" * 11 + b"ax" + b"ab" * 14):
        data = b"\xff" * 5 + core + b"\x00" * 7
        queries = tuple((a, b, b"aba") for a in range(len(data) + 1)
                        for b in range(a, len(data) + 1))
        check(data, queries)
    # Disjoint intervals can be handled without visiting the gap.
    data = b"abcab" * 36
    check(data, ((0, 8, b"abcab"), (140, 151, b"abcab"),
                 (0, 12, b"ab"), (101, 113, b"ab")))


def seeded(seed):
    rng = random.Random(seed)
    alphabet = rng.choice((b"a", b"ab", b"\x00\x80\xff", bytes(range(256))))
    n = rng.randrange(129)
    data = bytes(rng.choice(alphabet) for _ in range(n))
    pool = [bytes([rng.choice(alphabet)])]
    for _ in range(7):
        if n and rng.randrange(2):
            start = rng.randrange(n)
            pool.append(data[start:start + rng.randint(1, 64)])
        else:
            pool.append(bytes(rng.choice(alphabet) for _ in range(rng.randint(1, 12))))
    requests = []
    for _ in range(rng.randrange(65)):
        if requests and rng.randrange(7) == 0:
            requests.append(rng.choice(requests))
        else:
            left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            requests.append((left, right, rng.choice(pool)))
    check(data, tuple(requests))


if __name__ == "__main__":
    boundaries()
    small_overlaps()
    periodic_edges()
    for seed in range(400):
        seeded(seed)
    print("Passed boundaries and 400 seeded differential cases.")
