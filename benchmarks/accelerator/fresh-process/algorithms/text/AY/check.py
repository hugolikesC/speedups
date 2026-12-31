"""Small deterministic comparisons against enumerating all legal starts."""

import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def direct(data, requests):
    return tuple(
        sum(data[i:i + len(word)] == word for i in range(left, right - len(word) + 1))
        for left, right, word in requests
    )


def check(data, requests, manual=None):
    expected = direct(data, requests)
    if manual is not None:
        assert expected == manual
    result = solve(data, requests)
    assert type(result) is tuple and len(result) == len(requests)
    for q, got, want in zip(requests, result, expected):
        assert type(got) is int and got == want, (q, got, want)


def boundaries():
    check(b"", (), ())
    check(b"", ((0, 0, b"x"),), (0,))
    check(b"\x00", ((0, 1, b"\x00"), (0, 1, b"\xff"), (1, 1, b"\x00")), (1, 0, 0))
    check(b"aaaaa", ((0, 5, b"aa"), (1, 4, b"aa"), (0, 5, b"aaa"),
                     (2, 5, b"aaa"), (1, 3, b"aaa"), (0, 0, b"a"),
                     (0, 5, b"a"), (0, 5, b"aaaaa"), (0, 5, b"aa")),
          (4, 2, 3, 1, 0, 0, 5, 1, 4))
    check(b"ababababa", ((0, 9, b"aba"), (1, 8, b"aba"), (1, 8, b"bab"),
                         (2, 7, b"ababa"), (0, 9, b"ababa")), (4, 2, 3, 1, 3))
    check(b"\xff\x00" * 12, ((1, 23, b"\x00\xff\x00"),) * 400)
    data = bytes(range(256)) * 5
    queries = tuple((i, len(data) - i, data[192 - i:192]) for i in range(1, 65))
    check(data, queries[::-1] + queries)
    check(b"x" * 1100, tuple((m // 3, 1100 - m // 2, b"x" * m) for m in range(1, 65)))
    check(b"ab" * 600, tuple((1, end, (b"ab" * 32)[:m])
                              for end in (1025, 1026, 1199) for m in range(1, 65)))
    data = b"a" * 20 + b"X" * 200 + b"ab" * 15 + b"Y" * 100 + b"a" * 40
    split = ((0, 15, b"aa"), (1, 20, b"aaaaa"), (220, 250, b"aba"),
             (221, 250, b"bababab"), (350, 390, b"aa"), (350, 390, b"a" * 22))
    check(data, split)
    check(data, split + ((0, 390, b"aa"),))


def shared_suffixes():
    # Distinct long words share the same suffix and length. Both listed
    # and unlisted prefixes occur, including one just before the scan.
    tail = bytes(range(1, 64))
    data = (b"\x07" + tail + b"\xf2" + tail) * 9
    words = tuple(bytes((b,)) + tail for b in range(160))
    words += (tail, tail[-60:], tail[-51:], tail[-49:], tail[-32:], tail[-2:], tail[-1:])
    check(data, tuple((1, len(data), w) for w in words))
    check(data, tuple((0, len(data) - i % 65, w) for i, w in enumerate(words)))
    separated = data + b"\xff" * 128 + data
    right = len(separated)
    later = tuple((right - len(data) + 1, right, w) for w in (words[7], tail, tail[-1:]))
    check(separated, tuple((0, len(data), w) for w in words) + later)


def seeded(seed):
    rng = Random(seed)
    alphabet = rng.choice((1, 2, 4, 16, 256))

    def draw(n):
        return bytes(rng.randrange(alphabet) for _ in range(n))

    requests = []
    if seed % 4:
        motif = draw(rng.randint(1, 7))
        prefix = draw(rng.randrange(9))
        run = motif * rng.randint(12, 20)
        data = prefix + run + draw(rng.randrange(16))
        for copies in (2, 3, 4):
            requests.append((len(prefix), len(data), motif * copies))
            requests.append((len(prefix) + 1, len(prefix) + len(run) - 1, motif * copies))
    else:
        data = draw(rng.randrange(100))
    for _ in range(18):
        left = rng.randrange(len(data) + 1)
        right = rng.randint(left, len(data))
        if data and rng.randrange(2):
            p = rng.randrange(len(data))
            word = data[p:p + rng.randint(1, 64)]
        else:
            word = draw(rng.randint(1, 64))
        requests.append((left, right, word))
    requests.extend(requests[:3])
    rng.shuffle(requests)
    check(data, tuple(requests))


def long_windows(seed):
    rng = Random(seed)
    alphabet = rng.choice((2, 4, 20, 256))
    data = bytes(rng.randrange(alphabet) for _ in range(1234))
    requests = []
    for i in range(24):
        left = rng.randrange(90)
        right = len(data) - rng.randrange(90)
        pos = rng.choice((left, right - 64, rng.randrange(1160)))
        word = data[pos:pos + rng.randint(1, 64)]
        requests.append((left, right, word if i % 3 else word[::-1]))
    check(data, tuple(requests))


if __name__ == "__main__":
    boundaries()
    shared_suffixes()
    for seed in range(240):
        seeded(seed)
    for seed in range(12):
        long_windows(seed)
