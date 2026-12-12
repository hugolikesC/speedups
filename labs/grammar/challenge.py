"""Two exact count-only alternatives for repeated byte records. Run with Python 3.10+."""

from bisect import bisect_right
from collections import Counter
from itertools import accumulate, product
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from . import bench, phrases, prefix
    from .matcher import Matcher
    from .matcher_sync import SharedLiterals
else:
    import bench, phrases, prefix
    from matcher import Matcher
    from matcher_sync import SharedLiterals


def buckets(rows, width=8):
    """Any partition works. Only the actual common prefix of each group is reused."""
    groups = {}
    for row in rows:
        groups.setdefault(row[:width], []).append(row)
    return [bench.global_plan(group) for group in groups.values()]


def bucket_count(parts, matcher):
    return sum(bench.global_count(p, matcher) for p in parts)


class Fields:
    """Count each distinct field with the separators on both sides, correcting overlaps."""

    def __init__(self, rows, marker):
        if type(marker) is not bytes or not marker:
            raise ValueError("expected a nonempty bytes separator")
        self.marker = marker
        self.rows = tuple(rows)
        inner, terms = Counter(), Counter()
        for row in self.rows:
            if type(row) is not bytes:
                raise TypeError("expected built-in bytes records")
            cells = row.split(marker)
            if len(cells) == 1:
                terms[row] += 1
                continue
            terms[cells[0] + marker] += 1
            terms[marker + cells[-1]] += 1
            terms[marker] -= len(cells) - 1
            inner.update(cells[1:-1])
        for cell, weight in inner.items():
            terms[marker + cell + marker] += weight
        self.terms = [(s, w) for s, w in terms.items() if w]

    def count(self, matcher):
        # An occurrence reaching strictly past both ends of a separator
        # would be absent from both neighboring windows. Fall back exactly.
        if any(self.marker in word[1:-1] for word in matcher.patterns):
            return sum(map(matcher.count, self.rows))
        return sum(w * matcher.count(s) for s, w in self.terms)


