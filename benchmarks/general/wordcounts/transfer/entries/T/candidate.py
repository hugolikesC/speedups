"""Online vocabulary ranking using immutable local word summaries."""

from bisect import bisect_left, insort
from collections import Counter
import re


_RUN = re.compile(rb"\w+")
_WORD = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz"
_SLACK = 64


def _outside(old, new):
    """Certify two disjoint equal ends, leaving some room around the edit."""
    m, n = len(old), len(new)
    prefix = suffix = 0
    hi = min(m, n)
    while hi - prefix > _SLACK:
        mid = (prefix + hi) // 2
        if new.startswith(old[prefix:mid], prefix):
            prefix = mid
        else:
            hi = mid - 1
    hi = min(m, n) - prefix
    while hi - suffix > _SLACK:
        mid = (suffix + hi) // 2
        if new.startswith(old[m - mid:m - suffix], n - mid):
            suffix = mid
        else:
            hi = mid - 1
    return prefix, suffix


def _islands(old, new, start, stop, guard):
    """Refine a broad, equal-length edit into a few independent fragments."""
    pending = [(start, stop)]
    changed = []
    budget = 16
    while pending:
        a, b = pending.pop()
        if new.startswith(old[a:b], a):
            continue
        if b - a > 128:
            mid = (a + b) // 2
            pending.append((mid, b))
            pending.append((a, mid))
            continue
        if not budget:
            return [(start, stop)]
        budget -= 1
        if changed and a - changed[-1][1] < max(guard, _SLACK):
            a = changed.pop()[0]
        changed.append((a, b))
    return changed


def _edges(data, prefix, suffix, guard):
    """Include the adjacent runs, capped one byte beyond any possible match."""
    left = prefix
    floor = max(0, left - guard)
    width = _SLACK
    while left > floor:
        a = max(floor, left - width)
        rest = data[a:left].rstrip(_WORD)
        if rest:
            left = a + len(rest)
            break
        left = a
        width *= 2
    right = len(data) - suffix
    head = _RUN.match(data, right, right + min(suffix, guard))
    if head:
        right = head.end()
    return left, len(data) - right


class _Ranking:
    def __init__(self, vocabulary, k):
        self.ids = {token: i for i, token in enumerate(vocabulary)}
        self.size = len(vocabulary)
        self.guard = max(map(len, vocabulary)) + 1
        self.k = k
        self.document = b""
        self.fragments = ()
        self.keys = {}
        self.order = []
        self.answer = tuple(range(k))
        self.cutoff = k - 1

    def _summary(self, data, left, right):
        # A digit-leading run cannot be a vocabulary entry.
        counts = Counter(_RUN.findall(data, left, len(data) - right))
        get = self.ids.get
        return tuple((i, count) for word, count in counts.items()
                     if (i := get(word)) is not None)

    def _publish(self):
        k = self.k
        result = [key % self.size for key in self.order[:k]]
        if len(result) == k:
            self.cutoff = self.order[k - 1]
        else:
            for i in range(k):
                if i not in self.keys:
                    result.append(i)
                    if len(result) == k:
                        break
            self.cutoff = result[-1]
        self.answer = tuple(result)

    def _apply(self, delta):
        # Negative keys denote positive counts. Zero-count IDs are implicit.
        keys, order, size = self.keys, self.order, self.size
        if len(delta) > 32:
            delta = {i: d for i, d in delta.items() if d}
        bulk = len(delta) > 32
        visible = False
        for i, change in delta.items():
            if not change:
                continue
            old = keys.get(i, i)
            new = old - change * size
            if old <= self.cutoff or new <= self.cutoff:
                visible = True
            if old < 0 and not bulk:
                order.pop(bisect_left(order, old))
            if new < 0:
                keys[i] = new
                if not bulk:
                    insort(order, new)
            else:
                del keys[i]
        if bulk:
            self.order = sorted(keys.values())
        if visible:
            self._publish()

    def _replace(self, new, pieces):
        delta = {}
        saved = []
        same_size = len(new) == len(self.document)
        for piece in pieces:
            p, s, left, right, before = piece
            if (before is not None and same_size
                    and new.startswith(memoryview(self.document)[p:len(new) - s], p)):
                saved.append(piece)
                continue
            after = self._summary(new, left, right)
            if before is None:
                before = self._summary(self.document, left, right)
            if before != after:
                for i, count in before:
                    delta[i] = delta.get(i, 0) - count
                for i, count in after:
                    delta[i] = delta.get(i, 0) + count
            if len(new) - left - right <= 512:
                saved.append((p, s, left, right, after))
        self.fragments = tuple(saved) if len(saved) == len(pieces) else ()
        if delta:
            self._apply(delta)

    def _reuse(self, old, new):
        # Spans use a left offset and a distance from the right edge.
        # One mutable region can change length. Multiple regions stay aligned.
        m, n = len(old), len(new)
        if len(self.fragments) == 1:
            p, s, left, right, _ = self.fragments[0]
            return (p + s <= n and n - left - right <= 512
                    and new.startswith(old[:p]) and new.endswith(old[m - s:]))
        if m != n:
            return False
        end = 0
        for p, s, _, _, _ in self.fragments:
            if not new.startswith(old[end:p], end):
                return False
            end = m - s
        return new.endswith(old[end:])

    def _locate(self, new):
        old = memoryview(self.document)
        m, n = len(old), len(new)
        if self.fragments and self._reuse(old, new):
            return self.fragments
        p, s = _outside(old, new)
        ranges = [(p, m - s)]
        if m == n and m - p - s > 2048:
            ranges = _islands(old, new, p, m - s, self.guard)
        pieces = []
        work = 0
        for p, end in ranges:
            s = m - end
            left, right = _edges(self.document, p, s, self.guard)
            work += m + n - 2 * (left + right)
            if work >= n:
                return None
            pieces.append((p, s, left, right, None))
        return pieces

    def __call__(self, document):
        # With saved fragments the gap and core checks already test equality.
        if document is self.document or (not self.fragments and document == self.document):
            return self.answer
        m, n = len(self.document), len(document)
        pieces = None
        if min(m, n) >= 384 and 2 * min(m, n) >= max(m, n):
            pieces = self._locate(document)
        if pieces:
            self._replace(document, pieces)
        else:
            self.fragments = ()
            counts = Counter(_RUN.findall(document))
            get = self.ids.get
            self.keys = {i: i - count * self.size for token, count in counts.items()
                         if (i := get(token)) is not None}
            self.order = sorted(self.keys.values())
            self._publish()
        self.document = document
        return self.answer


def make(vocabulary, k):
    """Build a fresh callable for one stream of complete bytes snapshots."""
    return _Ranking(vocabulary, k)
