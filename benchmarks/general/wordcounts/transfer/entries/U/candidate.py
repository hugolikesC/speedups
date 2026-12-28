"""Rank tokens by cancelling disjoint, separator-bounded byte matches."""

from bisect import bisect_left, insort
from collections import Counter
import re


_WORD = b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789'
_runs = re.compile(rb'[A-Za-z_0-9]+').findall
_TRIM = 96
_SEED = 2 * _TRIM


def _extend(a, i, b, j, limit, left=False):
    """Equal bytes outward from a pair of cuts, rounded down to 32."""
    if limit < 32:
        return 0
    if left:
        if not a.endswith(b[j-32:j], 0, i):
            return 0
    elif not a.startswith(b[j:j+32], i):
        return 0

    n = 0
    step = 1 << (limit.bit_length() - 1)
    while step >= 32:
        if n + step <= limit:
            if left:
                equal = a.endswith(b[j-n-step:j-n], 0, i-n)
            else:
                equal = a.startswith(b[j+n:j+n+step], i+n)
            if equal:
                n += step
        step >>= 1
    return n


def _trim(data, cut, left=False):
    """Skip word bytes up to the nearest separator, or decline the cut."""
    if left:
        edge = data[max(0, cut-_TRIM):cut]
        kept = edge.rstrip(_WORD)
    else:
        edge = data[cut:cut+_TRIM]
        kept = edge.lstrip(_WORD)
    return len(edge) - len(kept) if kept else None


def _match(old, new, before, lo, hi, p):
    """Remove one verified old occurrence and return its new coordinates."""
    seed = new[p:p+_SEED]
    for index, (a, b) in enumerate(before):
        q = old.find(seed, a, b)
        if q < 0:
            continue
        back = _extend(old, q, new, p, min(q-a, p-lo), True)
        ahead = _extend(old, q+_SEED, new, p+_SEED, min(b-q, hi-p)-_SEED)
        start, end = p - back, p + _SEED + ahead
        first = _trim(new, start)
        last = _trim(new, end, True)
        if first is None or last is None:
            continue
        start += first
        end -= last
        # Leave both sides available for unrelated moves or further splits.
        offset = q - p
        before[index:index+1] = [(a, start+offset), (end+offset, b)]
        return start, end
    return None


def _interior(old, new, before, todo):
    """Cancel matched islands in any order, with a fixed search budget."""
    gaps = []
    probes = 16
    while todo:
        # Try the largest remaining new gap first.
        lo, hi = max(todo, key=lambda r: r[1] - r[0])
        todo.remove((lo, hi))
        if hi - lo < 512 or not probes:
            gaps.append((lo, hi))
            continue

        # The center may straddle a splice between equal-sized records.
        # Retry near either end, beyond the rounding slack of a prior cut.
        for p in ((lo + hi - _SEED) // 2, lo + 64, hi - 64 - _SEED)[:probes]:
            probes -= 1
            match = _match(old, new, before, lo, hi, p)
            if match is not None:
                start, end = match
                todo.extend(((lo, start), (end, hi)))
                break
        else:
            gaps.append((lo, hi))
    return before, gaps


def _gaps(old, new):
    """Return unmatched old and new ranges, or None to use a full scan."""
    m, n = len(old), len(new)
    size = min(m, n)
    if size < 128 or 5 * m > 9 * n or 10 * m < n:
        return None
    start = _extend(old, 0, new, 0, size)
    if start:
        trim = _trim(new, start, True)
        start = start - trim if trim is not None else 0
    tail = _extend(old, m, new, n, size - start, True)
    if tail:
        trim = _trim(new, n - tail)
        tail = tail - trim if trim is not None else 0

    before = [(start, m - tail)]
    after = [(start, n - tail)]
    if size - start - tail >= 512:
        before, after = _interior(old, new, before, after)
    # Prefer one extraction if processing both sets of gaps is expensive.
    work = sum(y-x for x, y in before) + sum(y-x for x, y in after)
    return None if 5 * work > 4 * n else (before, after)


def make(vocabulary, k):
    size = len(vocabulary)
    ids = {word: i for i, word in enumerate(vocabulary)}
    zeros = {vocabulary[i]: i for i in range(k)}
    previous = None
    scores = {}
    front = []
    reply = ()

    def rank(document):
        nonlocal previous, scores, front, reply
        if document == previous:
            return reply
        gaps = None if previous is None else _gaps(previous, document)
        if gaps is None:
            scores = zeros.copy()
            for word, count in Counter(_runs(document)).items():
                i = ids.get(word)
                if i is not None:
                    scores[word] = i - size * count
            rebuild = True
        else:
            before, after = gaps
            delta = Counter()
            for a, b in after:
                delta.update(_runs(document, a, b))
            for a, b in before:
                delta.subtract(_runs(previous, a, b))

            # front holds every code at or below this frozen cutoff.
            cutoff = front[-1]
            touched = 0
            for word, change in delta.items():
                if not change:
                    continue
                old = scores.get(word)
                if old is None:
                    old = ids.get(word)
                    if old is None:
                        continue
                new = old - size * change
                if new < k:
                    scores[word] = new
                else:
                    del scores[word]
                if old <= cutoff or new <= cutoff:
                    touched += 1
                    if touched <= 32:
                        if old <= cutoff:
                            front.pop(bisect_left(front, old))
                        if new <= cutoff:
                            insort(front, new)
            if not touched:
                previous = document
                return reply
            rebuild = touched > 32 or len(front) < k

        if rebuild:
            front = sorted(scores.values())[:k+32]
        else:
            del front[k+32:]
        reply = tuple(code % size for code in front[:k])
        previous = document
        return reply

    return rank
