"""Deterministic differential checks for complete byte snapshots."""

from itertools import product
from random import Random

from candidate import make


def ordered(vocab, text):
    counts = {}
    start = None
    for i, b in enumerate(text + b" "):
        if 65 <= b <= 90 or 97 <= b <= 122 or b == 95 or 48 <= b <= 57:
            if start is None:
                start = i
        elif start is not None:
            if not 48 <= text[start] <= 57:
                word = text[start:i]
                counts[word] = counts.get(word, 0) + 1
            start = None
    return tuple(sorted(range(len(vocab)), key=lambda i: (-counts.get(vocab[i], 0), i)))


def check(name, vocab, docs):
    sizes = sorted({1, max(1, len(vocab) // 3), len(vocab)})
    streams = [(k, make(vocab, k)) for k in sizes]
    other = vocab[::-1]
    reverse = make(other, len(other))
    saved = []

    def expect(i, engine, doc, wanted):
        result = engine(doc)
        if (type(result) is not tuple or any(type(n) is not int for n in result)
                or result != wanted):
            raise AssertionError((name, i, len(doc), result, wanted))
        saved.append((result, wanted))

    for i, doc in enumerate(docs):
        order = ordered(vocab, doc)
        for k, stream in streams:
            expect(i, stream, doc, order[:k])
        back = docs[-1 - i]
        expect(i, reverse, back, ordered(other, back))
    del streams, stream, reverse
    for result, wanted in saved:
        if result != wanted:
            raise AssertionError((name, "retained reply", result, wanted))
    print(name, len(docs), "versions", len(saved), "answers checked and retained")


def edits(seed):
    rng = Random(seed)
    pieces = (b"a", b"1", b"_", b"foo", b"\xff", b" bar ", b"\x00", b" ", b"_A7")
    doc = b"a b\xfffoo9 bar _A7 " * 28
    for i in range(150):
        if i and i % 37 == 0:
            doc = rng.randbytes(rng.randrange(120, 650))
        start = rng.choice((0, len(doc), rng.randrange(len(doc) + 1)))
        stop = start + rng.randrange(13)
        insert = rng.choice(pieces) if i % 3 else rng.randbytes(rng.randrange(16))
        doc = doc[:start] + insert + doc[stop:]
        yield doc
        if i % 17 == 0:
            yield bytes(bytearray(doc))


def main():
    vocab = (b"foo", b"a", b"A", b"bar", b"b", b"_foo", b"foo3", b"_", b"_A7",
             b"foo9", b"_0", b"aA", b"foo_bar", b"foobar", b"aa", b"foo0")
    tiny = [bytes(s) for n in range(5) for s in product(b"aA0_ \xff", repeat=n)]
    tiny.extend((bytes(range(256)), b"9foo _foo foo3 foo", b"1_foo foo0\0foo_\x80bar", b"", b""))
    check("short", vocab, tiny)

    base = b"foo bar aa foo9 _A7 _ a A b " * 12
    changes = [base, base]
    for p in range(0, len(base) + 1, 5):
        for s in (b"0", b"_", b" ", b"\xfe"):
            changes.extend((base[:p] + s + base[p:], base))
    changes.extend((base[:191], base[:192], base[:193], base[:192], base[2:], base, b""))
    check("shared", vocab, changes)

    long = b"a" * 2048
    fixed = b" a foo bar " * 60
    middles = (long, b"9" + long, long, long + b"_", long[:800] + b" " + long[800:],
               long, b"foo9bar", b"foo\x80bar", b"foo_bar", b"foobar", b"", b"9foo")
    hostile = [fixed + m + fixed for m in middles]
    for j in range(16):
        hostile.extend((b"", long, b"7" + long, b"a " * (145 + j), b"\x80bar " * 67))
    # Enough shared text to repair even a seam in the middle of a long run.
    pad = b"foo " * 930
    hostile.extend(pad + m + pad for m in middles[:6])
    check("hostile", vocab + (long, long[:800], long[800:], long + b"_"), hostile)
    check("one ID", (b"a",), hostile[:18] + [b"a", b"b", b""])

    wide = tuple(b"item%d" % i for i in range(96))
    pad = b"foo a bar " * 150
    chunks = [wide[:42], wide[42:84], wide[84:] * 4, wide[::-1], (), wide[:42]]
    check("batches", wide + vocab, [pad + b" ".join(c) + pad for c in chunks])
    for seed in (1, 2):
        check("mixed " + str(seed), vocab, list(edits(seed)))
    print("PASS")


if __name__ == "__main__":
    main()
