"""Rank vocabulary IDs from successive complete byte strings."""

from bisect import bisect_left
from collections import Counter
from operator import itemgetter
import re


_RUN = re.compile(rb"[A-Za-z_0-9]+")
_SEP = re.compile(rb"[^A-Za-z_0-9]")
_CHARS = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789"
_ID = itemgetter(1)


def _window(old, new, cuts):
    """Find a reusable prefix and suffix, or choose a fresh extraction."""
    a, b = len(old), len(new)
    n = min(a, b)
    if n < 96 or abs(a - b) * 2 > b:
        return None
    source = old if n < 4096 else memoryview(old)
    # A repeated edit within the last small gap only needs two comparisons.
    # The lengths of the retained ends are independent of the gap length.
    if cuts is not None:
        left, right = cuts
        kept = left + right
        if (kept <= n and max(a, b) - kept <= 96
                and 4 * (a + b - 2 * kept) <= 3 * b
                and new.startswith(source[:left])
                and new.endswith(source[a - right:])):
            return cuts

    # Test two small anchors. Only extend matching ends. Each successful
    # comparison checks just the additional bytes at that end.
    left = 24 if new.startswith(old[:24]) else 0
    right = 24 if new.endswith(old[-24:]) else 0
    if not (left or right):
        return None
    if left:
        hi = n - right
        while hi - left > 24:
            mid = (left + hi) // 2
            if new.startswith(source[left:mid], left):
                left = mid
            else:
                hi = mid
    if right:
        hi = n - left
        while hi - right > 24:
            mid = (right + hi) // 2
            if new.endswith(source[a - mid:a - right], 0, b - right):
                right = mid
            else:
                hi = mid

    # Keep a separator on the unchanged side of each internal cut.
    # The last 64 bytes normally suffice. Runs can be arbitrarily long.
    if left:
        start = max(0, left - 64)
        tail = old[start:left].rstrip(_CHARS)
        left = start + len(tail) if tail else len(old[:start].rstrip(_CHARS))
    if right:
        sep = _SEP.search(old, a - right)
        right = a - sep.start() if sep else 0

    # Both old and new windows require tokenization.
    if 4 * (a + b - 2 * (left + right)) > 3 * b:
        return None
    return left, right


def _order(counts):
    return sorted((-count, i) for i, count in counts.items())


def _answer(order, counts, k):
    if not order:
        return tuple(range(k))
    if k == 1:
        return (order[0][1],)
    if len(order) >= k:
        return tuple(map(_ID, order[:k]))
    ids = list(map(_ID, order))
    ids.extend(i for i in range(k) if i not in counts)
    return tuple(ids[:k])


def _adjust(counts, order, delta, k):
    """Apply net changes. Return whether the first k IDs could have moved."""
    batch = len(delta) > 16
    changed = False
    for i, diff in delta.items():
        if not diff:
            continue
        before = counts[i]
        after = before + diff
        if after:
            counts[i] = after
        else:
            del counts[i]
        if batch:
            changed = True
            continue

        # Position k stands in for an absent entry outside the result.
        start = end = k
        if before:
            start = bisect_left(order, (-before, i))
            order.pop(start)
        if after:
            entry = (-after, i)
            end = bisect_left(order, entry)
            order.insert(end, entry)
        if start != end and (start < k or end < k):
            changed = True
    if batch and changed:
        order[:] = _order(counts)
    return changed


def make(vocabulary, k):
    """Create an independent stream processor. All inputs are immutable."""
    lookup = dict(zip(vocabulary, range(len(vocabulary)))).get
    previous = counts = order = answer = cuts = None

    def rank(document):
        nonlocal previous, counts, order, answer, cuts
        if document == previous:
            return answer
        cuts = _window(previous, document, cuts) if previous else None
        if cuts is None:
            # Every digit-led run maps to None because no vocabulary token
            # can start with a digit. Unknown identifiers do so as well.
            counts = Counter(map(lookup, _RUN.findall(document)))
            counts.pop(None, None)
            order = _order(counts)
            answer = _answer(order, counts, k)
        else:
            lo, right = cuts
            removed = _RUN.findall(previous, lo, len(previous) - right)
            added = _RUN.findall(document, lo, len(document) - right)
            if removed != added:
                delta = {}
                for i in map(lookup, removed):
                    if i is not None:
                        delta[i] = delta.get(i, 0) - 1
                for i in map(lookup, added):
                    if i is not None:
                        delta[i] = delta.get(i, 0) + 1
                if _adjust(counts, order, delta, k):
                    answer = _answer(order, counts, k)
        previous = document
        return answer

    return rank
