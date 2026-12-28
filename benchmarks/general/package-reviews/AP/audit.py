"""Audit complete WordRanking streams against an independent recount."""

from collections import Counter
from itertools import product
from pathlib import Path
import re
import sys


def _load(root):
    root = Path(root).resolve()
    sys.path.insert(0, str(root))
    try:
        import speedups.words as words
    finally:
        sys.path.pop(0)
    if Path(words.__file__).resolve() != root / "speedups" / "words.py":
        raise ImportError("wrong WordRanking module")
    return words


def _oracle(doc):
    hits = {}
    for match in re.finditer(rb"[A-Za-z0-9_]+", doc):
        token = match.group()
        if not token[:1].isdigit():
            hits[token] = hits.get(token, 0) + 1
    return hits


def _check(reply, expected, tag):
    if (type(reply) is not tuple or any(type(i) is not int for i in reply)
            or reply != expected):
        raise AssertionError((tag, reply, expected))


def _volume(gaps):
    # The two joins in _replace each insert one separator between gaps.
    return sum(b - a + q - p for a, b, p, q in gaps) + 2 * max(0, len(gaps) - 1)


def _retry(words, old, new):
    """Try an aligned separator after a failed gap plan on equal-size data."""
    n = len(old)
    if n != len(new) or n < 1536:
        return None
    mid = n // 2
    view = memoryview(old)
    if not new.startswith(view[mid-96:mid+96], mid - 96):
        return None
    sep = re.search(rb"[^A-Za-z_0-9]", view[mid-48:mid+48])
    if not sep:
        return None
    cut = mid - 48 + sep.end()
    gaps = []
    for first, last in ((0, cut), (cut, n)):
        words._visit(old, view, new, gaps, first, last, first, last, 1)
    if 2 * _volume(gaps) <= n:
        return gaps
    return None


class _Sparse:
    """Experimental valid-input path using the package's own gap tokenizer."""

    def __init__(self, words, names, k):
        self.words = words
        self.lookup = {word: i for i, word in enumerate(names)}
        self.k = k
        self.work = Counter()
        self.clear()

    def clear(self):
        self.old = None
        self.scores = Counter()
        self.answer = None

    def apply(self, doc):
        if doc == self.old:
            self.work["equal"] += 1
            return self.answer
        old, words, work = self.old, self.words, self.work
        gaps = None if old is None else words._plan(old, doc)
        if gaps is None:
            work["regular_resets"] += 1
            work["regular_bytes"] += len(doc)
            work["regular_reset_probes"] += len(self.lookup)
            if old is not None:
                gaps = _retry(words, old, doc)
                if gaps is not None:
                    work["aligned_recoveries"] += 1
        else:
            work["regular_bytes"] += _volume(gaps)

        if gaps is None:
            raw = words._counts(doc)
            work["trial_bytes"] += len(doc)
            work["trial_reset_probes"] += len(raw)
            self.scores = Counter()
            for word, count in raw.items():
                i = self.lookup.get(word)
                if i is not None:
                    self.scores[i] = count
        else:
            work["trial_bytes"] += _volume(gaps)
            edits = words._replace(gaps, old, doc, self.lookup, self.scores)
            if not edits:
                self.old = doc
                return self.answer
            for i, count in edits:
                if count < 0:
                    raise AssertionError(("negative frequency", i, count))
                if count:
                    self.scores[i] = count
                else:
                    del self.scores[i]
        self.old = doc
        work["positive_sort_keys"] += len(self.scores)
        result = sorted(self.scores, key=lambda i: (-self.scores[i], i))[:self.k]
        if len(result) < self.k:
            for i in range(self.k):
                work["zero_probes"] += 1
                if i not in self.scores:
                    result.append(i)
                    if len(result) == self.k:
                        break
        self.answer = tuple(result)
        return self.answer


