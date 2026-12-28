"""Differential checks of full replies on complete byte snapshots."""

from itertools import product
from random import Random

from candidate import make


def oracle(vocabulary, k, doc):
    positions = {word: i for i, word in enumerate(vocabulary)}
    counts = [0] * len(vocabulary)
    start = None
    for j, c in enumerate(doc + b" "):
        if c == 95 or 65 <= c <= 90 or 97 <= c <= 122 or 48 <= c <= 57:
            if start is None:
                start = j
        elif start is not None:
            if not 48 <= doc[start] <= 57:
                i = positions.get(doc[start:j])
                if i is not None:
                    counts[i] += 1
            start = None
    return tuple(sorted(range(len(vocabulary)), key=lambda i: (-counts[i], i))[:k])


def check(label, settings, documents):
    engines = [(v, k, make(v, k)) for v, k in settings]
    saved = []
    total = 0
    for step, doc in enumerate(documents):
        total += len(doc)
        for v, k, rank in engines:
            expected = oracle(v, k, doc)
            actual = rank(doc)
            if (type(actual) is not tuple or any(type(i) is not int for i in actual)
                    or actual != expected):
                raise AssertionError((label, step, k, doc[:64], expected, actual))
            saved.append((expected, actual))
    for expected, actual in saved:
        if expected != actual:
            raise AssertionError("a saved answer changed")
    print(f"{label} documents={len(saved) // len(engines)} bytes={total} "
          f"replies={len(saved)} saved={len(saved)}")


def small():
    yield b""
    yield b"9foo _foo foo3 foo"
    yield bytes(range(256))
    yield b"_0 0a a0 _\x00A\xffa 00_a"
    for length in range(4):
        for values in product(b"aA0_\x00\xff", repeat=length):
            sample = bytes(values)
            yield sample
    yield b""


def mixed(seed):
    rng = Random(seed)
    left = b"9foo _foo A a0\x80foo " * 5
    right = b"\x00aA0_ foo3 foo _0 " * 6
    middle = b"_foo"
    yield left + middle + right
    for step in range(180):
        i = rng.randrange(len(middle) + 1)
        j = min(len(middle), i + rng.randrange(15))
        insert = rng.choice((b"", b"a", b"9", b" _foo ", b"\xff", b"foo3", b"_",
                             rng.randbytes(rng.randrange(24)), b"\nA\x80"))
        middle = middle[:i] + insert + middle[j:]
        doc = left + middle + right
        yield doc
        if step % 13 == 0:
            yield bytes(bytearray(doc))
        if step % 29 == 0:
            yield rng.randbytes(rng.randrange(200))
    yield left + right


def common():
    base = b"blue " * 128 + b"red " * 100 + b"green " * 72 + b"ink " * 2
    for t in range(31):
        yield base + b"red " * t
    for t in (29, 28, 28, 0, 29, 0):
        yield base + b"red " * t
    for t in (1, 20, 28, 29, 31, 28, 0):
        yield b"red " * t + base
    for t in (0, 8, 31, 105, 42, 0):
        yield base[:940] + b"ink " * t + base[940:]


def short_challengers():
    # A shorter word behind the runner-up can gain more copies per byte.
    base = b"steady " * 32 + b"longrunner " * 28 + b"x " * 27 + b"y " * 27
    for i in (0, 4, 5, 6, 3, 0, 7, 2, 5, 1, 6, 0):
        yield base + b"x " * i
        yield b"y " * i + base
        yield base[7 * i:]
        yield base[:175] + b"x " * i + base[175:]
        yield base


def hostile(long_word):
    left = b".foo " * 64
    right = b".foo3 " * 64
    for piece in (b"foo foo", b"foofoo", b"9foofoo", b"foo\xfffoo",
                  b"foo\x00foo", b"foo9foo", b"foo9 foo", b"", b"foo"):
        yield left + piece + right
    for piece in (long_word, b"9" + long_word, long_word,
                  long_word[:2031] + b" " + long_word[2031:],
                  long_word + b"3", long_word, b""):
        yield left + piece + right
    for size in (2049, 129, 63, 64, 65, 8, 1):
        body = b"a" * size
        yield left + body
        yield left + body + b"0"
        yield left + body + b" foo"
    for j in range(1, 9):
        yield b"foo3 " * (101 + j)
        yield b"9_foo\xff" * (120 - j)
        yield b""
        yield b""


def churn(v):
    one = b" ".join(v[:65])
    two = b" ".join(v[65:])
    same = b"~" * 1400
    for chunk in (one, two, b"", one, two + b" " + one, two):
        yield same + chunk + same
    for word in v[::7]:
        yield same + word + b" " + two + same
        yield same + word + b"!" + word + b" " + two + same


if __name__ == "__main__":
    vocab = (b"a", b"A", b"_", b"a0", b"_0", b"_foo", b"foo", b"foo3",
             b"foofoo", b"foo9", b"aA0_", b"a" * 4097)
    settings = ((vocab, 1), (vocab, 5), (vocab[::-1], len(vocab)))
    check("small", settings + (((b"only",), 1),), small())
    for seed in (1, 2):
        check(f"edits-{seed}", settings, mixed(seed))
    colors = (b"blue", b"red", b"green", b"ink")
    check("common", ((colors, 3), (colors[::-1], 1)), common())
    choices = (b"steady", b"longrunner", b"x", b"y")
    check("challengers", ((choices, 1), (choices[::-1], 2), (choices, 4)),
          short_challengers())
    check("hostile", settings, hostile(vocab[-1]))
    many = tuple(f"v{i}".encode() for i in range(130))
    check("churn", ((many, 1), (many, 13), (many[::-1], 130)), churn(many))
    print("PASS")
