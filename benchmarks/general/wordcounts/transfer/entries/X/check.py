"""Check every ordered reply by scanning the complete raw bytes independently."""

from itertools import product
from random import Random
import re

from candidate import make


def oracle(words, data):
    counts = {}
    for token in re.findall(rb"[0-9A-Za-z_]+", data):
        if not 48 <= token[0] <= 57:
            counts[token] = counts.get(token, 0) + 1
    return tuple(sorted(range(len(words)), key=lambda i: (-counts.get(words[i], 0), i)))


def verify(reply, expected):
    assert type(reply) is tuple and all(type(i) is int for i in reply)
    assert reply == expected, (reply, expected)


def stream(words, documents):
    sizes = (1, (len(words) + 1) // 2, len(words))
    engines = [(make(words, k), k) for k in sizes]
    saved = []
    for i, data in enumerate(documents):
        ranked = oracle(words, data)
        for engine, k in engines:
            result = engine(data)
            verify(result, ranked[:k])
            if i % 7 == 0:
                saved.append((result, ranked[:k]))
                verify(engine(bytes(bytearray(data))), ranked[:k])
    del engines, engine
    for result, expected in reversed(saved):
        verify(result, expected)


def small():
    for n in range(5):
        for chars in product(b"a1_B\xff\x00", repeat=n):
            yield bytes(chars)
    yield bytes(range(256))
    yield b"9foo _foo foo3 foo 3foo_43 0__ foo\xffFOO\x00foo"
    yield b"foo _foo a1 FOO"
    yield b""
    yield b"a1 __ 123 4a1"
    yield b""


def shifted(seed, tokens):
    rng = Random(seed)

    def sample(n):
        return bytes(rng.randrange(256) for _ in range(n))

    common = b" ".join(tokens[rng.randrange(len(tokens))] for _ in range(3400))
    text = b"a " * 200 + common + b" B" * 180
    yield text
    text = b"foo " * 172 + common + b" _foo" * 130
    yield text
    yield b"_".join((b"9", common, b"foo"))
    yield b"\xff" + common + b"\x00"
    yield common
    yield common[:1500] + b" ".join(tokens) + b" " + common[1500:]
    yield common
    for _ in range(36):
        for _ in range(rng.randrange(1, 5)):
            at = rng.randrange(len(text) + 1)
            fragment = rng.choice((sample(rng.randrange(60)), b"", b"_", b" ",
                                   b"9", b"foo", b"\xff", b"\x00", b" a B "))
            text = text[:at] + fragment + text[at + rng.randrange(18):]
        yield text
    for n in (0, 63, 64, 511, 512, 1023, 1024, 2407, 8600):
        data = sample(n)
        yield data
        yield data[:n//2] + b" foo\xffB " + data[n//2:]


def hostile(long):
    pad = b"a B " * 1536
    variants = (long, b"9" + long, long[:4100] + b" " + long[4100:],
                b" " + long, long + b"a", b"\xff" + long + b"\xff")
    for item in variants:
        yield pad * 3 + item + pad * 3
    yield from variants
    for i in range(12):
        yield bytes((65 + i,)) * 13000
        yield b"B a " * (2800 + i) + b"9foo " + pad
        yield pad + b"a B " * (2800 + i)
    yield b""


def interleave(words):
    other = words[::-1]
    first, second = make(words, 3), make(other, 5)
    pad = b"foo B a _ " * 200
    for join in (b"", b" ", b"9", b"\xff", b"_", b"\x00", b"\n", b""):
        a = pad + b"a" + join + b"b " + pad
        b = pad + b"9" + join + b"foo " + pad
        verify(first(a), oracle(words, a)[:3])
        verify(second(b), oracle(other, b)[:5])


def main():
    words = (b"a", b"B", b"_", b"foo", b"_foo", b"FOO", b"foo3", b"a1", b"ab")
    stream(words, small())
    interleave(words)
    tokens = tuple(b"item" + str(i).encode("ascii") for i in range(175))
    for seed in (1, 2):
        stream(words + tokens, shifted(seed, tokens))
    long = b"ab" * 4101
    stream(words + (long, long[:4100], long[4100:]), hostile(long))
    stream((b"foo",), (b"", b"foo", b"foo " * 2000, b"9foo", b"foo!" * 2000))
    print("ok")


if __name__ == "__main__":
    main()
