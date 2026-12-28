"""Deterministic full-document checks for ranking and block cancellation."""

from collections import Counter
from itertools import product
from random import Random

from candidate import make, _gaps


def words(data):
    """Independent scanner. Keep even digit-led runs for the gap check."""
    result = Counter()
    start = 0
    for i, c in enumerate(data):
        if 65 <= c <= 90 or 97 <= c <= 122 or c == 95 or 48 <= c <= 57:
            continue
        if i > start:
            result[data[start:i]] += 1
        start = i + 1
    if start < len(data):
        result[data[start:]] += 1
    return result


def reference(vocab, counts, k):
    # None of the digit-led runs can equal a vocabulary entry.
    def key(i):
        return -counts[vocab[i]], i
    return tuple(sorted(range(len(vocab)), key=key)[:k])


def residual(data, counts, gaps):
    remaining = counts.copy()
    end = 0
    for a, b in sorted(gaps):
        assert end <= a <= b <= len(data), (end, a, b)
        end = b
        remaining.subtract(words(data[a:b]))
    return remaining


def stream(name, vocab, docs, report=False):
    engines = []
    for v, k in ((vocab, 1), (vocab[::-1], (len(vocab)+1)//2), (vocab, len(vocab))):
        engines.append((make(v, k), v, k))
    old = last_counts = None
    saved = []
    direct = extracted = full = paired = repeats = 0
    for step, data in enumerate(docs):
        counts = words(data)
        direct += len(data)
        if data == old:
            repeats += 1
        else:
            gaps = None if old is None else _gaps(old, data)
            if gaps is None:
                full += 1
                extracted += len(data)
            else:
                before, after = gaps
                paired += 1
                extracted += sum(b-a for a, b in before + after)
                # Every cancelled run must have the same multiplicity,
                # including runs that could never affect the top k.
                left = residual(old, last_counts, before)
                right = residual(data, counts, after)
                assert left == right, (name, step, before, after, left-right, right-left)
        for fn, v, k in engines:
            expected = reference(v, counts, k)
            result = fn(data)
            if (type(result) is not tuple or any(type(i) is not int for i in result)
                    or result != expected):
                raise AssertionError((name, step, k, result, expected))
            saved.append((result, expected))
        old, last_counts = data, counts
    if not all(actual == expected for actual, expected in saved):
        raise AssertionError(("saved", name))
    if report:
        print(name, "snapshots", len(docs), "full", full, "paired", paired,
              "repeated", repeats, "run extraction bytes", extracted, "direct", direct)
    return len(saved)


def tiny():
    v = (b'foo', b'_foo', b'foo3', b'Foo', b'a', b'a0', b'_', b'_a', b'aa', b'a_a')
    cases = [b'', b'', b'9foo _foo foo3 foo', b'foo\xffFoo9\x00_Foo Foo foo',
             bytes(range(256)), b'foo', b'foo', b'0foo', b'FOO', b'9_foo', b'']
    for n in range(4):
        cases.extend(bytes(seq) for seq in product(b'a_0 \xff', repeat=n))
    rng = Random(1)
    cases.extend(rng.randbytes(rng.randrange(400)) for _ in range(100))
    return stream('tiny', v, cases) + stream('one', (b'foo',), cases[:11])


def edits():
    v = (b'foo', b'bar', b'foobar', b'foo_bar', b'foo0', b'_bar', b'baz', b'_')
    rng = Random(2)
    docs = [b'foo bar foo_bar 0foo baz\xff_bar foo0\n' * 150]
    for _ in range(90):
        d = docs[-1]
        pos = rng.randrange(len(d)+1)
        cut = rng.randrange(18)
        insert = rng.choice((b'', b'_', b'0', b'foo ', b'\xff', b' bar',
                             rng.randbytes(rng.randrange(25))))
        docs.append(d[:pos] + insert + d[pos+cut:])
    docs.extend((docs[-1], docs[1], b'', docs[0]))
    return stream('local edits', v, docs, True)


def seams():
    long = b'x' * 8193
    v = (b'foo', b'bar', b'foobar', b'_foo', b'foo_bar', long, long+b'foo')
    left = b'foo 9bar\x80' * 213
    right = b'bar foo_bar ' * 180
    parts = [b'foo bar', b'foobar', b'foo_bar', b'0foo bar', b'foo\xffbar',
             long, long+b'foo', b'9'+long, b'0'+long+b'.foo', long[:4000]+b' '+long[4000:]]
    docs = [left + p + right for p in parts]
    for offset in (31, 32, 33, 95, 96, 97, 191, 192, 193, 511, 512, 513):
        prefix = (b'foo ' * 130)[:offset]
        docs.extend((prefix + b'foo.bar' + right, prefix + b'foobar' + right,
                     prefix + b'9foo.bar' + right))
    docs.extend([long, long + long, long + b' foo', long, b''])
    return stream('seams', v, docs)


def blocks():
    v = tuple(b'part_' + str(i).encode() for i in range(128))
    sections = []
    for i in range(6):
        rows = [b'bin_' + str(i*100+j).encode() + b' = '
                + b' '.join(v[(i*19+j*t) % len(v)] for t in (1, 2, 3, 7, 11))
                for j in range(40)]
        sections.append(b'\n'.join(rows) + b'\n')
    docs = [b''.join(sections[i] for i in layout)
            for layout in ((0, 1, 2, 3, 4, 5), (3, 4, 5, 0, 1, 2),
                           (1, 3, 5, 4, 2, 0), (0, 1, 1, 5, 4, 3),
                           (5, 1, 0, 3, 4, 1), (1, 5, 4, 0, 3))]
    total = stream('moved sections', v, docs, True)
    body = b' '.join(v) + b'\n' + b'unchanged row\n' * 500
    changes = (v[:50], v[50:100], v[100:], (), v[::-1], v[3:4], v[100:101])
    total += stream('cutoff', v, [body + b' '.join(c) for c in changes])
    # Exhaust the spare leaders through successive one-word deletions.
    shrinking = [b' '.join(v[i:]) + b'\n' + b'fixed ' * 100 for i in range(37)]
    total += stream('leader depletion', v, shrinking + shrinking[-2::-1])
    # More islands than the search budget, with repeated identical rows.
    row = b' '.join(v[:80])
    scattered = [b''.join(row + tag + b'\n' for tag in tags)
                 for tags in ((b' part_2',) * 25, (b' part_3',) * 25,
                              (b' part_2', b' part_3') * 12)]
    total += stream('scattered', v, scattered)
    rng = Random(1)
    hostile = [b' '.join(rng.choices(v, k=800)) for _ in range(9)]
    return total + stream('dense rewrite', v, hostile, True)


if __name__ == '__main__':
    total = tiny() + edits() + seams() + blocks()
    print("PASS", total, "exact rankings and saved replies")
