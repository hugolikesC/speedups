"""Online map and stable top-k with exact repetition and overlap checks."""

from collections import defaultdict
from heapq import nlargest
from itertools import chain, groupby, islice, repeat
from math import isqrt


def _tiled(xs, p):
    """Use bounded scratch on very long inputs, including ranked queries."""
    n = len(xs)
    if n <= 4096:
        q, r = divmod(n, p)
        return xs == xs[:p] * q + xs[:r]
    block = xs[:p] * (4096 // p)
    width = len(block)
    end = n - n % width
    for offset in range(0, end, width):
        if xs[offset:offset + width] != block:
            return False
    return xs[end:] == block[:n - end]


def _period(xs):
    """Try a few anchor distances. Only full equality can accept a period."""
    n = len(xs)
    anchor = 0
    if xs[0] == xs[1]:
        anchor = 2
        while anchor < 8 and xs[anchor] == xs[0]:
            anchor += 1
        if anchor == 8:
            return 0
    pos = anchor
    stop = anchor + min(n // 2, 1024) + 1
    for _ in range(3):
        try:
            pos = xs.index(xs[anchor], pos + 1, stop)
        except ValueError:
            break
        p = pos - anchor
        if (p > 1 and xs[p] == xs[0] and xs[p + 1] == xs[1]
                and xs[-1] == xs[(n - 1) % p] and xs[n // 2] == xs[(n // 2) % p]):
            if _tiled(xs, p):
                return p
    return 0


def _runs(xs):
    """Abandon fragmented data before constructing a long run index."""
    keys, lengths = [], []
    limit = len(xs) // 6
    for key, group in groupby(xs):
        if len(keys) == limit:
            return None
        keys.append(key)
        if len(xs) <= 4096:
            lengths.append(len(list(group)))
        else:
            length = 0
            while True:
                chunk = len(list(islice(group, 4096)))
                length += chunk
                if chunk < 4096:
                    break
            lengths.append(length)
    return tuple(keys), lengths


def _overlap(old, xs):
    """Return old offset, new offset and length for one verified overlap."""
    m, n = len(old), len(xs)
    half = (n + 1) // 2
    if m < half:
        return None
    for left, right, forward in ((old, xs, True), (xs, old, False)):
        try:
            i = left.index(right[0], 0, min(513, len(left) - half + 1))
        except ValueError:
            continue
        size = min(len(left) - i, len(right))
        if left[i + size - 1] == right[size - 1] and left[i:i + size] == right[:size]:
            return (i, 0, size) if forward else (0, i, size)
    return None


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 16 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _shifted_top(old, winners, match, values):
    """A translated cutoff can certify the winners without rescanning scores."""
    if winners is None:
        return None
    i, j, size = match
    k, n = len(winners), len(values)
    if k + n - size > n // 3:
        return None
    shift = j - i
    # Every surviving old loser is strictly below this virtual boundary,
    # even if the old kth position itself disappeared.
    threshold = old[winners[-1]]
    boundary = winners[-1] + shift
    keep = [x + shift for x in winners if i <= x < i + size]
    carried = len(keep)
    for x in chain(range(j), range(j + size, n)):
        v = values[x]
        if v > threshold or (v == threshold and x <= boundary):
            keep.append(x)
    if len(keep) < k:
        return None
    if len(keep) == carried:
        return tuple(keep)
    keep.sort()
    keep.sort(key=values.__getitem__, reverse=True)
    return tuple(keep[:k])


def _period_top(values, n, k):
    """Merge equal-scoring residues in position order, including a short tail."""
    p = len(values)
    if k == 1:
        return _top(values, 1)
    if values.count(values[0]) == p:
        return tuple(range(k))
    order = _top(values, min(k, p))
    out = []
    i = 0
    while len(out) < k:
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        if j == i + 1:
            start = order[i]
            out.extend(range(start, min(n, start + p * (k - len(out))), p))
        else:
            residues = order[i:j]
            for offset in range(0, n, p):
                for index in residues:
                    pos = offset + index
                    if pos >= n:
                        break
                    out.append(pos)
                    if len(out) == k:
                        return tuple(out)
        i = j
    return tuple(out)


def _run_top(values, lengths, k):
    starts = [0]
    for length in lengths:
        starts.append(starts[-1] + length)
    out = []
    for i in _top(values, min(k, len(values))):
        start = starts[i]
        out.extend(range(start, min(starts[i + 1], start + k - len(out))))
        if len(out) == k:
            break
    return tuple(out)


def _looks_new(xs, table):
    """A sampling miss only changes whether we attempt memoization."""
    size = min(256, isqrt(len(xs)))
    sample = xs[:size] + xs[-size:]
    distinct = set(sample)
    return len(distinct) == len(sample) and (not table or table.keys().isdisjoint(distinct))


class _Kernel:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post = score, post
        self.fields = None if initial is None else initial.copy()
        self.k, self.capacity = k, capacity
        self.table, self.posts = {}, {}
        self.users = defaultdict(set)
        self.exclusive = False
        self.panel = self.values = self.ranked = None

    def _replace(self, changes):
        stale = None
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                affected = self.users.pop(name, None)
                if affected:
                    if stale is None:
                        stale = affected
                    else:
                        stale.update(affected)
        if stale:
            if len(stale) == len(self.table):
                self.table.clear()
                self.users.clear()
            else:
                for key in stale:
                    self.table[key] = None
            self.panel = self.values = self.ranked = None
            self.exclusive = False

    def _gather(self, xs):
        table = self.table
        if table.get(xs[0]) is None or table.get(xs[-1]) is None:
            return None
        try:
            values = tuple(map(table.__getitem__, xs))
        except KeyError:
            return None
        if self.fields is None or None not in values:
            return values
        return None

    def _fill(self, keys):
        """Evaluate a cacheable piece. None is reserved for an invalid key."""
        if len(keys) >= 16 and self.table:
            known = self._gather(keys)
            if known is not None:
                return known
        fields, users = self.fields, self.users
        table, posts = self.table, self.posts
        score, post = self.score, self.post

        def read(name):
            users[name].add(key)
            return fields[name]

        out = []
        for key in keys:
            value = table.get(key)
            if value is None:
                raw = score(key) if fields is None else score(key, read)
                value = posts.get(raw)
                if value is None:
                    value = post(raw)
                    if len(posts) == self.capacity:
                        posts.clear()
                    posts[raw] = value
                table[key] = value
            out.append(value)
        return tuple(out)

    def _admit(self, xs):
        # The whole normalized sequence fits, so it can survive compaction.
        old = self.panel
        if old == xs:
            return self.values
        isolated = not self.table
        ranked = None
        match = _overlap(old, xs) if old is not None and len(xs) >= 32 else None
        if match:
            i, j, size = match
            result = self.values[i:i + size]
            if size < len(xs):
                fringe = self._fill(xs[:j] + xs[j + size:])
                result = fringe[:j] + result + fringe[j:]
            ranked = _shifted_top(self.values, self.ranked, match, result)
        else:
            result = self._fill(xs)
        if len(self.table) > self.capacity:
            if match and self.exclusive and len(old) - size <= size // 4:
                # The old panel was a bijection onto the table. No dropped
                # key occurs inside the overlap, but it can reenter at an edge.
                drop = set(old[:i] + old[i + size:])
                drop.difference_update(xs[:j], xs[j + size:])
                for key in drop:
                    del self.table[key]
                for bucket in self.users.values():
                    bucket.difference_update(drop)
            else:
                self.table = dict(zip(xs, result))
                if self.users:
                    keep = set(self.table)
                    for bucket in self.users.values():
                        bucket.intersection_update(keep)
            isolated = True
        self.exclusive = isolated and len(self.table) == len(xs)
        self.panel, self.values, self.ranked = xs, result, ranked
        return result

    def _bulk(self, keys):
        """No read tracking or admissions on a scan larger than the store."""
        if self.fields is None:
            raw = map(self.score, keys)
        else:
            raw = map(self.score, keys, repeat(self.fields.__getitem__))
        if len(keys) < 16:
            return tuple(map(self.post, raw))
        raw = tuple(raw)
        posts = self.posts
        if _looks_new(raw, posts):
            return tuple(map(self.post, raw))
        local = dict.fromkeys(raw)
        for x in local:
            value = posts.get(x)
            local[x] = self.post(x) if value is None else value
        return tuple(map(local.__getitem__, raw))

    def _evaluate(self, xs):
        if len(xs) <= self.capacity:
            return self._admit(xs)
        if len(xs) == 1:
            return self._bulk(xs)
        table = self.table
        if table and len(xs) >= 16:
            known = self._gather(xs)
            if known is not None:
                return known
        if len(xs) >= 64 and _looks_new(xs, table):
            return self._bulk(xs)
        # Oversize duplicate-heavy frames can still have a cacheable vocabulary.
        local = dict.fromkeys(xs)
        if len(local) <= self.capacity:
            self._admit(tuple(local))
            return tuple(map(self.table.__getitem__, xs))
        if not table:
            if len(local) == len(xs):
                return self._bulk(xs)
            local = dict(zip(local, self._bulk(local)))
        else:
            missing = []
            for key in local:
                value = table.get(key)
                if value is None:
                    missing.append(key)
                else:
                    local[key] = value
            if missing:
                local.update(zip(missing, self._bulk(missing)))
        return tuple(map(local.__getitem__, xs))

    def apply(self, items, changes):
        if changes:
            self._replace(changes)
        n, k = len(items), self.k
        if not n:
            return ()
        if items == self.panel:
            if k is None:
                return self.values
            if self.ranked is not None:
                return self.ranked
        if n == 1 and k is not None:
            return (0,)
        if (n > 1 and items[0] == items[1] == items[-1] == items[n // 2]
                and items.count(items[0]) == n):
            if k is not None:
                return tuple(range(k))
            return self._evaluate(items[:1]) * n

        if n >= 16:
            p = _period(items)
            if p:
                values = self._evaluate(items[:p])
                if k is not None:
                    return _period_top(values, n, k)
                q, r = divmod(n, p)
                return values * q + values[:r]

            if n >= 48 and ((items[0] == items[1]) + (items[-1] == items[-2])
                            + (items[n // 2] == items[n // 2 + 1]) >= 2):
                runs = _runs(items)
                if runs:
                    keys, lengths = runs
                    values = self._evaluate(keys)
                    if k is not None:
                        return _run_top(values, lengths, k)
                    return tuple(chain.from_iterable(map(repeat, values, lengths)))

        values = self._evaluate(items)
        if k is None:
            return values
        if n <= self.capacity:
            if self.ranked is None:
                self.ranked = _top(values, k)
            return self.ranked
        return _top(values, k)


def make(score, post, initial, k, capacity):
    return _Kernel(score, post, initial, k, capacity)
