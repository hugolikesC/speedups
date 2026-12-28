"""Online maps and stable top positions with exact reuse of contiguous runs."""

from functools import cache
from itertools import groupby, repeat


def _unit(items):
    """Try short periods. A candidate is accepted only by a full equality."""
    n = len(items)
    if n >= 16:
        stop = min(n // 2, 128) + 1
        pos = 0
        for _ in range(3):
            try:
                pos = items.index(items[0], pos + 1, stop)
            except ValueError:
                break
            if items[-1 - pos] == items[-1] and items[1] == items[pos + 1]:
                if n % pos == 0:
                    base = items[:pos]
                    if base * (n // pos) == items:
                        return base
                elif items[pos:] == items[:-pos]:
                    return items[:pos]
    return items


def _edge(a, b, limit, back):
    """Longest common edge by comparing only the undecided slice."""
    m, n = len(a), len(b)
    lo, hi = 0, limit
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if back:
            equal = a[m - mid:m - lo] == b[n - mid:n - lo]
        else:
            equal = a[lo:mid] == b[lo:mid]
        if equal:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _runs(old, new):
    """Return prefix length and old origin, suffix length and old origin."""
    m, n = len(old), len(new)
    limit = min(m, n)
    if limit < 32:
        return None
    p = _edge(old, new, limit, False) if old[0] == new[0] else 0
    q = _edge(old, new, limit - p, True) if old[-1] == new[-1] else 0
    if 2 * (p + q) >= limit:
        return p, 0, q, m - q

    # A sliding window can change both ends. Probe one anchor each way.
    try:
        start = old.index(new[0], 1)
    except ValueError:
        start = m
    width = min(m - start, n)
    if 2 * width >= limit and old[start:start + width] == new[:width]:
        if m == n and new[width:] == old[:start]:
            return width, start, start, 0
        return width, start, 0, 0
    try:
        start = new.index(old[0], 1)
    except ValueError:
        return None
    width = n - start
    if 2 * width >= limit and width <= m and new[start:] == old[:width]:
        return 0, 0, width, 0
    return None


def _period_top(values, length, k):
    """Repeat equal-value offsets in position order, including a partial lap."""
    width = len(values)
    if width == 1:
        return tuple(range(k))
    key = values.__getitem__
    ordered = sorted(range(width), key=key, reverse=True)
    answer = []
    for _, group in groupby(ordered, key):
        offsets = tuple(group)
        for base in range(0, length, width):
            for offset in offsets:
                if base + offset >= length:
                    break
                answer.append(base + offset)
                if len(answer) == k:
                    return tuple(answer)


def _front(values, k, old, runs):
    """Rank survivors of an order-preserving splice and the inserted gap."""
    n = len(values)
    if runs and old and 4 * k < n:
        p, head, q, tail = runs
        if n - p - q <= n // 4 and not (p and q and head + p > tail):
            ids = []
            for i in old:
                if head <= i < head + p:
                    ids.append(i - head)
                elif tail <= i < tail + q:
                    ids.append(i - tail + n - q)
            count = len(ids)
            if count >= k:
                if p + q < n:
                    ids.extend(range(p, n - q))
                    ids.sort()
                    ids.sort(key=values.__getitem__, reverse=True)
                return tuple(ids[:count])
    order = sorted(range(n), key=values.__getitem__, reverse=True)
    return tuple(order[:max(k + 8, k * 2)])


class _Memo(dict):
    """One value per key. Keep a conservative reverse index for watched reads."""

    def __init__(self, score, post, fields):
        super().__init__()
        self.score = score
        self.finish = cache(post)
        self.fields = fields
        self.users = {} if fields is None else {name: set() for name in fields}
        self.seen = set()

    def __missing__(self, item):
        if self.fields is None:
            raw = self.score(item)
        else:
            self.seen.add(item)

            def read(name):
                self.users[name].add(item)
                return self.fields[name]

            raw = self.score(item, read)
        value = self.finish(raw)
        self[item] = value
        return value

    def invalidate(self, changes):
        touched = False
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                keys = self.users[name]
                if keys:
                    touched = True
                    for key in keys:
                        self.pop(key, None)
                    keys.clear()
        return touched

    def trim(self, capacity, unit, values):
        if self.finish.cache_info().currsize > capacity:
            self.finish.cache_clear()
        if len(self) <= capacity and len(self.seen) <= capacity:
            return
        # Plain runs can keep the aligned tuple alone. Watched runs must
        # also keep all of their read subscriptions.
        self.clear()
        if self.fields is not None:
            if len(unit) <= capacity:
                self.update(zip(unit, values))
            self.seen = set(self)
            for keys in self.users.values():
                keys.intersection_update(self.seen)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._capacity = capacity
        self._memo = _Memo(score, post, self._fields) if capacity else None
        self._keys = self._values = self._leaders = ()

    def _fresh(self, items):
        if self._fields is None:
            scores = map(self._score, items)
        else:
            scores = map(self._score, items, repeat(self._fields.__getitem__))
        return tuple(map(self._post, scores))

    def apply(self, items, changes):
        memo = self._memo
        k = self._k
        previous, previous_top = self._values, self._leaders
        if changes:
            if memo is None:
                self._fields.update(changes)
            elif memo.invalidate(changes):
                self._keys = self._values = self._leaders = ()
        if not items:
            return ()
        if items == self._keys:
            if k is None:
                return self._values
            if self._leaders:
                return self._leaders[:k]

        unit = _unit(items)
        runs = None
        if memo is None or (not memo and len(unit) > self._capacity
                            and len(set(unit[:16])) >= 14):
            # An over-budget cold stream with little apparent repetition
            # can skip both dictionaries and dependency tracing.
            values = self._fresh(unit)
        elif unit == self._keys:
            values = self._values
        else:
            runs = _runs(self._keys, unit)
            if runs:
                p, head, q, tail = runs
                keys = unit[p:len(unit) - q]
                gap = tuple(map(memo.__getitem__, keys)) if memo else self._fresh(keys)
                values = previous[head:head + p] + gap + previous[tail:tail + q]
            elif (self._fields is None and len(unit) >= 16
                  and memo.keys().isdisjoint(unit[:16]) and len(set(unit[:16])) >= 14
                  and (not self._keys or unit[0] not in self._keys)):
                # Cold start. Keep aligned tuples but defer building a key
                # index until a later request actually loses alignment.
                values = self._fresh(unit)
                memo.clear()
            else:
                if not memo and self._keys:
                    memo.update(zip(self._keys, previous))
                values = tuple(map(memo.__getitem__, unit))
            if memo:
                memo.trim(self._capacity, unit, values)

        leaders = ()
        if len(unit) < len(items):
            if k is None:
                copies, extra = divmod(len(items), len(unit))
                answer = values * copies + values[:extra]
            else:
                answer = _period_top(values, len(items), k)
        elif k is None:
            answer = values
        else:
            if previous_top and values == previous:
                leaders = previous_top
            else:
                if previous_top and not runs and 4 * k < len(values):
                    # Even if keys or fields changed, equal final scores
                    # certify rank reuse independently of their provenance.
                    runs = _runs(previous, values)
                leaders = _front(values, k, previous_top, runs)
            answer = leaders[:k]
        if len(unit) <= self._capacity:
            self._keys, self._values, self._leaders = unit, values, leaders
        else:
            self._keys = self._values = self._leaders = ()
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
