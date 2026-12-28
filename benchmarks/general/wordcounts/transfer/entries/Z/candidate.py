"""Incremental vocabulary rankings from complete, immutable byte snapshots."""

from bisect import bisect_left, insort
from collections import Counter


_WORD = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz"
_TABLE = bytes(c if c in _WORD else 32 for c in range(256))
_GRAIN = 64


def _extent(view, new, i, j, limit, backwards=False):
    """Certify contiguous equal chunks using successively smaller probes."""
    if limit < _GRAIN:
        return 0
    if backwards:
        if not new.endswith(view[i - _GRAIN:i], 0, j):
            return 0
    elif not new.startswith(view[i:i + _GRAIN], j):
        return 0

    matched = _GRAIN
    size = limit - matched
    while size >= _GRAIN:
        if backwards:
            end = i - matched
            fits = new.endswith(view[end - size:end], 0, j - matched)
        else:
            start = i + matched
            fits = new.startswith(view[start:start + size], j + matched)
        if fits:
            matched += size
            if matched == limit:
                break
        size //= 2
    return matched


def _inside(old, view, new, a, b, c, d, depth):
    """Find ordered exact matches inside a pair of remaining gaps."""
    n = min(b - a, d - c)
    if not depth or n < 1024:
        return
    # Try equal displacement first. A shifted anchor can be anywhere in
    # the corresponding gap. The second sample helps if the middle changed.
    for offset in ((n - _GRAIN) // 2, n // 4):
        i = a + offset
        anchor = old[i:i + _GRAIN]
        j = c + offset
        if new.startswith(anchor, j):
            break
        aligned_right = d - (b - i)
        if c <= aligned_right != j and new.startswith(anchor, aligned_right):
            j = aligned_right
            break
        j = new.find(anchor, c, d)
        if j >= 0:
            break
    else:
        return

    left = _extent(view, new, i, j, min(i - a, j - c), True)
    u, v = i + _GRAIN, j + _GRAIN
    right = _extent(view, new, u, v, min(b - u, d - v))
    if left + _GRAIN + right < 256:
        return
    yield from _inside(old, view, new, a, i - left, c, j - left, depth - 1)
    yield i - left, j - left, left + _GRAIN + right
    yield from _inside(old, view, new, u + right, b, v + right, d, depth - 1)


def _matches(old, new):
    view = memoryview(old)
    m, n = len(old), len(new)
    front = _extent(view, new, 0, 0, min(m, n))
    back = _extent(view, new, m, n, min(m, n) - front, True)
    if front:
        yield 0, 0, front
    yield from _inside(old, view, new, front, m - back, front, n - back, 4)
    if back:
        yield m - back, n - back, back


def _edge(data, a, b, first):
    """Trim inward to a separator, including it in the common region."""
    size = _GRAIN
    while a < b:
        start, end = (a, min(b, a + size)) if first else (max(a, b - size), b)
        chunk = data[start:end].translate(_TABLE)
        pos = chunk.find(b" ") if first else chunk.rfind(b" ")
        if pos >= 0:
            return start + pos if first else start + pos + 1
        if first:
            a = end
        else:
            b = start
        size = min(size * 2, 65536)
    return a


def _changes(old, new):
    """Return removed and added byte fragments, or None for full extraction."""
    m, n = len(old), len(new)
    if n < 256 or m < 256 or m > 2 * n:
        return None
    gaps = []
    u = v = shared = 0
    for i, j, length in _matches(old, new):
        end = i + length
        a = _edge(old, i, end, True) if i or j else i
        b = _edge(old, a, end, False) if end < m or j + length < n else end
        if a >= b:
            continue
        shift = j - i
        if u < a or v < a + shift:
            gaps.append((u, a, v, a + shift))
        u, v = b, b + shift
        shared += b - a

    # Avoid processing both sides when the new snapshot alone costs less.
    if m + n - 2 * shared >= n:
        return None
    if u < m or v < n:
        gaps.append((u, m, v, n))
    removed = b" ".join(old[a:b] for a, b, _, _ in gaps if a < b)
    added = b" ".join(new[c:d] for _, _, c, d in gaps if c < d)
    return removed, added


def _runs(data):
    # Runs beginning with a digit cannot occur in the vocabulary.
    return Counter(data.translate(_TABLE).split())


def make(vocabulary, k):
    ids = dict(zip(vocabulary, range(len(vocabulary))))
    # A key is -count * 2**shift + ID. Low bits recover the ID even for
    # negative keys. Only positive-count IDs need entries in the ranking.
    shift = (len(vocabulary) - 1).bit_length()
    mask = (1 << shift) - 1
    previous = b""
    answer = tuple(range(k))
    scores = {}
    order = []

    def query(document):
        nonlocal previous, answer, scores, order
        if document == previous:
            return answer

        changes = _changes(previous, document)
        previous = document
        if changes is None:
            scores = {i: i - (count << shift)
                      for word, count in _runs(document).items()
                      if (i := ids.get(word)) is not None}
            order = sorted(scores.values())
        else:
            removed, added = changes
            delta = _runs(added)
            delta.subtract(_runs(removed))
            updates = []
            # Keep the old answer if every changed key stays below the
            # winners in rank, meaning strictly greater than the cutoff.
            cutoff = order[k - 1] if len(order) >= k else 0
            refresh = False
            for word, difference in delta.items():
                if not difference:
                    continue
                i = ids.get(word)
                if i is None:
                    continue
                before = scores.get(i, i)
                after = before - (difference << shift)
                if after < 0:
                    scores[i] = after
                else:
                    del scores[i]
                if before <= cutoff or after <= cutoff:
                    refresh = True
                if len(updates) <= 24:  # One extra pair signals a fresh sort.
                    updates.append((before, after))

            if not updates:
                return answer
            if len(updates) > 24:
                order = sorted(scores.values())
            else:
                for before, after in updates:
                    if before < 0:
                        order.pop(bisect_left(order, before))
                    if after < 0:
                        insort(order, after)
            if not refresh:
                return answer

        winners = [value & mask for value in order[:k]]
        if len(winners) < k:
            for i in range(k):
                if i not in scores:
                    winners.append(i)
                    if len(winners) == k:
                        break
        answer = tuple(winners)
        return answer

    return query
