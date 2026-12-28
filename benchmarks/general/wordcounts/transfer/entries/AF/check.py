"""Independent full scans and targeted partition checks."""

from collections import Counter
from itertools import product
from random import Random

from candidate import make, _marker, _partition, _residuals


def scan(document):
    """Count maximal valid identifiers with an explicit byte scanner."""
    words = Counter()
    start = None
    for j, b in enumerate(document + b" "):
        if 48 <= b <= 57 or 65 <= b <= 90 or 97 <= b <= 122 or b == 95:
            if start is None:
                start = j
        elif start is not None:
            if not 48 <= document[start] <= 57:
                words[document[start:j]] += 1
            start = None
    return words


def expect(vocab, counts):
    return tuple(sorted(range(len(vocab)), key=lambda i: (-counts[vocab[i]], i)))


def check_reply(actual, expected):
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected, (actual, expected)


def replay(label, vocab, docs):
    k = max(1, len(vocab) // 3)
    engines = ((make(vocab, 1), 1), (make(vocab, k), k),
               (make(vocab, len(vocab)), len(vocab)))
    other = vocab[::-1]
    reverse = make(other, len(other))
    saved = []
    previous = b""
    for doc in docs:
        order = expect(vocab, scan(doc))
        for rank, length in engines:
            reply = rank(doc)
            check_reply(reply, order[:length])
            saved.append((reply, order[:length]))
        # A different vocabulary, one version behind the first three engines.
        reply = reverse(previous)
        wanted = expect(other, scan(previous))
        check_reply(reply, wanted)
        saved.append((reply, wanted))
        repeat = engines[-1][0](bytes(bytearray(doc)))
        check_reply(repeat, order)
        saved.append((repeat, order))
        previous = doc
    for old, wanted in reversed(saved):
        check_reply(old, wanted)
    print(label, "checked and revisited", len(saved), "replies")


def cancellation(old, new, anchor):
    assert anchor is not None
    a = _partition(old, anchor)
    b = _partition(new, anchor)
    assert a is not None and b is not None
    result = _residuals(a, b, anchor, len(new) * 2 // 3)
    assert result is not None
    removed, added = result
    assert scan(old) + scan(added) == scan(new) + scan(removed)
    return len(removed), len(added)


def seams():
    # The marker may contain token bytes. Adjacent copies give empty pieces.
    for anchor in (b"\xff", b"2a.", b"oo ", b" a-b_", b"__", b"!!"):
        anchor += b"\x00"
        chunks = (b"foo." * 53 + b"f", b"9" * 187, b"_" * 199 + b"\x80")
        x, y, z = chunks
        first = anchor.join([x, y, z, x, b"", x, y] * 5 + [b"foo"])
        second = anchor.join([z, x, y, x, x, b"", y] * 5 + [b"foo"])
        assert cancellation(first, second, anchor) == (0, 0)
        third = anchor.join([x, y, z, x, b"", x, y] * 4 + [y, y, z, b"9foo"])
        cancellation(first, third, anchor)
    print("checked 12 complete multiset identities")


def edited():
    words = tuple(f"item_{i}".encode() for i in range(96))
    rows = tuple(b" ".join(words[(13 * i + 7 * j) % len(words)]
                           for j in range(14 + i % 22)) + b"\n" for i in range(90))
    original = b"".join(rows)
    moved = b"".join(rows[40:70] + rows[:40] + rows[70:])
    shifted = b"item_0 " + moved[:511] + b"xx9" + moved[511:]
    anchor = _marker(original)
    for doc in (moved, shifted):
        removed, added = cancellation(original, doc, anchor)
        print("movement", len(original), "to", len(doc),
              "bytes, residuals", removed, "and", added)
    docs = [original, moved, shifted, original, original, moved, moved + rows[5]]
    rng = Random(1)
    current = docs[-1]
    for _ in range(40):
        at = rng.randrange(len(current))
        insert = rng.choice((b"", b"_", b"0", b" item_1 ", b"\n", b"\xff",
                             b"item_0" * 4, b" ".join(words[::3])))
        current = current[:at] + insert + current[at + rng.randrange(10):]
        docs.append(current)
    docs.extend((original, b"", b"item_0", shifted))
    # Make both a single ID and a large group cross zero in both directions.
    rare = tuple(f"extra_{i}".encode() for i in range(80))
    docs.extend((original, original + rare[0], original,
                 original + b" ".join(rare), original))
    replay("moves, shifts and edits", words + rare, docs)


def large_runs():
    long_word = b"x1_" * 1600
    words = (long_word, b"foo" + long_word, b"foo", b"foo9", b"X", b"_")
    prefix = b"X foo9.foo " * 1300
    tail = b"_ X " * 2200
    docs = [prefix + bridge + tail for bridge in (
        b"foo " + long_word, b"foo" + long_word, b"9" + long_word,
        long_word[:2037] + b"." + long_word[2037:], long_word, b"",
        b"foo\xff" + long_word)]
    docs.extend((long_word, long_word + b"9", b"0" + long_word, long_word,
                 b"X " * 65536, b"X " * 65535 + b"_ ", b"", b"_"))
    replay("long runs, joins and large counts", words, docs)


def hostile():
    assert _marker(b"x" * 8192) is None
    assert _partition(b"a " * 2048, b" ") is None
    a = _partition((b"x" * 199 + b".") * 20, b".")
    b = _partition((b"y" * 199 + b".") * 20, b".")
    assert _residuals(a, b, b".", 4000) is None
    rng = Random(2)
    words = tuple(f"v_{j}".encode() for j in range(72))
    docs = [b" ".join(rng.choice(words) for _ in range(1320)) for _ in range(8)]
    docs += [b"9foo" * 1540, b"*" * 6030, bytes(range(256)) * 24, docs[0]]
    replay("unrelated replacements", words, docs)


def main():
    words = (b"foo", b"_foo", b"foo3", b"a", b"a1", b"A", b"_", b"aa", b"a_a")
    sample = b"9foo _foo foo3 foo"
    check_reply(make(words, 4)(sample), (0, 1, 2, 3))
    replay("single ID", (b"a",), (b"", b"a", b"1a", b"a a", b"\x80"))
    tiny = [bytes(t) for n in range(4) for t in product(b"aA1_ \x80", repeat=n)]
    rng = Random(1)
    tiny.extend(rng.randbytes(rng.randrange(100)) for _ in range(100))
    tiny.extend((bytes(range(256)), sample, sample, b"foo foo3.foo3\xff_foo"))
    replay("short bytes", words, tiny)
    seams()
    edited()
    large_runs()
    hostile()


if __name__ == "__main__":
    main()
