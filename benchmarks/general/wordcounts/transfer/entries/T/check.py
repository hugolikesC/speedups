"""Small deterministic differential tests for complete byte snapshots."""

from random import Random

from candidate import make


def oracle(vocabulary, data):
    ids = {word: i for i, word in enumerate(vocabulary)}
    counts = [0] * len(vocabulary)
    start = None
    for j, value in enumerate(data + b"\0"):
        if (65 <= value <= 90 or 97 <= value <= 122
                or value == 95 or 48 <= value <= 57):
            if start is None:
                start = j
        elif start is not None:
            if not 48 <= data[start] <= 57:
                i = ids.get(data[start:j])
                if i is not None:
                    counts[i] += 1
            start = None
    return counts, tuple(sorted(range(len(counts)), key=lambda i: (-counts[i], i)))


def check(name, vocabulary, documents):
    size = len(vocabulary)
    engines = [(k, make(vocabulary, k)) for k in sorted({1, (size + 1) // 2, size})]
    other = make(vocabulary[::-1], 1)
    saved = []
    for j, data in enumerate(documents):
        counts, order = oracle(vocabulary, data)
        # Different ID order and document stream, interleaved with the main calls.
        alternate = b"foo bar bar" if j % 2 else b"Foo _9"
        references = [(other, alternate, oracle(vocabulary[::-1], alternate)[1][:1])]
        for k, fn in engines:
            references.append((fn, data, order[:k]))
        for engine, snapshot, expected in references:
            got = engine(snapshot)
            if (type(got) is not tuple or any(type(i) is not int for i in got)
                    or got != expected):
                raise AssertionError((name, j, got, expected))
            saved.append((got, expected))
            if engine is not other:
                assert len(engine.fragments) <= 16
                for p, s, left, right, _ in engine.fragments:
                    assert left <= p and right <= s and p + s <= len(data)
                    assert len(data) - left - right <= 512
                for i, count in enumerate(counts):
                    if i - engine.keys.get(i, i) != size * count:
                        raise AssertionError((name, j, "wrong count", i, count))
    del engines, other, references, fn, engine
    for got, expected in saved:
        if got != expected:
            raise AssertionError((name, "saved answer", got, expected))
    print(name, len(saved), "replies checked and retained")
    return len(saved)


def local_changes():
    left, right = b"foo bar " * 512 + b"f", b"oo " + b"bar foo " * 512
    for middle in (b"", b"", b" ", b"\xff", b"9", b"_foo", b"\0bar ",
                   b"foo bar " * 12, b" ", b"", b"\x80\x80"):
        yield left + middle + right
    base = left + right
    for addition in (b"9", b"foo", b"\x80", b" foo3", b""):
        yield addition + base
        yield base + addition
    yield b""
    yield base


def sparse_changes():
    text = bytearray(b"foo bar " * 1400)
    yield bytes(text)
    for tokens in ((b"bar", b"9ab", b"foo"), (b"foo", b"bar", b"Foo"),
                   (b"\0aa", b"f a", b"foo"), (b"Foo", b"Foo", b"bar")):
        for position, token in zip((112, 5800, 10912), tokens):
            text[position:position + 3] = token
        yield bytes(text)
    for position in range(0, len(text), 191):
        text[position] = 255
    yield bytes(text)


def hard_runs():
    edges = b"bar foo " * 512
    left, right = b"A" + b"a" * 2047, b"b" * 2048
    for middle in (b"", b" ", b"9", b"\xff", b"", b"\0foo", b"\0foo "):
        yield edges + left + middle + right + edges
    for prefix in (b"9", b"", b"\xff", b"foo "):
        yield edges + prefix + left + right + edges
    yield edges + b"9" + b"a" * 9000 + b"foo" + edges
    yield edges + b"9" + b"a" * 9000 + b" foo" + edges


def edits(rng, words):
    data = b"foo,bar\x80a0 9foo _9. " * 145
    yield data
    for _ in range(180):
        start = rng.randrange(len(data) + 1)
        width = rng.choice((0, 1, 2, 5, 12, 36))
        replacement = rng.choice(words + (b"", b"\xff", b"123", b" ", rng.randbytes(12)))
        data = data[:start] + replacement + data[start + width:]
        yield data
        if rng.randrange(10) == 0:
            yield bytes(bytearray(data))


def main():
    rng = Random(1)
    words = (b"foo", b"Foo", b"f", b"oo", b"bar", b"foo3", b"_foo", b"_9",
             b"foo_bar", b"barfoo", b"A", b"a", b"b", b"_", b"a0", b"ab")
    tiny = [b"", b"9foo _foo foo3 foo", b"\xfffoo\x80Foo", b"0_foo 9a0",
            bytes(range(256)), bytes(reversed(range(256)))]
    tiny.extend(rng.randbytes(n) for n in range(100))
    total = check("single entry", (b"foo",), tiny)
    total += check("arbitrary bytes", words, tiny)
    total += check("shared ends", words, local_changes())
    total += check("distant changes", words, sparse_changes())
    total += check("oversized runs", words, hard_runs())
    a, b = b"A" + b"a" * 2047, b"b" * 2048
    total += check("long vocabulary", words + (a, b, a + b), hard_runs())
    total += check("mixed splices", words, edits(rng, words))
    many = tuple(b"tag_" + str(i).encode() for i in range(100))
    flank = b"tag_7 " * 1200
    docs = (flank + b" ".join(tokens) + b" " + flank
            for tokens in (many, many[::-1], many[40:], many[:40], (), many))
    total += check("many score changes", many, docs)
    hostile = [b"foo " * 1800, b"bar." * 1800, b"9foo " * 400, b"", b"_ " * 780]
    hostile.extend(rng.randbytes(4500) for _ in range(12))
    total += check("unrelated versions", words, hostile)
    print("PASS", total, "replies")


if __name__ == "__main__":
    main()
