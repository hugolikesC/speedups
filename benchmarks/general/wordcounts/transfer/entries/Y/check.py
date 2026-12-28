"""Small differential checks and accounting of text passed to token extraction."""

from itertools import product
from random import Random

from candidate import _cancel, _changes, make


def scan(data):
    """Independent byte-at-a-time tokenizer."""
    counts = {}
    start = -1
    for pos, c in enumerate(data + b"\0"):
        if 65 <= c <= 90 or 97 <= c <= 122 or c == 95 or 48 <= c <= 57:
            if start < 0:
                start = pos
        elif start >= 0:
            if not 48 <= data[start] <= 57:
                word = data[start:pos]
                counts[word] = counts.get(word, 0) + 1
            start = -1
    return counts


def combine(a, b):
    counts = a.copy()
    for token, count in b.items():
        counts[token] = counts.get(token, 0) + count
    return counts


def check_delta(old, new, removed, inserted):
    if combine(old, scan(inserted)) != combine(new, scan(removed)):
        raise AssertionError("piece cancellation changed the token multiset")


class Trial:
    def __init__(self, vocab, k):
        self.vocab = vocab
        self.k = k
        self.fn = make(vocab, k)
        self.saved = []

    def run(self, document, counts):
        expected = tuple(sorted(range(len(self.vocab)),
                                key=lambda i: (-counts.get(self.vocab[i], 0), i))[:self.k])
        reply = self.fn(document)
        if type(reply) is not tuple or any(type(i) is not int for i in reply) or reply != expected:
            raise AssertionError((len(self.saved), self.k, document[:100], reply, expected))
        self.saved.append((reply, expected))

    def finish(self):
        del self.fn
        if any(reply != expected for reply, expected in reversed(self.saved)):
            raise AssertionError("saved answer changed")


def exercise(name, vocab, documents):
    trials = [Trial(vocab, 1), Trial(vocab[::-1], len(vocab)), Trial(vocab, (len(vocab) + 1) // 2)]
    old = None
    old_counts = None
    full = extracted = rebuilt = 0
    for document in documents:
        counts = scan(document)
        for trial in trials:
            trial.run(document, counts)
        full += len(document)
        if old != document:
            parts = None if old is None else _changes(old, document)
            if parts is None:
                rebuilt += 1
                extracted += len(document)
            else:
                check_delta(old_counts, counts, *parts)
                extracted += len(parts[0]) + len(parts[1])
        old, old_counts = document, counts
    for trial in trials:
        trial.finish()
    print(f"{name}   snapshots {len(trials[0].saved)}   full bytes {full}"
          f"   extraction bytes {extracted}   rebuilds {rebuilt}")


def markers():
    rng = Random(2)
    runs = 0
    for marker in (b" ", b"\xffa", b"\n\n", b".name", b"!9", b"+a+a", b"\r\n_"):
        pool = [b"", b"12x", b"_42 test", b"x9", b"u" * 101, b"v" * 210, b" "]
        for _ in range(30):
            a = marker.join(rng.choices(pool, k=24))
            b = marker.join(rng.choices(pool, k=27))
            check_delta(scan(a), scan(b), *_cancel(a, b, marker))
            runs += 1
    print(f"direct marker cancellation checks {runs}")


def tiny():
    yield b"9foo _foo foo3 foo"
    yield b"FOO_\xfffoo\x00foo\xc3\xa9_"
    for size in range(5):
        for chars in product(b"a1_\x80", repeat=size):
            yield bytes(chars)
    rng = Random(1)
    for _ in range(160):
        data = rng.randbytes(rng.randrange(96))
        yield data
        yield data
        yield bytes(rng.choices(b"foo_aA1_9\xff \x00", k=rng.randrange(144)))


def seams(huge):
    lhs = b"foo a _a " * 120
    rhs = b" A_ b foo" * 120
    for middle in (huge, huge[:7000] + b" " + huge[7000:], b"9" + huge, huge,
                   b"foo a", b"fooa", b"foo\x80a", b"foo9a", b"foo", b""):
        yield lhs + middle + rhs
    text = (b"a foo4 1a\x99_ A _42 10foo foo " * 210) + b"a"
    yield text
    for pos in (0, 1, 95, 96, 97, 127, 128, 255, 512, 4095, 4096, len(text) - 96, len(text)):
        for insertion in (b"foo", b"9", b" ", b"\xff", b""):
            yield text[:pos] + insertion + text[pos + 1:]
    yield huge
    yield huge + b" "
    yield huge + b"_"
    yield b""
    yield b""


def records(words):
    rng = Random(1)
    lines = [b" ".join(rng.choices(words, k=rng.randrange(8, 35))) for _ in range(300)]
    yield b"\n".join(lines)
    for i in range(8):
        lines[1 + i] += b" _a"
        lines[287 - i] = b"foo " * (i + 4)
        lines[112:125] = reversed(lines[112:125])
        lines.insert(180, lines[70])
        del lines[41]
        yield b"\n".join(lines)
    doc = b"\n".join(lines)
    yield doc
    yield b" ".join(words) + b"\n" + doc
    yield doc


def scattered(words):
    rng = Random(2)
    doc = b" ".join(rng.choices(words, k=1350))
    yield doc
    for _ in range(48):
        for _ in range(rng.randrange(1, 6)):
            start = rng.randrange(len(doc) + 1)
            end = start + rng.randrange(55)
            new = rng.choice((b"", b" 9", b"\0", rng.randbytes(12),
                              b" ".join(rng.choices(words, k=rng.randrange(11)))))
            doc = doc[:start] + new + doc[end:]
        yield doc


def periodic():
    block = b"foo a " * 2048
    yield block
    for i in range(6):
        yield b"_" * (i + 1) + block[13:-8] + b"foo" * (i + 1)
        yield block


def hostile(words):
    rng = Random(2)
    for i in range(8):
        yield b" ".join(rng.choices(words, k=1300 + i))
    yield b"0" * 10000
    yield b"_" * 11000
    yield b" " * 12000
    yield b"foo " * 2000
    yield b"foo " * 900 + b"9foo " + b"foo " * 1099
    yield b"foo " * 2000


if __name__ == "__main__":
    base = (b"foo", b"foo3", b"_foo", b"a", b"A", b"_a", b"_", b"_42", b"a1", b"b", b"fooa")
    words = tuple(b"unit%d" % i for i in range(120))
    huge = b"x" + b"0" * 16384
    markers()
    exercise("single ID", (b"foo",), (b"", b"9foo", b"foo", b"foo", b""))
    exercise("short inputs", base, tiny())
    exercise("seams", base + (huge,), seams(huge))
    exercise("shifted records", base + words, records(words))
    exercise("scattered edits", base + words, scattered(words))
    exercise("repeated rows", base, periodic())
    exercise("hostile replacements", base + words, hostile(words))
    print("All full replies, saved tuples and token differences passed.")
