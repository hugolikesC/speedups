"""Deterministic differential and token conservation tests."""

from itertools import product
from random import Random
import re

from candidate import make, _changes


IDENTIFIER = re.compile(rb"\b[A-Za-z_][A-Za-z_0-9]*\b")


def counts(document):
    totals = {}
    for token in IDENTIFIER.findall(document):
        totals[token] = totals.get(token, 0) + 1
    return totals


def direct(vocabulary, k, document):
    totals = counts(document)
    all_ids = range(len(vocabulary))
    return tuple(sorted(all_ids, key=lambda i: (-totals.get(vocabulary[i], 0), i))[:k])


class Stream:
    def __init__(self, vocabulary, k):
        self.vocabulary = vocabulary
        self.k = k
        self.fn = make(vocabulary, k)
        self.saved = []

    def check(self, document):
        got = self.fn(document)
        expected = direct(self.vocabulary, self.k, document)
        if (type(got) is not tuple or any(type(i) is not int for i in got)
                or got != expected):
            raise AssertionError((len(self.saved), self.k, len(document),
                                  document[:80], expected, got))
        self.saved.append((expected, got))

    def finish(self):
        self.fn = None
        for i, (expected, got) in enumerate(self.saved):
            if got != expected:
                raise AssertionError(("saved", i, expected, got))
        return len(self.saved)


def add_counts(target, data):
    for token, amount in counts(data).items():
        target[token] = target.get(token, 0) + amount


def verify_fragments(old, new):
    # Check every identifier, including identifiers outside the vocabulary.
    parts = _changes(old, new)
    if parts is None:
        return None
    removed, added = parts
    left, right = counts(old), counts(new)
    add_counts(left, added)
    add_counts(right, removed)
    if left != right:
        raise AssertionError(("token balance", len(old), len(new)))
    return len(removed) + len(added)


def exercise(name, vocabulary, documents, ks):
    engines = [Stream(vocabulary, k) for k in ks]
    previous = b""
    full = processed = patches = fallback = 0
    for doc in documents:
        for engine in engines:
            engine.check(doc)
        full += len(doc)
        if doc != previous:
            size = verify_fragments(previous, doc)
            if size is None:
                fallback += 1
                processed += len(doc)
            else:
                patches += 1
                processed += size
        previous = doc
    total = sum(engine.finish() for engine in engines)
    print(f"{name:<21}{full:10d}{processed:12d}{patches:9d}{fallback:10d}")
    return total


def small(words):
    full = Stream(words, len(words))
    first = Stream((b"foo",), 1)
    other = Stream(tuple(reversed(words)), 4)
    examples = [b"", b"9foo _foo foo3 foo", b"9foo3\xffFoo\x00foo\xaa_bar",
                b"foo_ foo3a foo_bar 4a9 __ A ab", bytes(range(256)), b""]
    rng = Random(1)
    for length in range(4):
        examples.extend(bytes(chars) for chars in product(b"Aa0_9\x00\xffb", repeat=length))
    examples.extend(rng.randbytes(rng.randrange(200)) for _ in range(128))
    for doc in examples:
        full.check(doc)
        other.check(doc[::-1])
        first.check(doc)
        full.check(bytes(bytearray(doc)))
    return full.finish() + first.finish() + other.finish()


def common(labels):
    lines = [b"item_%d foo\tFoo\x00bar A_7 9foo _0\n" % i for i in range(480)]
    initial = b"".join(lines)
    yield initial
    first = b"_foo " + initial
    yield first
    second = first[:4503] + b"\xfffoo\x00foo3 " + first[4503:]
    yield second
    third = second[:2079] + b"9" + second[2085:9211] + b" bar " + second[9211:]
    yield third
    fourth = b"Foo " + third[57:-109] + b" foo"
    yield fourth
    yield bytes(bytearray(fourth))
    yield initial
    # Change more than 24 scores at once, then remove most of them.
    yield initial[:3000] + b" " + b" ".join(labels) + b" " + initial[3000:]
    yield initial
    yield initial[:-2]


def hostile(long_word):
    left = b"a " * 700
    right = b" foo" * 380
    yield b"foo " * 1024
    yield b"9bar\xff" * 900
    yield b"\x00" * 5000
    yield left + long_word + right
    middle = len(long_word) // 2
    yield left + long_word[:middle] + b"\x00" + long_word[middle:] + right
    yield left + b"9" + long_word + right
    yield left + b"x" + long_word + right
    yield left + long_word + b"_foo" + right
    yield long_word
    yield b"9" + long_word
    yield b"\xff" + long_word
    yield long_word + b"9"
    yield b""
    yield b"foo" * 200
    yield b"\xff" * 514


def seams():
    # Exercise cuts at and around chunk boundaries on both sides of a run.
    for length in (63, 64, 65, 127, 128, 129, 1023, 1024, 1025):
        left = (b"foo " * 400)[:length] + b" "
        right = b" " + (b" bar" * 450)[-max(1400, length):]
        for head, tail in ((left, right), (right, left)):
            for middle in (b"foo", b"9foo", b"9\xfffoo", b"foo_", b"foo_bar",
                           b"foo\x00bar", b"", b"bar", b"foo3"):
                yield head + middle + tail


def embedded(word):
    pad = b" foo Foo " * 440
    for body in (word, b"9" + word, b"9 " + word, word + word,
                 word + b"\xff" + word, word + b"9", b"", word):
        yield pad + body + pad


def edits(options):
    rng = Random(2)
    doc = b" ".join(rng.choices(options, k=930))
    yield doc
    for iteration in range(112):
        for _ in range(1 + iteration % 4):
            pos = rng.randrange(len(doc) + 1)
            drop = rng.randrange(24)
            variants = (b"", rng.choice(options), rng.randbytes(rng.randrange(36)),
                        b" " + rng.choice(options) + b" ", b"9", b"\x00", b"_")
            doc = doc[:pos] + rng.choice(variants) + doc[pos + drop:]
        yield doc


def main():
    words = (b"foo", b"Foo", b"foo3", b"_foo", b"bar", b"a", b"A", b"_",
             b"_0", b"a9", b"aa", b"ab", b"b", b"fo", b"o", b"foo_bar")
    labels = tuple(b"item_%d" % i for i in range(83))
    n = small(words)
    vocabulary = words + labels
    ks = (1, 11, len(vocabulary))
    print("Stream                all bytes   extracted  patches   rebuild")
    n += exercise("Shared text", vocabulary, common(labels), ks)
    n += exercise("Variable edits", vocabulary, edits(vocabulary), ks)
    n += exercise("Token boundaries", vocabulary, seams(), ks)
    medium = b"b" * 2053
    n += exercise("Embedded long runs", words + (medium, medium * 2),
                  embedded(medium), (1, len(words) + 2))
    long_word = b"a" * 131073
    extended = words + (long_word, long_word + b"9", long_word[:65536], long_word[65536:])
    n += exercise("Hostile", extended, hostile(long_word), (1, 5, len(extended)))
    print(f"Verified {n} full replies, including exact types, ties and saved answers")


if __name__ == "__main__":
    main()
