"""Check every admissible start directly, independently of the sweep."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(data, requests):
    return tuple(sum(data[i:i + len(word)] == word
                     for i in range(left, right - len(word) + 1))
                 for left, right, word in requests)


def verify(data, requests, expected=None):
    if expected is None:
        expected = reference(data, requests)
    actual = solve(data, requests)
    assert type(actual) is tuple and len(actual) == len(requests)
    for request, got, want in zip(requests, actual, expected):
        assert type(got) is int and got == want, (data, request, got, want)


def boundaries():
    verify(b"", (), ())
    verify(b"", ((0, 0, b"\x00"),), (0,))
    verify(b"aaaaa", ((0, 5, b"aaa"), (1, 5, b"aaa"), (2, 5, b"aaa"),
                       (0, 2, b"aaa"), (5, 5, b"a"), (4, 5, b"a")),
           (3, 2, 1, 0, 0, 1))
    verify(b"abababa", ((0, 7, b"aba"), (0, 7, b"ababa"), (1, 6, b"aba"),
                        (0, 7, b"ab"), (1, 4, b"aba")), (3, 2, 1, 3, 0))
    verify(b"aaaaba", ((0, 6, b"aa"), (0, 5, b"ba"), (4, 6, b"ba")) * 3000,
           (3, 0, 1) * 3000)

    data = bytes(range(256)) * 3
    words = (b"\x00", b"\xff", b"\xfe\xff\x00", bytes(range(64)), b"\x00\x00")
    spans = ((0, 768), (0, 256), (255, 512), (254, 257), (512, 768), (513, 767))
    verify(data, tuple((l, r, w) for l, r in spans for w in words))
    verify(b"a" * 700, ((0, 220, b"a"), (220, 430, b"a"), (500, 690, b"a")))

    # After a long run at period 4, a gap of 6 is also a valid overlap.
    word = b"abacaba"
    data = word + word[-4:] * 45 + word[-6:] + word[-4:] * 43
    verify(data, tuple((i, len(data) - i, word) for i in range(0, 179, 3)))

    # Periods need not divide word lengths. Put endpoints inside a verified run.
    for tile, width in ((b"a", 2), (b"ab", 5), (b"abac", 7),
                        (b"\xff\x00", 64), (bytes(range(63)), 64)):
        data = tile * (70 + width)
        word = data[:width]
        cuts = (0, 1, 2, 13, 31, 32, 33, 34, 35, 37, 66, 68)
        spans = [(0, len(data))]
        for i in cuts:
            pos = i * len(tile)
            spans.extend(((0, pos + width), (pos, len(data)), (pos, pos + width)))
        cases = tuple((l, r, word) for l, r in spans)
        verify(data, cases)
        fault = 27 * len(tile) + width
        changed = data[:fault] + b"!" + data[fault + 1:]
        verify(changed, cases[::-1])
        verify(data, ((0, width + 2, word), (width + 4, len(data), word)))


def exhaustive():
    words = [bytes(bits) for m in range(1, 5) for bits in product((0, 1), repeat=m)]
    for n in range(6):
        requests = tuple((l, r, word) for l in range(n + 1)
                         for r in range(l, n + 1) for word in words)
        for bits in product((0, 1), repeat=n):
            verify(bytes(bits), requests)


def random_cases():
    for seed in range(256):
        rng = Random(seed)
        n = rng.randrange(270, 510) if seed % 8 == 0 else rng.randrange(121)
        alphabet = rng.choice((1, 2, 4, 16, 256))

        def draw(size):
            return bytes(rng.randrange(alphabet) for _ in range(size))

        data = draw(n)
        words = [draw(rng.randint(1, m)) for m in (1, 2, 4, 8, 64)]
        if n:
            for _ in range(4):
                start = rng.randrange(n)
                words.append(data[start:start + rng.randint(1, 64)])
        requests = []
        if n > 256:
            for word in words:
                for _ in range(4):
                    requests.append((rng.randrange(50), n - rng.randrange(50), word))
        for _ in range(rng.randrange(60)):
            l, r = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            requests.append((l, r, rng.choice(words)))
        requests.extend(requests[:5])
        rng.shuffle(requests)
        verify(data, tuple(requests))


if __name__ == "__main__":
    boundaries()
    exhaustive()
    random_cases()
    print("Hand cases, short binary inputs and 256 seeded batches passed.")
