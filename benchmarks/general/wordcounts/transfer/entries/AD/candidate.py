"""Exact vocabulary rankings from complete byte strings."""

from bisect import bisect_left
from collections import Counter
import re


_WORD = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789"


def _common_ends(old, new):
    """Prove two disjoint common spans. May leave extra bytes in the middle."""
    a, b = (old, new) if len(old) <= len(new) else (new, old)
    n, m = len(a), len(b)
    if not n:
        return 0, 0
    if n != m:
        if b.startswith(a):
            return n, 0
        if b.endswith(a):
            return 0, n

    # Each successful probe advances past the compared bytes. Probe the
    # suffix relative to the end, even when the two lengths differ.
    view = memoryview(a)
    quarter = n // 4
    if quarter and not b.startswith(view[:quarter]) and not b.endswith(view[-quarter:]):
        return 0, 0
    left, high = 0, n
    while high - left > 8:
        mid = (left + high) // 2
        if b.startswith(view[left:mid], left):
            left = mid
        else:
            high = mid - 1

    # A short substitution often leaves all of the remaining suffix intact.
    right = max(0, n - left - 16)
    if right and b.endswith(view[-right:]):
        return left, right
    right, high = 0, n - left
    while high - right > 8:
        mid = (right + high) // 2
        if b.startswith(view[n - mid:n - right], m - mid):
            right = mid
        else:
            high = mid - 1
    return left, right


def _window(old, new, run):
    """Get two complete-run middles or request a fresh count."""
    m, n = len(old), len(new)
    if not n or abs(m - n) * 2 > n:
        return None
    lo, common = _common_ends(old, new)
    a, b = m - common, n - common
    if 2 * (a + b - 2 * lo) > n:
        return None

    # A cut must be safe in BOTH versions. Include digit-led runs, too.
    if (lo < m and old[lo] in _WORD) or (lo < n and new[lo] in _WORD):
        floor = max(0, lo - 64)
        while lo and old[lo - 1] in _WORD:
            if lo == floor:
                return None
            lo -= 1
    if common and ((a and old[a - 1] in _WORD) or (b and new[b - 1] in _WORD)):
        extra = run(new, b).end() - b
        a += extra
        b += extra
    if 2 * (a + b - 2 * lo) > n:
        return None
    return lo, a, b


def _allowance(order, vocabulary, k, shortest, removed, needed):
    """Bound safe insertion bytes at this removal size. Fail early if too few."""
    n = len(vocabulary)
    allowance = None
    for j in range(min(k, n - 1)):
        left, right = order[j], order[j + 1]
        if left >= 0:
            # From here on all scores are zero. Require that no token fits.
            return shortest - 2 if allowance is None else min(allowance, shortest - 2)
        room = (right - left - 1) // n
        # At most floor((bytes + 1) / (length + 1)) copies fit, because
        # consecutive tokens require at least one separating byte.
        loss = min(-(left // n), (removed + 1) // (len(vocabulary[left % n]) + 1))
        # At the bottom every outsider is a possible challenger.
        width = len(vocabulary[right % n]) + 1 if j + 1 < k else shortest
        bound = (room - loss + 1) * width - 2
        if bound < needed:
            return -1
        if allowance is None or bound < allowance:
            allowance = bound
    return allowance


def _patch(order, edits, limit, k, answer, n):
    """Repair the sorted integer keys. Decode only the displaced winner span."""
    first, stop = k, 0
    for old, new in edits:
        if old < limit:
            i = bisect_left(order, old)
            if (new < limit and (not i or order[i - 1] < new)
                    and (i + 1 == len(order) or new < order[i + 1])):
                order[i] = new
                continue
            order.pop(i)
        else:
            i = k
        if new < limit:
            j = bisect_left(order, new)
            order.insert(j, new)
        else:
            j = k
        first = min(first, i, j)
        stop = max(stop, i + 1, j + 1)
    if first == k:
        return answer
    stop = min(k, stop)
    return answer[:first] + tuple(key % n for key in order[first:stop]) + answer[stop:]


def make(vocabulary, k):
    n = len(vocabulary)
    if n == 1:
        return lambda document: (0,)
    ids = {word: i for i, word in enumerate(vocabulary)}
    shortest = 1 + min(map(len, vocabulary))
    words = re.compile(rb'\b[A-Za-z_]\w*').findall
    run = re.compile(rb'\w*').match
    limit = min(n, k + 1)
    anchor = deferred = None
    max_remove = max_add = shortest - 2
    keys = {}
    order = []
    answer = ()

    def rank(document):
        nonlocal anchor, deferred, keys, order, answer, max_remove, max_add
        if document == deferred or document == anchor:
            return answer
        span = _window(anchor, document, run) if anchor is not None else None
        edits = None
        if span is None:
            counts = Counter(words(document))
            keys = {i: i - n * count for token, count in counts.items()
                    if (i := ids.get(token)) is not None}
        else:
            lo, a, b = span
            removed, added = a - lo, b - lo
            if removed > max_remove or added > max_add:
                max_remove = removed
                max_add = _allowance(order, vocabulary, k, shortest, removed, added)
            if added <= max_add:
                # The scores still describe the anchor. Never compound
                # uncounted changes by treating this version as counted.
                deferred = document
                return answer
            delta = Counter(words(document, lo, b))
            delta.subtract(Counter(words(anchor, lo, a)))
            edits = []
            for word, change in delta.items():
                if not change or (i := ids.get(word)) is None:
                    continue
                before = keys.get(i, i)
                after = before - n * change
                if after < 0:
                    keys[i] = after
                else:
                    del keys[i]
                edits.append((before, after))

        anchor, deferred = document, None
        max_remove = max_add = shortest - 2
        if edits is not None and len(edits) <= 4 * len(order).bit_length():
            answer = _patch(order, edits, limit, k, answer, n)
        else:
            # All positive counts precede every zero. Only IDs 0 through
            # k can enter the first k+1 solely by their zero-count tie.
            order = sorted(keys.values())
            order.extend(i for i in range(limit) if i not in keys)
            answer = tuple(key % n for key in order[:k])
        return answer

    return rank
