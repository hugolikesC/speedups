"""Check every version against full token extraction and fresh stable sorting."""

from random import Random
import re

from candidate import make


def oracle(vocabulary, k, document):
    totals = {}
    for word in re.findall(rb"[A-Za-z0-9_]+", document):
        if not 48 <= word[0] <= 57:
            totals[word] = totals.get(word, 0) + 1
    scores = [totals.get(token, 0) for token in vocabulary]
    return tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])


def compare(actual, expected, where):
    if type(actual) is not tuple or any(type(i) is not int for i in actual):
        raise AssertionError((where, "wrong answer type"))
    if actual != expected:
        raise AssertionError((where, actual, expected))


def check(name, vocabulary, documents):
    # Interleave three independent streams with different sizes and ID orders.
    specs = [(vocabulary, 1), (vocabulary[::-1], max(1, len(vocabulary) // 3)),
             (vocabulary, len(vocabulary))]
    engines = [(make(v, k), v, k) for v, k in specs]
    saved = []
    for step, text in enumerate(documents):
        for i, (rank, words, k) in enumerate(engines):
            doc = text if i != 1 else documents[-step-1]
            expected = oracle(words, k, doc)
            actual = rank(doc)
            where = name, step, i
            compare(actual, expected, where)
            saved.append((actual, expected, where))
    for triple in saved:
        compare(*triple)
    print(name, len(documents), "versions,", len(saved), "rechecked replies")


def common():
    rows = [b"Y " + (b"foo a X b Foo _foo foo3 " * 13) +
            b"part" + str(i % 12).encode() + b" X" for i in range(72)]
    text = b"\n".join(rows)
    seam = text.index(b"X\nY", len(text) // 3) + 1
    fused = text[:seam] + text[seam+1:]
    moved = b"\n".join(rows[:1] + rows[28:] + rows[1:28])
    extra = b"\n".join(rows[:4] + rows[18:21] + rows[4:])
    return [text, text, fused, text, moved, extra, extra.replace(b"foo", b"9foo", 1),
            b"a a a " + extra, extra + b"foo", extra + b" foo", text,
            text.replace(b"\n", b"\xff"), text, text[::-1], text]


def shifting(seed):
    rng = Random(seed)
    text = (b"a a b foo Foo foo3 _foo X Y " * 420)
    versions = [text]
    for _ in range(24):
        i = rng.randrange(len(text))
        width = rng.randrange(12)
        insert = rng.choice((b"", b"9", b"\x00", b"_foo", b"\x80a b ", b"a" * 100))
        text = text[:i] + insert + text[i+width:]
        versions.append(text)
    return versions


def main():
    words = (b"foo", b"_foo", b"foo3", b"Foo", b"X", b"Y", b"XY",
             b"a", b"b", b"_", b"fooY", b"a9", b"never")
    words += tuple(b"part" + str(i).encode() for i in range(12))
    check("Boundaries", words, [b"", b"9foo _foo foo3 foo", b"9foo", b"foo", b"",
          b"foo\xffFoo\xf0_foo", b"_ 0_ _9 9_ a9 9a", b"a a b b"] +
          [b"9foo" + bytes([i]) + b"foo" for i in range(256)])
    check("Single entry", (b"x",), [b"", b"x", b"9x", b"x " * 3000, b"x\x00"])
    check("Shared rows", words, common())
    check("Shifts", words, shifting(1) + shifting(2))

    # Change many ranks in a single fragment, including entries near the cutoff.
    vocabulary = tuple(b"item" + str(i).encode() for i in range(96))
    rows = [b" ".join(vocabulary[::3])] * 60
    bulk = []
    for values in (vocabulary[1::3], vocabulary[2::3], vocabulary, (), vocabulary[::3]):
        rows[22] = b" ".join(values)
        bulk.append(b"\x00".join(rows))
    check("Bulk changes", vocabulary, bulk)
    long = b"Z" * 8193
    fields = words + (long, long[:4096], long[4096:], long + b"x")
    check("Long runs", fields, [long, b"9" + long, long + b"x", long + b" x",
          long[:4096] + b"\xff" + long[4096:], long, long + b"\xff" + long, b""])
    check("Wide counts", words, [b"a " * 65535 + b"b " * 65536,
          b"a " * 65537 + b"b " * 65536, b"b " * 65537 + b"a " * 65537])

    rng = Random(2)
    arbitrary = [bytes(rng.randrange(256) for _ in range(rng.randrange(100)))
                 for _ in range(96)]
    check("Arbitrary bytes", words, arbitrary)
    hostile = [(b"a 9foo " if i % 2 else b"b Foo ") * 1600 +
               bytes(rng.randrange(256) for _ in range(80)) for i in range(16)]
    check("Full churn", words, hostile + [b"", b"\xff" * 10000, bytes(range(256)) * 40])


if __name__ == "__main__":
    main()
