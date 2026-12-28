"""Online vocabulary rankings using unchanged runs between exact separators."""

from bisect import bisect_left
from collections import Counter


_TABLE = bytes(c if 65 <= c <= 90 or 97 <= c <= 122 or c == 95 or 48 <= c <= 57
               else 32 for c in range(256))
_GRAIN = 64


def _extend(a, b, x, y, limit, back=False):
    """Match a multiple of the grain, starting or ending at x and y."""
    if limit < _GRAIN:
        return 0
    start = -_GRAIN if back else 0
    if not b.startswith(a[x + start:x + start + _GRAIN], y + start):
        return 0
    size = 1 << (limit.bit_length() - 1)
    used = 0
    while size >= _GRAIN:
        if used + size <= limit:
            delta = -used - size if back else used
            if b.startswith(a[x + delta:x + delta + size], y + delta):
                used += size
        size >>= 1
    return used


def _gaps(a, b, x, end, y, stop, depth, out):
    """Exclude a verified interior island and search both remaining gaps."""
    length = end - x
    if depth and min(length, stop - y) >= 1024:
        for part in (2, 1, 3):
            p = x + length * part // 4 - _GRAIN // 2
            key = a[p:p + _GRAIN]
            # Try alignment from each edge, then allow an arbitrary shift.
            q = y + p - x
            if q + _GRAIN > stop or not b.startswith(key, q):
                q = stop - (end - p)
                if q < y or not b.startswith(key, q):
                    q = b.find(key, y, stop)
                    if q < 0:
                        continue
            before = _extend(a, b, p, q, min(p - x, q - y), True)
            after = _extend(a, b, p + _GRAIN, q + _GRAIN,
                            min(end - p, stop - q) - _GRAIN)
            lo, hi = p - before, p + _GRAIN + after
            # Both outside edges must be separators. A matching substring
            # inside one long identifier cannot be used in isolation.
            left = a.find(b" ", lo, hi)
            right = a.rfind(b" ", lo, hi) + 1
            if left < 0 or right - left < 256:
                continue
            shift = q - p
            _gaps(a, b, x, left, y, left + shift, depth - 1, out)
            _gaps(a, b, right, end, right + shift, stop, depth - 1, out)
            return
    out.append((x, end, y, stop))


def _changes(a, b):
    """Return signed run-count changes, or None to recount the new version."""
    n, m = len(a), len(b)
    if min(n, m) < 512 or 2 * abs(n - m) > m:
        return None
    common = min(n, m)
    head = _extend(a, b, 0, 0, common)
    cut = a.rfind(b" ", 0, head) + 1
    tail = _extend(a, b, n, m, common - cut, True)
    pos = a.find(b" ", n - tail)
    keep = 0 if pos < 0 else n - pos
    gaps = []
    _gaps(a, b, cut, n - keep, cut, m - keep, 3, gaps)
    if 2 * sum(v - u + t - s for u, v, s, t in gaps) > m:
        return None

    # An inserted space between disjoint gaps prevents artificial joins.
    removed = b" ".join(a[u:v] for u, v, _, _ in gaps)
    added = b" ".join(b[s:t] for _, _, s, t in gaps)
    delta = Counter(added.split())
    for word, count in Counter(removed.split()).items():
        delta[word] -= count
    return delta


def make(vocabulary, k):
    ids = dict(zip(vocabulary, range(len(vocabulary))))
    shift = (len(vocabulary) - 1).bit_length()
    mask = (1 << shift) - 1
    previous = b""
    keys = {}
    order = []
    answer = tuple(range(k))

    def rank(document):
        nonlocal previous, keys, order, answer
        data = document.translate(_TABLE)
        if data == previous:
            return answer

        delta = _changes(previous, data)
        changed = False
        if delta is None:
            # A whole digit-led run can never be a vocabulary key.
            counts = Counter(data.split())
            keys = {}
            for token, count in counts.items():
                i = ids.get(token)
                if i is not None:
                    keys[i] = i - (count << shift)
            order = sorted(keys.values())
            changed = True
        else:
            updates = []
            for token, diff in delta.items():
                if not diff:
                    continue
                i = ids.get(token)
                if i is None:
                    continue
                old = keys.get(i, i)
                new = old - (diff << shift)
                if new < 0:
                    keys[i] = new
                else:
                    del keys[i]
                updates.append((old, new))

            if len(updates) > 32:
                order = sorted(keys.values())
                changed = True
            else:
                for old, new in updates:
                    if old < 0:
                        at = bisect_left(order, old)
                        order.pop(at)
                        if at < k:
                            changed = True
                    if new < 0:
                        at = bisect_left(order, new)
                        order.insert(at, new)
                        if at < k:
                            changed = True

        if changed:
            top = [key & mask for key in order[:k]]
            if len(top) < k:
                # Among the first k IDs there are enough zero-count fillers.
                for i in range(k):
                    if i not in keys:
                        top.append(i)
                        if len(top) == k:
                            break
            answer = tuple(top)
        previous = data
        return answer

    return rank
