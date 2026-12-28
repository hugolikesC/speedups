"""Independent full ranking oracle and small, deterministic stream checks."""

from collections import Counter
from random import Random

from candidate import make, _window


def word_byte(b):
    return 65 <= b <= 90 or 97 <= b <= 122 or b == 95 or 48 <= b <= 57


def inventory(data):
    totals = {}
    start = None
    for pos, b in enumerate(data):
        if word_byte(b):
            if start is None:
                start = pos
        elif start is not None:
            if not 48 <= data[start] <= 57:
                token = data[start:pos]
                totals[token] = totals.get(token, 0) + 1
            start = None
    if start is not None and not 48 <= data[start] <= 57:
        token = data[start:]
        totals[token] = totals.get(token, 0) + 1
    return totals


def oracle(vocab, k, data):
    totals = inventory(data)
    order = sorted(range(len(vocab)), key=lambda i: (-totals.get(vocab[i], 0), i))
    return tuple(order[:k])


def checked(fn, vocab, k, data):
    want = oracle(vocab, k, data)
    got = fn(data)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == want, (k, len(data), data[:64], got, want)
    return got, want


def exercise(vocab, docs, sizes):
    for k in sizes:
        fn = make(vocab, k)
        saved = [checked(fn, vocab, k, doc) for doc in docs]
        del fn
        for got, want in saved:
            assert got == want


def count_input(label, docs):
    # Audit the window separately. These counts describe only the byte
    # lengths supplied to the tokenizer, never total work or elapsed time.
    total = changed = scanned = windows = same = 0
    old = None
    for data in docs:
        total += len(data)
        if old == data:
            same += 1
            continue
        changed += len(data)
        parts = None if old is None else _window(old, data)
        if parts is None:
            scanned += len(data)
        else:
            before, after = parts
            assert (Counter(inventory(old)) + Counter(inventory(after)) ==
                    Counter(inventory(data)) + Counter(inventory(before)))
            scanned += len(before) + len(after)
            windows += 1
        old = data
    print(label, "snapshots", len(docs), "unchanged", same, "windows", windows,
          "full bytes", total, "after repeat check", changed, "tokenizer bytes", scanned)



def small(vocab):
    docs = [b"", b"", b"9foo _foo foo3 foo", b"foo Foo Foo", b"42bar",
            b"foo\0Foo\x80foo\xff", bytes(range(256)), b"0" * 1000 + b"foo"]
    docs.extend(b"foo" + bytes([i]) + b"bar 1" + bytes([i]) + b"Foo" for i in range(256))
    rng = Random(1)
    docs.extend(rng.randbytes(rng.randrange(100)) for _ in range(160))
    docs.extend(b" ".join(rng.choices(vocab, k=i % 20)) for i in range(50))
    exercise(vocab, docs, (1, 5, len(vocab)))
    exercise((b"_",), docs[:40], (1,))
    wide = b"bar " * 70000 + b"foo " * 5000
    exercise(vocab, [wide, wide[4:], b"", b"foo"], (2,))


def interleave(vocab):
    other = vocab[::-1]
    a, b = make(vocab, 3), make(other, len(other))
    saved = []
    for i in range(48):
        doc = (b"foo " * (300 + i)) + (b"X0 " * (345 - i))
        saved.append(checked(a, vocab, 3, doc))
        saved.append(checked(b, other, len(other), doc[::-1] if i % 2 else doc))
        saved.append(checked(a, vocab, 3, bytes(bytearray(doc))))
    del a, b
    assert all(got == want for got, want in saved)


def shared(vocab):
    rng = Random(2)
    data = (b"foo _foo foo3 bar Foo 99foo ! _x\xff" * 320)
    docs = [data]
    for i in range(60):
        pos = (0, len(data), rng.randrange(len(data)))[i % 3]
        if pos == len(data) and i % 2:
            pos -= 6
        stop = pos + (0, 4, 1, 10, 3)[i % 5]
        edit = (b"9", b" ", b"foo bar", b"", b"\xffX0_", b"Foo " * 37)[i % 6]
        data = data[:pos] + edit + data[stop:]
        docs.append(data)
    exercise(vocab, docs, (1, 7, len(vocab)))
    count_input("shifted edits", docs)