def choose(rows, words, marker):
    """A fallible cost estimate. Every returned strategy is independently exact."""
    if len(rows) < 4 or len(set(words)) < 4:
        return "flat"
    ends = list(accumulate(map(len, rows)))
    size = ends[-1]
    if size < 16384:
        return "flat"
    # Sample at most 12 distinct rows, stratifying by bytes to handle skew.
    rng = Random(820)
    offsets = ((i * size + rng.randrange(size)) // 12 for i in range(12))
    ids = sorted({bisect_right(ends, p) for p in offsets})
    sample = [rows[i][:8192] for i in ids]
    n = sum(map(len, sample))
    if 2 * sum(len(h) * (len(t) - 1) for h, t in buckets(sample)) >= n:
        return "buckets"
    if n < 8 * sum(1 + r.count(marker) for r in sample):
        return "flat"
    if any(marker in word[1:-1] for word in words):
        lines = {s for r in sample for s in r.splitlines(keepends=True)}
        return "memo_lines" if 2 * sum(map(len, lines)) < n else "flat"
    cost = sum(20 + len(s) for s, _ in Fields(sample, marker).terms)
    return "fields" if 4 * cost < 3 * n else "flat"


def oracle(rows, words):
    hits = 0
    for row in rows:
        for word in words:
            i = 0
            while (i := row.find(word, i)) >= 0:
                hits += 1
                i += 1
    return hits


def verify():
    strings = [bytes(p) for n in range(7) for p in product(b"ab", repeat=n)]
    for marker in (b"a", b"ab", b"aa", b"aba"):
        legal = [s for s in strings[1:] if marker not in s[1:-1]]
        for words in ([], legal + [b"a"], [b"a" + marker + b"b"], [marker, b"\0", b"\xff"]):
            m = Matcher(words)
            for row in strings:
                rows = (b"", row, row, b"\x00\xff")
                if Fields(rows, marker).count(m) != oracle(rows, words):
                    raise AssertionError((marker, row))
    return len(strings) * 16


MARKER = b'\n  <item code="'


def manifests(reuse):
    rng = Random(7701)
    rows = []
    for i in range(96):
        pool = range(64) if reuse else range(i * 40, (i + 1) * 40)
        ids = rng.sample(pool, 40)
        cells = [b'AA%05d" bin="%02d" qty="%02d" status="%s"/>' %
                 (j, j % 16, j % 31, b"ready" if j % 4 else b"held") for j in ids]
        rows.append(b'<manifest id="%06d">' % i + MARKER + MARKER.join(cells) + b"\n</manifest>")
    words = [b'AA', b'00', b'000', b'AA', MARKER, b'"/>\n  <item', b'code="AA',
             b'qty="', b'held', b'ready', b'</manifest>']
    words += [b'bin="%02d"' % i for i in range(16)] + [b'qty="%02d"' % i for i in range(21)]
    return rows, words


def panel(name, rows, words, marker, *, controls_only=False):
    expected = oracle(rows, words)
    methods = {
        "native": (lambda: rows, lambda data, p: sum(bench.native_count(r, p) for r in data)),
        "flat": (lambda: rows, lambda data, m: sum(map(m.count, data))),
        "memo_lines": (lambda: bench.line_plan(rows), bench.line_count),
        "prefix": (lambda: prefix.Archive(prefix.encode(rows)), prefix.Archive.count),
        "phrases": (lambda: phrases.Archive(phrases.encode(rows)), phrases.Archive.count),
        "synced": (lambda: phrases.Archive(phrases.encode_shared(rows)),
                   lambda a, m: a.count(SharedLiterals(m))),
        "buckets": (lambda: buckets(rows), bucket_count),
        "fields": (lambda: Fields(rows, marker), Fields.count),
    }
    if controls_only:
        for method in ("prefix", "phrases", "synced"):
            del methods[method]

    def select():
        prepare, apply = methods[choose(rows, words, marker)]
        return apply, prepare()

    methods["chosen"] = (select, lambda pair, m: pair[0](pair[1], m))
    rng, keys = Random(134), list(methods)
    samples = {key: [] for key in keys}
    for trial in range(6):
        rng.shuffle(keys)
        for key in keys:
            build, query = methods[key]
            start = process_time_ns()
            data = build()
            prepared = process_time_ns()
            matcher = bench.native_plan(words) if key == "native" else Matcher(words)
            first = query(data, matcher)
            stop = process_time_ns()
            warm = query(data, matcher)
            end = process_time_ns()
            if first != expected or warm != expected:
                raise AssertionError((name, key, expected, first, warm))
            if trial:
                samples[key].append((prepared - start, stop - start, end - stop))
            del data, matcher
    terms = Fields(rows, marker).terms
    print(f"\n{name}  {len(rows)} rows  {sum(map(len, rows))} bytes  {expected} hits")
    print(f"{len(terms)} field terms  {sum(len(s) for s, _ in terms)} term bytes  "
          f"chosen {choose(rows, words, marker)}")
    print("method         setup us     first us      warm us")
    for key, times in samples.items():
        print(f"{key:11}", *(f"{median(series)/1000:12.2f}" for series in zip(*times)))


if __name__ == "__main__":
    print(verify(), "small field checks passed. Median CPU over five shuffled rounds after warmup.")
    published = list(bench.generate("batches", 256))
    panel("four headers", published, bench.dictionary("batches", published, 48), b"\ngroup=")
    repeated, words = manifests(True)
    unique, _ = manifests(False)
    panel("reordered manifest", repeated, words, MARKER)
    panel("one-use items", unique, words, MARKER)
    panel("last quarter new", repeated[:72] + unique[72:], words, MARKER, controls_only=True)
    panel("one pattern", repeated, [b"ready"], MARKER, controls_only=True)
    panel("crossing word", repeated, words + [b">" + MARKER + b"AA"], MARKER, controls_only=True)
    panel("tiny batch", repeated[:3], words, MARKER, controls_only=True)
