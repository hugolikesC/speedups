"""Compare every complete answer with an independent byte-at-a-time scan."""

from itertools import product
from random import Random

from candidate import make, _window


WORDS = (b"foo", b"_foo", b"foo3", b"bar", b"foobar", b"_3_", b"Foo",
         b"_", b"a", b"A", b"ba", b"b", b"x_", b"__a", b"aa", b"foo_bar")


def word_byte(c):
    return 65 <= c <= 90 or 97 <= c <= 122 or c == 95 or 48 <= c <= 57


def oracle(vocabulary, k, data):
    counter = {}
    start = 0
    for end, c in enumerate(data + b"\xff"):
        if word_byte(c):
            continue
        if start < end and not 48 <= data[start] <= 57:
            token = data[start:end]
            counter[token] = counter.get(token, 0) + 1
        start = end + 1
    totals = [counter.get(token, 0) for token in vocabulary]
    return tuple(sorted(range(len(totals)), key=lambda i: (-totals[i], i))[:k])


def extraction(old, new, cuts):
    """Separately check the cuts and count bytes offered to tokenization."""
    if new == old:
        return cuts, 0, 0
    window = _window(old, new, cuts) if old else None
    if window is None:
        return None, 0, len(new)
    lo, right = window
    a, b = len(old) - right, len(new) - right
    assert 0 <= lo <= a <= len(old) and lo <= b <= len(new)
    assert old[:lo] == new[:lo] and old[a:] == new[b:]
    assert lo == 0 or not word_byte(old[lo - 1])
    assert a == len(old) or not word_byte(old[a])
    return window, 1, (a - lo) + (b - lo)


def run(label, vocabulary, docs, ks, *, report=False):
    # Each stream sees a different ID order. Advance them one call at a time.
    cases = []
    for j, k in enumerate(ks):
        words = vocabulary[j:] + vocabulary[:j]
        cases.append((words, k, make(words, k)))
    old = cuts = None
    local = reused = extracted = full = 0
    saved = []
    for step, data in enumerate(docs):
        last = cuts
        cuts, windows, size = extraction(old, data, cuts)
        if windows and cuts is last:
            reused += 1
        local += windows
        extracted += size
        full += len(data)
        for words, k, fn in cases:
            expected = oracle(words, k, data)
            answer = fn(data)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected, (label, step, k, data[:80], answer, expected)
            if step < 4 or step % 31 == 0:
                saved.append((answer, expected))
        old = data
    del cases, fn
    for answer, expected in saved:
        assert answer == expected
    if report:
        print(f"{label}   {step+1} snapshots   {local} local windows   "
              f"{reused} reused cuts   "
              f"{extracted} extraction bytes   {full} full bytes")
    return local


def small():
    docs = [b"", b"", b"9foo _foo foo3 foo", b"9foo", b"foo9_foo",
            b"foo\x00Foo\x80foo!bar\n___\xff", bytes(range(256)), b"ooo",
            b"foo foo foo Foo", b"Foo foo", b"_", b""]
    run("one token", (b"foo",), docs, (1,))
    run("examples", WORDS, docs, (1, 3, len(WORDS)))
    alphabet = b"aA0_!\xff"
    strings = (bytes(s) for n in range(5) for s in product(alphabet, repeat=n))
    run("short exhaustive", WORDS, strings, (1, len(WORDS)))
    rng = Random(1)
    strings = (rng.randbytes(rng.randrange(190)) for _ in range(144))
    run("arbitrary bytes", WORDS, strings, (1, 5, len(WORDS)))


def local_edits():
    base = b"foo Foo _foo foo3 bar _3_ 9foo\n" * 22
    replacements = (b"", b" ", b"\xff", b"9", b"bar", b"_", b"\x00foo\x80")
    docs = [base]
    for i in range(1, 41):
        p = (i * 67) % len(base)
        docs.append(base[:p] + replacements[i % 7] + base[p + i % 5:])
    # The moving edit wraps to the opposite end three times. Step 36 repeats.
    assert run("local edits", WORDS, docs, (1, 6, len(WORDS)), report=True) == 36
    left, right = b"bar foo " * 41, b" Foo a " * 40
    middle = [b"foo bar", b"foobar", b"foo_bar", b"foo\xffbar", b"9foo3bar",
              b"foo3 bar", b"\x009foo3\x00bar", b"_foo", b"_ foo", b"",
              b"\t\n", b"9", b"3a", b"a", b"a", b"foo3", b"foo34"]
    run("split and join", WORDS, [left + m + right for m in middle],
        (1, 2, 7, len(WORDS)), report=True)
    field = [b"foo", b"bar", b"", b"9foo", b"Foo", b"_"]
    short = [b"foo bar " * 12 + w + b" Foo bar" * 12 for w in field]
    assert run("short field", WORDS, short, (1, 2, len(WORDS)), report=True) == 5
    for n in (95, 96, 97, 255, 256, 257, 4095, 4096, 4097):
        text = (b"foo bar.ba Foo\x00" * (n // 15 + 1))[:n]
        positions = (0, 1, 23, 24, n // 2, n - 24, n - 1, n)
        docs = [text]
        for pos in positions:
            docs.extend((text[:pos] + b"_3_" + text[pos:], text))
        docs.extend((text + b"9", b"Foo " + text, b"", text))
        run(("threshold", n), WORDS, docs, (1, len(WORDS)))


def long_runs():
    long = b"a" * 6000
    words = WORDS + (long, long + b"b", long[:3000], b"b" + long)
    inner = [long, long + b"b", b"8" + long, b"b" + long,
             long[:3000] + b" " + long[3000:], long,
             long[:3500] + b"_" + long[3500:], long + b"\x80foo", b""]
    run("single run", words, inner, (1, 4, len(words)))
    docs = [b"foo " * 2400 + m + b" Foo" * 2400 for m in inner]
    assert run("long seam", words, docs, (1, 4, len(words))) > 0


def rank_changes():
    vocabulary = tuple(f"word{i}".encode() for i in range(80))
    a = b" ".join(vocabulary[:40])
    b = b" ".join(vocabulary[40:])
    fixed = b" (unknown) " * 90
    docs = [fixed + m + fixed for m in (a, b, b"", a, a + b" " + b, b, a, b)]
    assert run("many deltas", vocabulary, docs, (1, 20, 40, 65, 80)) == 7
    rng = Random(2)
    pieces = vocabulary + (b"_", b"9word0", b" ", b"\xff", b"\x00", b"")
    doc = b" ".join(rng.choices(pieces, k=112))
    docs = [doc]
    for _ in range(256):
        p = rng.randrange(len(doc) + 1)
        change = b" ".join(rng.choices(pieces, k=rng.randrange(4)))
        doc = doc[:p] + change + doc[p + rng.randrange(14):]
        docs.append(doc)
        if rng.randrange(8) == 0:
            docs.append(bytes(bytearray(doc)))
    run("random splices", vocabulary, docs, (1, 3, 48, 80))


def hostile():
    # The retained interior is large but both anchors are invalidated.
    core = b"foo bar 9foo " * 120
    docs = [(b"foo " + core + b" Foo" if i % 2 else b"bar " + core + b" bar")
            for i in range(24)]
    assert run("both ends", WORDS, docs, (1, 5, len(WORDS)), report=True) == 0


if __name__ == "__main__":
    small()
    local_edits()
    long_runs()
    rank_changes()
    hostile()
    print("All checks passed")
