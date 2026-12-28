"""Online vocabulary rankings from complete byte snapshots."""

from bisect import bisect_left
from collections import Counter


# Preserve all run bytes, including leading digits. A run beginning with a
# digit cannot match any vocabulary key, even when its suffix could.
_MAP = (b" " * 48 + b"0123456789" + b" " * 7 + b"ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        + b" " * 4 + b"_ " + b"abcdefghijklmnopqrstuvwxyz" + b" " * 133)


def _probe(a, b, drift):
    """Use up to eight short probes to choose admission and granularity."""
    hits = 0
    for j in range(8):
        i = j * (len(a) - 64) // 7
        sample = a[i:i + 64]
        if (b.startswith(sample, i) or (drift and b.startswith(sample, i + drift))
                or b.find(sample, max(0, i - 1024), i + 1088) >= 0):
            hits += 1
        elif j + 1 - hits == 3:
            break  # Five matches are no longer possible.
    return hits


def _spans(a, b, drift, block, gap_limit):
    """Yield ordered, disjoint, byte-identical runs (start, end, displacement)."""
    view = memoryview(a)
    n = len(a)
    pos = floor = shift = 0
    # At any later start the gaps already passed would exceed the limit.
    last_start = gap_limit
    while pos <= last_start and pos + block <= n:
        part = a[pos:pos + block]
        at = pos + shift
        if not b.startswith(part, at):
            if shift != drift and pos + drift >= floor and b.startswith(part, pos + drift):
                at = pos + drift
            elif shift and pos >= floor and b.startswith(part, pos):
                at = pos
            else:
                at = b.find(part, max(floor, at - 1024), at + block + 1024)
                if at < 0:
                    pos += block
                    continue

        start = pos
        shift = at - pos
        pos += block
        step = block
        while pos < n:
            end = min(pos + step, n)
            if b.startswith(view[pos:end], pos + shift):
                pos = end
                step = min(32768, step * 2)
            elif step > block:
                step //= 2
            else:
                break
        floor = pos + shift

        # Bound the search for separators. With no safe cut, omit this run.
        left, right = start, pos
        if start or at:
            skip = a[start:min(start + 128, pos)].translate(_MAP).find(32)
            if skip < 0:
                continue
            left += skip
        if pos != n or shift != drift:
            edge = max(left, pos - 128)
            tail = a[edge:pos].translate(_MAP).rfind(32)
            if tail < 0:
                continue
            right = edge + tail + 1
        if left < right:
            last_start += right - left
            yield left, right, shift


def _patches(old, new):
    """Return independent old and new fragments or decline incremental work."""
    a, b = (old, new) if len(old) <= len(new) else (new, old)
    n = len(a)
    drift = len(b) - n
    # Total raw gap length is drift plus twice the shorter side's gaps.
    budget = (2 * len(new) // 3 - drift) // 2
    if n < 1024 or budget < 0:
        return None
    hits = _probe(a, b, drift)
    if hits < 5:
        return None
    left_gaps, right_gaps = [], []
    i = j = 0
    block = 128 if hits >= 7 else 64
    for start, end, shift in _spans(a, b, drift, block, budget):
        budget -= start - i
        if budget < 0:
            return None
        if start > i:
            left_gaps.append(a[i:start])
        if start + shift > j:
            right_gaps.append(b[j:start + shift])
        i, j = end, end + shift
    if n - i > budget:
        return None
    if i < n:
        left_gaps.append(a[i:])
    if j < len(b):
        right_gaps.append(b[j:])
    left, right = b" ".join(left_gaps), b" ".join(right_gaps)
    return (left, right) if a is old else (right, left)


def _counts(data):
    return Counter(data.translate(_MAP).split())


class _Ranking:
    def __init__(self, vocabulary, k):
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        # Any zero-count ID >= k loses at least to the first k IDs.
        self.zero = {i: i for i in range(k)}
        self.bits = (len(vocabulary) - 1).bit_length()
        self.mask = (1 << self.bits) - 1
        self.k = k
        self.previous = None

    def _full(self, data):
        scores = self.zero.copy()
        bits = self.bits
        counts = _counts(data)
        if len(counts) > len(self.ids):
            for word, i in self.ids.items():
                count = counts.get(word)
                if count:
                    scores[i] = i - (count << bits)
        else:
            for word, count in counts.items():
                i = self.ids.get(word)
                if i is not None:
                    scores[i] = i - (count << bits)
        self.scores = scores
        self.order = sorted(scores.values())

    def _change(self, removed, added):
        delta = _counts(added)
        for word, count in _counts(removed).items():
            delta[word] -= count
        scores = self.scores
        changes = []
        for word, difference in delta.items():
            if difference:
                i = self.ids.get(word)
                if i is not None:
                    before = scores.get(i, i)
                    after = before - (difference << self.bits)
                    if after < self.k:
                        scores[i] = after
                    else:
                        del scores[i]
                    changes.append((before, after))
        if not changes:
            return False

        if len(changes) > max(8, 2 * self.bits):
            self.order = sorted(scores.values())
            return True

        order = self.order
        redraw = False
        for before, after in changes:
            # Omitted zeros sort beyond every stored key.
            src = bisect_left(order, before)
            dst = bisect_left(order, after)
            if dst > src:
                dst -= 1
            if src == dst and before < self.k and after < self.k:
                order[src] = after
            else:
                if before < self.k:
                    order.pop(src)
                if after < self.k:
                    order.insert(dst, after)
                if src < self.k or dst < self.k:
                    redraw = True
        return redraw

    def apply(self, document):
        old = self.previous
        if document == old:
            return self.answer
        gaps = None if old is None else _patches(old, document)
        if gaps is None:
            self._full(document)
        elif not self._change(*gaps):
            self.previous = document
            return self.answer
        self.previous = document
        self.answer = tuple(map(self.mask.__and__, self.order[:self.k]))
        return self.answer


def make(vocabulary, k):
    """Return a callable ranking one stream of complete byte documents."""
    return _Ranking(vocabulary, k).apply