def _stream(words, tag, names, k, docs, *, seeded=False, clears=()):
    if seeded:
        names = tuple(sorted(_oracle(docs[0])))
        live = words.WordRanking.from_first(docs[0], k)
    else:
        live = words.WordRanking(names, k)
    trial = _Sparse(words, names, k)
    saved = []
    for step, doc in enumerate(docs):
        if step in clears:
            assert live.clear() is None
            trial.clear()
        keyed = _oracle(doc)
        scores = [keyed.get(name, 0) for name in names]
        # IDs are visited in ascending order and sorting is stable.
        expected = tuple(sorted(range(len(names)), key=scores.__getitem__,
                                reverse=True)[:k])
        label = (tag, k, step)
        actual = live.apply(doc)
        other = trial.apply(doc)
        _check(actual, expected, (label, "public"))
        _check(other, expected, (label, "trial"))
        if type(live.vocabulary) is not tuple or live.vocabulary != names:
            raise AssertionError((label, "changed vocabulary"))
        if live._cache[1] != scores:
            raise AssertionError((label, "public frequency vector"))
        if dict(trial.scores) != {i: v for i, v in enumerate(scores) if v}:
            raise AssertionError((label, "trial frequency vector"))
        saved.append((actual, other, expected))
    live.clear()
    trial.clear()
    del live
    for i, (actual, other, expected) in enumerate(saved):
        _check(actual, expected, (tag, "retained public", i))
        _check(other, expected, (tag, "retained trial", i))
    print(tag, "k", k, "vocabulary", len(names), "revisions", len(saved),
          "distinct rankings", len({result for _, _, result in saved}))
    return len(saved), trial.work


def _seams():
    # Change the boundary at two distant copies, sometimes changing length.
    parts = (b"", b"x", b"X", b"0", b"_", b"4x", b"x0")
    boundaries = (b"", b" ", b"\xff", b"\x00", b"7", b"_", b"X", b"\r\n")
    flank = (b"paper,stock;" * 90) + b" "
    docs = []
    names = set()
    for left, right in product(parts, repeat=2):
        for sep in boundaries:
            token = left + sep + right
            names.update(_oracle(token))
            docs.append(flank + token + b" " + flank + token + b" " + flank)
    return tuple(sorted(names, reverse=True)), tuple(docs)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("expected one argument giving the speedups repository root")
    words = _load(sys.argv[1])
    total = 0
    for bad in (b"", b"99z 7x 4_ 9", b"a a 0a"):
        try:
            words.WordRanking.from_first(bad, 2)
        except ValueError:
            pass
        else:
            raise AssertionError(("insufficient seed accepted", bad))

    first = b"z B a z _1 _ 9a 22_ Z\x00x\xffX X"
    revisions = (first, bytes(bytearray(first)), b"", b"",
                 b"outside outside a", b"z_z 0z z-z", b"9B.X\x80x",
                 b"\0\xff", first, b"", b"Z z", b"_1 _", b"")
    for k in (1, 4, 8):
        count, _ = _stream(words, "seeded", (), k, revisions,
                           seeded=True, clears=(3, 8, 10))
        total += count
    names, docs = _seams()
    for k in (1, 7, len(names)):
        count, _ = _stream(words, "seams", names, k, docs)
        total += count

    # A matching middle need not contain a legal separator. Splitting this
    # long word also changes whether the leading digit disqualifies its tail.
    half = b"Q0_" * 800
    whole = half + half
    names = (whole, half, b"x" + whole, b"x" + half, half + b"x", b"_")
    docs = (b"x" + whole + b".", b"9" + whole + b".", b"." + whole + b".",
            b"9" + half + b"\xff" + half, b"x" + half + b"." + half,
            half + b" " + half + b"x", whole, whole + b" ", b"", whole)
    count, _ = _stream(words, "unbroken middle", names, 4, docs)
    total += count

    names = tuple(b"p%04d" % i for i in range(8192))
    short = []
    for i in range(96):
        a, b, c, d = names[100 + i:104 + i]
        short.append(b" ".join((a, b, a, c, d, b, b"unknown", b"9bad")))
    count, work = _stream(words, "short labels", names, 8, short)
    print(dict(work))
    total += count

    labels = (b"ash", b"elm", b"oak", b"fir", b"bay", b"yew")
    repeated = tuple(labels[i % 6] + b" " + b"ink pad " * 1024 + b" " + labels[(i+1) % 6]
                     for i in range(24))
    count, work = _stream(words, "repeated middle", labels + (b"pad", b"ink") + names[:32],
                          4, repeated)
    print(dict(work))
    total += count

    dense = names[:513]
    shared = b" ".join(dense) + b" "
    # Rotate the winners through a large tie and back through the ID boundary.
    revisions = [shared + b" ".join(dense[(i + j) % len(dense)] for j in range(10))
                 for i in range(487, 526)]
    revisions.extend((shared, b"", shared, shared + dense[-1], shared))
    for k in (1, 7, 513):
        count, work = _stream(words, "dense ties", dense, k, revisions)
        print(dict(work))
        total += count
    print("All", total, "ordered public and trial replies, counts and retained replies agreed.")


if __name__ == "__main__":
    main()