def seams(vocab):
    long = b"Q" * 4097
    words = vocab + (long, long + b"X", long[:2048], long[2048:], b"Q")
    left, right = b"! " * 1527, b"\xff\n" * 1300
    middles = [b"foo bar", b"foobar", b"9foobar", b"foo\xffbar", b"foo0bar",
               b"foo", b"f oo", b"foo3", b"", long, long + b"X", b"0" + long,
               long[:2048] + b" " + long[2048:], long, long + b"\0bar", b"bar"]
    docs = [left + part + right for part in middles]
    docs += [b"7" + long, long, long + b"X", long, long * 2, b"", b"foo"]
    docs += [b"_" * n + b"foo" for n in (508, 509, 510, 1024, 1023, 511)]
    # Both edges differ. The proposed interior position matches only
    # the first 64 bytes, and its incorrect use would hide a new winner.
    anchor = b"1234" * 16
    docs += [b"!" * 256 + anchor + b"foo " * 1968,
             b"?" * 256 + anchor + b"bar " * 1968]
    exercise(words, docs, (1, 4, len(words)))


def sliding(vocab):
    rows = [b"%d:" % i + vocab[i % len(vocab)] + b" 9foo " +
            vocab[(i // 11) % len(vocab)] + b"\xff" for i in range(640)]
    docs = [b"".join(rows[start:start + 500 + j % 3])[j % 4:]
            for j, start in enumerate((0, 1, 4, 8, 6, 9, 12, 10, 7, 5, 4, 1))]
    exercise(vocab, docs, (1, 5, len(vocab)))
    count_input("sliding windows", docs)


def turnover():
    words = tuple(b"v%d" % i for i in range(144))
    margin = b". " * 850
    batches = [words[i:] for i in range(36)]
    batches += [words, words[80:], words[:50] * 2, (), words[::-1], words[:1]]
    batches += [words + (words[i],) * (i % 5 + 1) for i in range(140, 12, -5)]
    docs = [margin + b" ".join(rows) + margin for rows in batches]
    exercise(words, docs, (1, 5, 37, 143, 144))
    # Also verify the internal reserve and every score, including losers.
    fn = make(words, 5)
    for doc in docs:
        checked(fn, words, 5, doc)
        counts = inventory(doc)
        keys = [i - len(words) * counts.get(w, 0) for i, w in enumerate(words)]
        assert fn.keys == {i: key for i, key in enumerate(keys) if key < 0}
        assert fn.front == sorted(key for key in keys if key <= fn.cut)
        assert 5 <= len(fn.front) <= fn.keep


def mixed(vocab):
    rng = Random(1)
    data = b"\x00".join(rng.choices(vocab, k=620))
    docs = [data]
    for _ in range(220):
        pos = rng.randrange(len(data) + 1)
        raw = rng.randbytes(rng.randrange(32))
        add = rng.choice((b"", b"9", b"_", b" ", raw, rng.choice(vocab), raw + b" foo "))
        data = data[:pos] + add + data[pos + rng.randrange(14):]
        docs.append(data)
    exercise(vocab, docs, (1, 8, len(vocab)))


def hostile(vocab):
    docs = []
    for i in range(10):
        docs.append(b"foo 7foo _x _9 " * (355 + i) + b"bar")
        docs.append(b"\xff" + b"bar\0Foo 9bar!!" * (390 - i) + b"9")
    exercise(vocab, docs, (1, 6, len(vocab)))
    count_input("complete rewrites", docs)


if __name__ == "__main__":
    vocab = (b"foo", b"_foo", b"foo3", b"Foo", b"bar", b"foobar", b"_",
             b"f", b"oo", b"x", b"X0", b"_9", b"B", b"A", b"f0", b"_x")
    small(vocab)
    interleave(vocab)
    shared(vocab)
    seams(vocab)
    sliding(vocab)
    turnover()
    mixed(vocab)
    hostile(vocab)
    print("all replies matched")
