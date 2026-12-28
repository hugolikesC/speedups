"""Rank vocabulary tokens across complete byte snapshots."""

import re
from bisect import bisect_left, insort
from collections import Counter

_runs = re.compile(rb"[A-Za-z_0-9]+").findall
_gap = re.compile(rb"[^A-Za-z_0-9]").search


def _shared(a, b, limit, tail=False):
    """Verified common length at one end, possibly short by up to 96 bytes."""
    if limit < 96:
        return 0
    if tail:
        if not b.endswith(a[-96:]):
            return 0
    elif not b.startswith(a[:96]):
        return 0

    lo = 96
    while limit - lo > 96:
        mid = (limit + lo) // 2
        if tail:
            same = b.startswith(a[len(a) - mid:len(a) - lo], len(b) - mid)
        else:
            same = b.startswith(a[lo:mid], lo)
        if same:
            lo = mid
        else:
            limit = mid - 1
    return lo


def _marker(data):
    """Find a separator, optionally extended by a frequent record prefix."""
    start = (len(data) - 4096) // 2
    sample = data[start:start + 4096]
    best = None
    error = 65
    for offset in (0, 1024, 2048, 3072):
        gap = _gap(sample, offset, offset + 256)
        if gap is None:
            continue
        pos = gap.start()
        # Long, non-overlapping markers can group very short repeated rows.
        for size in (1, 2, 3, 4, 5, 6, 64, 256, 512):
            marker = sample[pos:pos + size]
            hits = sample.count(marker)
            if 4 <= hits <= 12:
                return marker
            if hits >= 2 and abs(hits - 8) < error:
                best = marker
                error = abs(hits - 8)
            if hits < 4:
                break
    return best


def _cancel(a, b, marker):
    """Cancel identical complete pieces with their multiplicities."""
    # Every piece except the first has an implicit copy of the marker.
    # Bound splitting in case the sample understated the true frequency.
    left = a.split(marker, len(a) // 48)
    right = b.split(marker, len(b) // 48)
    before = left.pop(0)
    after = right.pop(0)
    if before == after:
        before = after = b""

    removed = Counter(left)
    added = [after]
    for piece in right:
        copies = removed.get(piece, 0)
        if not copies:
            added.append(piece)
        elif copies == 1:
            del removed[piece]
        else:
            removed[piece] = copies - 1

    # Restore even the word bytes of a multi-byte marker on each survivor.
    return marker.join([before, *removed.elements()]), marker.join(added)


def _changes(old, new):
    """Return text to remove and add, or None to rebuild from the snapshot."""
    n = min(len(old), len(new))
    if n < 512:
        return None

    left = _shared(old, new, n)
    right = _shared(old, new, n - left, True)
    if left:
        gap = _gap(old[max(0, left - 128):left][::-1])
        if gap is None:
            gap = _gap(old[left - 1::-1])
        left = left - gap.start() if gap else 0
    if right:
        gap = _gap(old, len(old) - right)
        right = len(old) - gap.start() if gap else 0

    a = old[left:len(old) - right]
    b = new[left:len(new) - right]
    if min(len(a), len(b)) >= 4096:
        # Probe only to decide whether to try splitting. These tests never
        # certify that a piece can be omitted from the exact difference.
        if any(a[i:i + 64] in b for i in (len(a) // 2, len(a) // 4, len(a) * 3 // 4)):
            marker = _marker(a)
            if marker:
                a, b = _cancel(a, b, marker)
    if len(a) + len(b) >= len(new) * 3 // 4:
        return None
    return a, b


def make(vocabulary, k):
    """Create a fresh single-stream ranking function."""
    width = len(vocabulary)
    lookup = dict(zip(vocabulary, range(width))).get
    keys = {}
    order = []
    previous = None
    answer = None

    def query(document):
        nonlocal previous, keys, order, answer
        if document == previous:
            return answer

        parts = None if previous is None else _changes(previous, document)
        if parts is None:
            fresh = {}
            for word, count in Counter(_runs(document)).items():
                index = lookup(word)
                if index is not None:
                    fresh[index] = index - width * count
            if answer is None or fresh != keys:
                keys = fresh
                order = sorted(keys.values())
                answer = None
        else:
            deleted, inserted = parts
            delta = Counter(_runs(inserted))
            for word, count in Counter(_runs(deleted)).items():
                delta[word] -= count

            # Each positive count has a negative key. A zero has key = ID.
            cutoff = order[k - 1] if len(order) >= k else width
            moves = []
            for word, change in delta.items():
                if not change:
                    continue
                index = lookup(word)
                if index is None:
                    continue
                before = keys.get(index, index)
                after = before - width * change
                if before <= cutoff or after <= cutoff:
                    answer = None
                if after < 0:
                    keys[index] = after
                else:
                    del keys[index]
                if len(moves) <= 32:
                    moves.append((before, after))

            if len(moves) > 32:
                order = sorted(keys.values())
            else:
                for before, after in moves:
                    if before < 0:
                        order.pop(bisect_left(order, before))
                    if after < 0:
                        insort(order, after)

        if answer is None:
            result = [key % width for key in order[:k]]
            if len(result) < k:
                for index in range(k):
                    if index not in keys:
                        result.append(index)
                        if len(result) == k:
                            break
            answer = tuple(result)
        previous = document
        return answer

    return query
