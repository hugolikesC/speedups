"""Rank identifiers in a stream of complete bytes snapshots."""

from bisect import bisect_left
from collections import Counter
import re


_RUN = re.compile(rb"\w+")
_WORD = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789"


def _edges(old, new):
    """Return conservative cuts (common left, old right, new right)."""
    n, m = len(old), len(new)
    limit = min(n, m)
    if limit < 96 or max(n, m) > 2 * limit:
        return None
    if n != m:
        short, long = (old, new) if n < m else (new, old)
        if long.startswith(short):
            return limit, n, m
        if long.endswith(short):
            return 0, n - limit, m - limit

    # Compare contiguous buffers without copying the proposed spans.
    view = memoryview(old)
    quarter = limit >> 2
    if new.startswith(view[:quarter]):
        left, high, tail = quarter, limit, 0
    elif new.endswith(view[n - quarter:]):
        left, high, tail = 0, quarter - 1, quarter
    else:
        return None

    # Only inspect the part beyond the already verified edge.
    # Leave at most 24 unconfirmed bytes per edge for tokenization.
    while high - left > 24:
        mid = (left + high + 1) >> 1
        if new.startswith(view[left:mid], left):
            left = mid
        else:
            high = mid - 1
    high = limit - left
    while high - tail > 24:
        mid = (tail + high + 1) >> 1
        if new.endswith(view[n - mid:n - tail], 0, m - tail):
            tail = mid
        else:
            high = mid - 1
    return left, n - tail, m - tail


def _repair(old, new, left, a, b):
    """Ensure no word run crosses either cut in either snapshot."""
    if left and old[left - 1] in _WORD and (
            (left < len(old) and old[left] in _WORD) or
            (left < len(new) and new[left] in _WORD)):
        # Scan back in bounded reversed chunks, including leading digits.
        width = 64
        while left:
            end = left - width - 1 if left > width else None
            part = old[left - 1:end:-1]
            match = _RUN.match(part)
            if match is None:
                break
            left -= match.end()
            if match.end() < len(part):
                break
            width = min(65536, 2 * width)

    if a < len(old) and ((a and old[a - 1] in _WORD) or
                         (b and new[b - 1] in _WORD)):
        match = _RUN.match(old, a)
        if match is not None:
            b += match.end() - a
            a = match.end()
    return left, a, b


def _window(old, new):
    edges = _edges(old, new)
    if edges is None:
        return None
    left, a, b = edges
    budget = 3 * len(new) // 4
    if a + b - 2 * left > budget:
        return None
    left, a, b = _repair(old, new, left, a, b)
    if a + b - 2 * left > budget:
        return None
    return left, a, b


def _changes(old, new, ids):
    window = _window(old, new)
    if window is None:
        return None
    left, a, b = window
    # Count maximal runs even when they start with a digit. The vocabulary
    # cannot contain such a run, so lookup rejects it in its entirety.
    incoming = _RUN.findall(new, left, b)
    outgoing = _RUN.findall(old, left, a)
    if incoming == outgoing:
        return {}
    added = Counter(incoming)
    for word, count in Counter(outgoing).items():
        added[word] -= count
    return {i: d for w, d in added.items()
            if d and (i := ids.get(w)) is not None}


def _move(ordered, before, after, k):
    """Update one positive rank and report whether the first k may change."""
    touched = False
    if before < 0:
        pos = bisect_left(ordered, before)
        if (after < 0 and (not pos or ordered[pos - 1] < after) and
                (pos + 1 == len(ordered) or after < ordered[pos + 1])):
            ordered[pos] = after
            return False
        ordered.pop(pos)
        touched = pos < k
    if after < 0:
        pos = bisect_left(ordered, after)
        ordered.insert(pos, after)
        touched = touched or pos < k
    return touched


def _reply(ordered, k, mask):
    if not ordered:
        return tuple(range(k))
    result = [key & mask for key in ordered[:k]]
    if len(result) < k:
        positive = set(result)
        for i in range(k):
            if i not in positive:
                result.append(i)
                if len(result) == k:
                    break
    return tuple(result)


def make(vocabulary, k):
    ids = {word: i for i, word in enumerate(vocabulary)}
    bits = (len(ids) - 1).bit_length()
    mask = (1 << bits) - 1
    previous = None
    packed = {}
    ordered = []
    answer = None

    def rank(document):
        nonlocal previous, packed, ordered, answer
        if document == previous:
            return answer
        changes = None if previous is None else _changes(previous, document, ids)
        previous = document

        if changes is None:
            counts = Counter(_RUN.findall(document))
            fresh = {i: i - (c << bits) for w, c in counts.items()
                     if (i := ids.get(w)) is not None}
            if answer is not None and fresh == packed:
                return answer
            packed = fresh
            ordered = sorted(fresh.values())
        elif not changes:
            return answer
        else:
            # Negative keys represent positive counts. The nonnegative ID
            # itself serves as the implicit key at count zero.
            rebuild = len(changes) > max(4, min(64, len(ordered) // 8))
            refresh = rebuild
            for i, delta in changes.items():
                before = packed.get(i, i)
                after = before - (delta << bits)
                if after < 0:
                    packed[i] = after
                else:
                    del packed[i]
                if not rebuild:
                    if _move(ordered, before, after, k):
                        refresh = True
            if rebuild:
                ordered = sorted(packed.values())
            if not refresh:
                return answer

        answer = _reply(ordered, k, mask)
        return answer

    return rank
