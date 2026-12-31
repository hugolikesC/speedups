"""Deterministic differential checks against literal slice comparisons."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(data, requests):
    return tuple(sum(data[i:i + len(w)] == w for i in range(l, r - len(w) + 1))
                 for l, r, w in requests)


def check(data, requests, expected=None):
    if expected is None:
        expected = reference(data, requests)
    got = solve(data, requests)
    assert type(got) is tuple and len(got) == len(requests)
    for q, actual, want in zip(requests, got, expected):
        assert type(actual) is int and actual == want, (len(data), q, actual, want)


def binary_windows():
    words = [bytes(x) for m in range(1, 5) for x in product((0, 255), repeat=m)]
    queries = tuple((l, r, w) for l in range(7) for r in range(l, 7) for w in words)
    for digits in product((0, 255), repeat=6):
        data = bytes(digits)
        check(data, queries)
        for word in words:
            check(data, ((0, 6, word),))


def boundaries():
    check(b"", (), ())
    check(b"", ((0, 0, b"x"),), (0,))
    check(b"\xff", ((0, 1, b"\xff"), (0, 0, b"\xff"), (1, 1, b"\xff")), (1, 0, 0))
    check(b"aaaaa", ((0, 5, b"aa"), (2, 5, b"aa"), (2, 3, b"aa"),
                      (1, 4, b"aaa"), (0, 5, b"aaaaaa"), (0, 5, b"aa")),
          (4, 2, 0, 1, 0, 4))
    check(b"ababa", ((0, 5, b"aba"), (1, 5, b"aba"), (0, 4, b"aba"),
                     (1, 4, b"aba"), (0, 5, b"bab")), (2, 1, 1, 0, 1))
    data = bytes(range(256)) + b"\x00\x01"
    check(data, ((0, 258, b"\xff\x00"), (192, 256, data[192:256]),
                 (193, 256, data[192:256]), (1, 258, b"\x00\x01")), (1, 1, 0, 1))
    check(b"abc" * 20, ((0, 60, b"abc"),) * 16384, (20,) * 16384)
    check(b"aba" * 400, ((0, 9, b"aba"), (1191, 1200, b"aba")))
    check(b"a" * 400 + b"!" * 800 + b"a" * 400,
          ((10, 62, b"aaa"), (1400, 1550, b"aaa"), (210, 250, b"aaa")))

    for n in (65, 66, 127, 128, 129, 1023, 1024, 1025):
        for period in (b"\x00", b"aba", b"ababa", bytes(range(64))):
            data = (period * (n // len(period) + 1))[:n]
            words = (data[:1], data[:2], data[:3], data[1:6], data[-64:], b"\xfe")
            check(data, tuple((i, n - i % 3, w) for i in range(10) for w in words))

    # One verified period may already have too many starts to keep in a list.
    unit = b"\x00" + b"\xff" * 192
    data = unit * 3 + unit[:81]
    words = (b"\xff", b"\xff" * 64, b"\xff\x00\xff", b"\x00", b"\x01")
    check(data, tuple((i, len(data) - i, w) for w in words for i in range(16))
          + ((3, 19, b"\xff\xff\xff"),))

    # Shared masks for high, low and zero bytes at different bit offsets.
    data = bytes((0, 1, 127, 255, 0, 7, 8, 128)) * 138 + b"!"
    check(data, tuple((j, len(data) - j, data[i:i + 64])
                      for i in range(8) for j in range(11)))

    # The initial periodic sample agrees, but a later byte breaks it.
    for unit in (b"\xff", b"ab", b"aba", b"abcab"):
        data = (unit * (2048 // len(unit) + 1))[:2048]
        data = data[:1023] + b"\x00" + data[1024:]
        for m in (1, 2, 3, 7, 17, 32, 63, 64):
            w = data[:m]
            windows = ((0, 2048), (0, 1024), (1024, 2048), (123, 987), (1, 1534),
                       (782, 1023), (825, 1024), (1023, 1343), (999, 1098), (0, 1861))
            for count in (1, 8, 10):
                check(data, tuple((lo, hi, w) for lo, hi in windows[:count]))


def dense(seed, length):
    rng = Random(seed)
    unit = bytes(rng.randrange(256) for _ in range(rng.randint(1, 10)))
    data = (unit * (1 + 1024 // len(unit)))[:1024]
    data += bytes([unit[1024 % len(unit)] ^ 255])
    offset = rng.randrange(len(unit))
    word = data[offset:offset + length]
    queries = [(0, 1025, word), (0, 1024, word)]
    for _ in range(10):
        queries.append((rng.randrange(128), rng.randrange(900, 1025), word))
    check(data, tuple(queries))


def differential(seed):
    rng = Random(seed)
    n = rng.randrange(251)
    alphabet = rng.choice((b"x", b"\x00\xff", b"abbc", bytes(range(256))))
    unit = bytes(rng.choices(alphabet, k=rng.randint(1, 70)))
    if seed % 3:
        data = bytes(rng.choices(alphabet, k=n))
    else:
        data = (unit * (1 + n // len(unit)))[:n]

    words = [unit[:64], bytes([alphabet[0]]), b"\x00\xff", b"aba"]
    for _ in range(8):
        i = rng.randrange(n + 1)
        w = data[i:i + rng.randint(1, 64)]
        words.append(w or rng.choice(words))
    queries = []
    for _ in range(rng.randrange(1, 40)):
        left = rng.randrange(n + 1)
        right = rng.randint(left, n)
        word = rng.choice(words)
        queries.append((left, right, word))
        if rng.randrange(3) == 0:
            queries.append((0, n, word))
    rng.shuffle(queries)
    check(data, tuple(queries))


if __name__ == "__main__":
    binary_windows()
    boundaries()
    for seed in range(240):
        differential(seed)
    for size in range(1, 65):
        dense(240 + size, size)
    print("Boundaries, exhaustive binary windows and 304 seeded batches passed")
