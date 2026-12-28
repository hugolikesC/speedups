"""Direct full-document oracle and deterministic seam checks."""

from itertools import product
from random import Random

from candidate import make, _window


BASE = (b"foo", b"foo3", b"bar", b"Foo", b"_foo", b"foobar",
        b"foo_bar", b"_", b"go", b"a", b"b", b"ab", b"x9", b"x")


def word_byte(z):
    return 65 <= z <= 90 or 97 <= z <= 122 or 48 <= z <= 57 or z == 95


def reference(vocab, document):
    ids = {token: i for i, token in enumerate(vocab)}
    scores = [0] * len(vocab)
    start = 0
    for pos, z in enumerate(document + b"\0"):
        if word_byte(z):
            continue
        if start < pos and not 48 <= document[start] <= 57:
            token = document[start:pos]
            if token in ids:
                scores[ids[token]] += 1
        start = pos + 1
    return tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i)))


def verify(actual, expected, context):
    if (type(actual) is not tuple or any(type(v) is not int for v in actual)
            or actual != expected):
        raise AssertionError((context, expected, actual))


def window_bytes(old, new):
    # Replay the cut selection for diagnostics only. The reply oracle
    # above does not use these bounds or the candidate tokenizer.
    if old == new:
        return 0
    window = _window(old, new)
    if window is None:
        return len(new)
    left, a, b = window
    assert 0 <= left <= a <= len(old) and left <= b <= len(new)
    assert old[:left] == new[:left] and old[a:] == new[b:]
    for doc, right in ((old, a), (new, b)):
        for cut in (left, right):
            if 0 < cut < len(doc):
                assert not (word_byte(doc[cut - 1]) and word_byte(doc[cut]))
    return a + b - 2 * left


def stream(label, vocab, docs):
    sizes = sorted({1, min(5, len(vocab)), len(vocab)})
    engines = [(k, make(vocab, k)) for k in sizes]
    saved = []
    total = selected = versions = 0
    old = b""
    for versions, doc in enumerate(docs, 1):
        expected = reference(vocab, doc)
        for k, fn in engines:
            reply = fn(doc)
            context = label, versions, k
            verify(reply, expected[:k], context)
            saved.append((reply, expected[:k], context))
        selected += window_bytes(old, doc)
        total += len(doc)
        old = doc
    for actual, expected, context in saved:
        verify(actual, expected, context)
    print(label, versions, "versions,", len(saved), "saved replies,",
          selected, "tokenizer bytes per stream vs", total, "full bytes")


def small(rng):
    for size in range(4):
        for row in product(b"a_09.\x00\xff", repeat=size):
            yield bytes(row)
    for _ in range(96):
        yield rng.randbytes(rng.randrange(220))
    yield b"9foo _foo foo3 foo Foo FOO 91bar 0_foo foo\x00foo\xff_"
    yield b""


def seams():
    middle = b" foo bar Foo 7go x9 _foo " * 80
    for part in (b"foo", b"9foo", b"foo3", b"_foo", b"3_foo",
                 b"foo\xffbar", b"foobar", b"foo bar", b"foo_bar", b""):
        yield part + middle + b"foo"
        yield part + middle + b"foo3"
        yield part + middle + b"foo3"
        yield middle + part + middle
    anchor = b"foo" + middle + b"bar"
    for doc in (anchor, b"9" + anchor, anchor, anchor + b"foo",
                anchor, b"_" + anchor, anchor, anchor + b"\x80foo", b""):
        yield doc


def local_edits(vocab, rng):
    doc = b" ".join(vocab) * 6
    yield doc
    options = (b"9", b"_", b" ", b"foo", b"\xff", b"bar ", b"\x00", b"")
    for _ in range(96):
        i = rng.randrange(len(doc) + 1)
        doc = doc[:i] + rng.choice(options) + doc[i + rng.randrange(7):]
        yield doc
    # Change many scores and then undo the batch.
    yield doc + b" " + b" ".join(vocab[5:86])
    yield doc
    yield b"foo " * 512
    yield b""


def interleaved():
    other = BASE[::-1]
    a = make(BASE, 3)
    b = make(other, 4)
    saved = []
    for i in range(16):
        for fn, vocab, k, doc in (
                (a, BASE, 3, b"foo " * 150 + b"bar " * i),
                (b, other, 4, b"Foo " * (160 - i) + b"foo3 " * 19)):
            expected = reference(vocab, doc)[:k]
            saved.append((fn(doc), expected, (i, k)))
            verify(*saved[-1])
    for reply in saved:
        verify(*reply)
    print("interleaved", len(saved), "saved replies")


def main():
    rng = Random(2)
    stream("small", BASE, small(rng))
    stream("one ID", (b"foo",), (b"", b"foo", b"9foo", b"foo " * 120, b""))
    stream("seams", BASE, seams())
    head = b"foo bar foo bar A A B " + b"\xff" * 256
    tail = b"." * 256 + b"Foo foo3 x9"
    stream("ties", BASE + (b"A", b"B"),
           (head + b"a " * i + b"b " * j + tail
            for i, j in product((0, 1, 2, 3, 4, 0), repeat=2)))
    vocab = BASE + tuple(b"item%d" % i for i in range(132))
    stream("local changes", vocab, local_edits(vocab, rng))
    run = b"x" * 140000
    pad = b" " * 420000
    stream("long runs", BASE + (run, run + b"Z"), (
        pad + run, pad + run + b"Z", pad + run, run + pad, b"9" + run + pad,
        run + pad, run[:70000] + b" " + run[70000:] + pad))
    common = b"foo _foo 4foo bar " * 250
    stream("both ends edited", BASE,
           ((b"foo " + common + b" bar") if i % 2 else
            (b"bar " + common + b" foo3") for i in range(16)))
    interleaved()
    print("All immediate and retained replies matched.")


if __name__ == "__main__":
    main()
