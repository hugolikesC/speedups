"""Deterministic differential checks, including every returned ID and tie."""

from collections import Counter
from itertools import product
from random import Random
import re

from candidate import make, _patches


_RUN = re.compile(rb"[a-zA-Z_0-9]+")


def oracle(words, k, document):
    counts = dict.fromkeys(words, 0)
    for run in _RUN.findall(document):
        if not 48 <= run[0] <= 57 and run in counts:
            counts[run] += 1
    ids = sorted(range(len(words)), key=lambda i: (-counts[words[i]], i))
    return tuple(ids[:k])


def check_stream(words, documents):
    # Interleave different vocabularies, cutoffs and directions of replay.
    engines = []
    for vocab, k, reverse in (
        (words, 1, False),
        (words[::-1], len(words), True),
        (words, (len(words) + 1) // 2, False),
        (words[-1:], 1, True),
    ):
        engines.append((make(vocab, k), vocab, k, reverse))

    saved = []
    for step in range(len(documents)):
        for rank, vocab, k, reverse in engines:
            doc = documents[~step if reverse else step]
            expected = oracle(vocab, k, doc)
            actual = rank(doc)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected, (step, k, actual, expected)
            saved.append((actual, expected))
    assert all(reply == expected for reply, expected in saved)
    return len(saved)


def inspect_gaps(documents):
    # Additional invariant on *all* runs, even ones the ranker can ignore.
    reused = fallback = gap_bytes = original_bytes = 0
    for old, new in zip(documents, documents[1:]):
        if old == new:
            continue
        pair = _patches(old, new)
        if pair is None:
            fallback += 1
            continue
        removed, added = pair
        before = Counter(_RUN.findall(old)) + Counter(_RUN.findall(added))
        after = Counter(_RUN.findall(new)) + Counter(_RUN.findall(removed))
        assert before == after
        reused += 1
        gap_bytes += len(removed) + len(added)
        original_bytes += len(new)
    return reused, fallback, gap_bytes, original_bytes


def mutate(initial, rng):
    docs = [initial]
    for _ in range(60):
        doc = docs[-1]
        for _ in range(rng.randrange(1, 5)):
            at = rng.randrange(len(doc) + 1)
            cut = rng.randrange(80)
            add = rng.choice((b"_foo", b" ", b"9", b"", b"foo foo3 ",
                              rng.randbytes(rng.randrange(160)), b"a " * 80))
            doc = doc[:at] + add + doc[at + cut:]
        docs.append(doc)
    return docs


def main():
    words = (b"foo", b"_foo", b"foo3", b"foox", b"FOO", b"foo_foo", b"a",
             b"a1", b"aa", b"_", b"_4")
    rng = Random(1)
    tiny = [bytes(x) for n in range(5) for x in product(b"a_1 \xff", repeat=n)]
    tiny.extend(b"a" + bytes([x]) + b"a" for x in range(256))
    tiny.extend(rng.randbytes(n) for n in range(65))
    tiny.extend((b"9foo _foo foo3 foo", b"", b"", b"FOO\x80foo\0foo", b"4_4 _4"))
    checks = check_stream(words, tiny)

    # Repeated transitions into and out of the ranking, with many ties.
    names = (b"foo", b"FOO", b"a", b"_")
    tied = [b"." * 2048 + b"".join((name + b" ") * count
            for name, count in zip(names, counts))
            for counts in product(range(3), repeat=len(names))]
    checks += check_stream(names, tied)

    labels = tuple(b"asset_" + str(i).encode() for i in range(48))
    long_name = b"Q" * 4097
    vocabulary = words + labels + (long_name,)
    rows = [b"item_%04d\t" % i + rng.choice(words) + b" | 99foo\n"
            for i in range(320)]
    left = b"".join(rows[:160])
    right = b"/" + b"".join(rows[160:])
    middle = (b"foo _foo", b"foo_foo", b"9foo_foo", b"foox _foo", b"fo o _foo",
              b"foo\xff_foo", b" ".join(labels), b"_4 " * 420, b"foo _foo")
    common = [left + part + right for part in middle]
    original = common[0]
    common.extend((b"_" + original, original + b"_", original,
                   bytes(bytearray(original)), b"foo " * 400 + original,
                   original, original[80:] + original[:80], original))
    checks += check_stream(vocabulary, common)
    detail = inspect_gaps(common)
    assert detail[0] > 0
    print("Related revisions (paired, full, paired gap bytes, paired new bytes)", detail)

    # Very long runs, misleading local matches and abrupt replacements.
    hostile = [left + t + right for t in (
        long_name, b"9" + long_name, long_name[:2048] + b" " + long_name[2048:],
        long_name, b"_", b"_" * 9000, b"_" * 9001)]
    hostile.extend((b"foo " * 1400, b"foo " * 701 + b"a " + b"foo " * 699,
                    b"\xff" * 5600, rng.randbytes(5600), b""))
    # All eight probes match while the rest of the document changes.
    hostile.extend((b"a" * 64 + sep * 960) * 7 + b"a" * 64 for sep in (b" ", b"!"))
    checks += check_stream(vocabulary, hostile)
    hostile_stats = inspect_gaps(hostile)
    assert hostile_stats[1] > 0
    assert _patches(*hostile[-2:]) is None

    for source, rand in ((original, rng), (b"foo _foo " * 500, Random(2))):
        edits = mutate(source, rand)
        checks += check_stream(vocabulary, edits)
        inspect_gaps(edits)
    print("Exact replies and saved replies checked", checks)


if __name__ == "__main__":
    main()
