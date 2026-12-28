"""Compare every answer with a fresh whole-document ranking."""

import re
from collections import Counter
from random import Random

from candidate import make


WORDS = (b"foo", b"bar", b"_", b"x", b"foo3", b"FOO", b"_foo", b"foobar",
         b"alpha", b"beta", b"a", b"B", b"_00", b"aB", b"X", b"z9", b"x2")


def oracle(vocabulary, document):
    runs = re.findall(rb"[0-9A-Za-z_]+", document)
    counts = Counter(run for run in runs if not run[:1].isdigit())
    return tuple(sorted(range(len(vocabulary)),
                        key=lambda i: (-counts[vocabulary[i]], i)))


def compare(vocabulary, documents):
    specs = ((vocabulary, 1), (vocabulary[::-1], (len(vocabulary) + 1) // 2),
             (vocabulary, len(vocabulary)))
    engines = [make(v, k) for v, k in specs]
    saved = []
    for n, document in enumerate(documents):
        # Keep engines at different points in their streams during repeated calls.
        for j in ((2, 0, 1) if n % 2 else (1, 0, 2)):
            v, k = specs[j]
            payload = document if j != 1 else b"_foo " + document
            expected = oracle(v, payload)[:k]
            requests = (payload, bytes(bytearray(payload))) if n % 9 == 0 else (payload,)
            for arg in requests:
                answer = engines[j](arg)
                assert type(answer) is tuple and all(type(i) is int for i in answer)
                assert answer == expected, (n, j, len(arg), answer, expected)
                saved.append((answer, expected))
    del engines
    for answer, expected in saved:
        assert answer == expected
    return len(saved)


def small_cases():
    yield from (b"", b"9foo _foo foo3 foo", b"foo.bar_42 bar 0_foo",
                b"foo\x00FOO\xff_foo\xa0foo3", b"bar foo", b"foo bar",
                b"0foo 00foo 999", b"_ _00 _00", bytes(range(256)), b"")
    rng = Random(1)
    for n in range(100):
        raw = rng.randbytes(n)
        yield raw
        yield raw[:n // 2] + rng.choice(WORDS) + raw[n // 2:]


def shifted_edits():
    rng = Random(2)
    pieces = WORDS + (b" ", b".", b"..", b"\xff", b"\0", b"1", b"5foo")
    doc = b" ".join(rng.choices(pieces, k=5400))
    yield doc
    yield b"foo " * 930 + doc
    yield doc
    for step in range(95):
        if step % 7 == 0:
            yield doc[:40] + b"_foo @" + doc[40:-11] + b"bar"
            yield doc
        start = rng.randrange(len(doc) + 1)
        stop = start + rng.choice((0, 1, 5, 31, 257, 1090))
        patch = rng.choice(pieces) if step % 3 else rng.randbytes(rng.randrange(480))
        doc = doc[:start] + patch + doc[stop:]
        yield doc
    yield doc[::5]
    yield doc
    yield b""


def seams(long_word):
    # Shift both endpoints across fragment boundaries and change the first byte.
    for edge in (1, 1023, 1024, 1025, 2047, 2048):
        head = b"." * (edge - 1)
        tail = b" bar " * 860
        for leader in (b" ", b"1", b"x", b"\xff"):
            yield head + leader + long_word + tail
        for split in (1, 1024, 3072, len(long_word) - 3):
            yield head + long_word[:split] + b"," + long_word[split:] + tail
            yield head + long_word + tail
        prefix = head + b"foo"
        yield prefix + b" bar" + tail
        yield prefix + b"bar" + tail
        yield prefix + b"0bar" + tail
    yield long_word
    yield long_word + b"a"
    yield b"1" + long_word
    yield long_word + b"\x00" + long_word
    yield b"0" * 12000
    yield b"_" * 12000
    yield b" " * 12000


def hostile():
    rng = Random(1)
    for n in range(12):
        # Many near matches followed by unrelated content and a short version.
        fragment = (b"foo " * 255) + bytes((65 + n,)) + b"bar"
        yield fragment * 12
        yield fragment[1:] * 8 + b"_" * 4000 + fragment * 3
        yield rng.randbytes(12000) + b" beta"
        yield b"foo" if n % 2 else b""
    for n in (255, 256, 1023, 1024, 1280, 1281, 2048, 4096):
        yield (b"foo bar." * 550)[:n]
    yield b"x " * 65540 + b"foo " * 5
    yield b"x " * 65535 + b"foo " * 5


def cutoffs():
    base = (b" ".join(WORDS) + b" ") * 140
    for extra in (b"", b"foo", b"foo foo", b"a", b"beta alpha", b"FOO x",
                  b"foo z9", b"z9", b"x2", b"z9 x2", b"0z9", b""):
        yield base + extra


def replacements(labels):
    left, right = b" foo bar " * 530, b",beta." * 710
    a = b" ".join(labels[:80])
    b = b" ".join(labels[80:])
    for middle in (a, b, a + b" " + b, b"", a * 2, b, b"foo", b"9foo", a):
        yield left + middle + right


def main():
    long_word = b"foo" + b"a" * 6679 + b"bar"
    labels = tuple(b"p%03d" % i for i in range(160))
    totals = (
        compare(WORDS, small_cases()),
        compare((b"foo",), (b"foo", b"", b"9foo", b"foo" * 1200)),
        compare(WORDS, shifted_edits()),
        compare(WORDS + (long_word,), seams(long_word)),
        compare(WORDS, hostile()),
        compare(WORDS, cutoffs()),
        compare(WORDS + labels, replacements(labels)),
    )
    print("Full replies and saved replies checked", sum(totals), totals)


if __name__ == "__main__":
    main()
