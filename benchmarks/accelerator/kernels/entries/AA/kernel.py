"""Bounded online map and ranking with exact period and output reuse."""

from collections import OrderedDict, defaultdict
from itertools import groupby, islice


def _block(items):
    """Try a few short periods, allowing a final incomplete copy."""
    n = len(items)
    if n < 16:
        return items
    stop = min(64, n // 2) + 1
    p = 0
    for _ in range(4):
        try:
            p = items.index(items[0], p + 1, stop)
        except ValueError:
            break
        if items[1] != items[p + 1] or items[-1] != items[(n - 1) % p]:
            continue
        if p == 1:
            if items.count(items[0]) == n:
                return items[:1]
        elif items[:-p] == items[p:]:
            return items[:p]
    return items


def _answer(values, n, k):
    p = len(values)
    if k is None:
        if p == n:
            return values
        whole, tail = divmod(n, p)
        return values * whole + values[:tail]
    if p == 1:
        return tuple(range(k))
    if k == 1:
        return (values.index(max(values)),)

    # A large tie at the maximum settles a small top-k without a sort.
    if p == n and 8 * k <= n:
        best = max(values)
        count = values.count(best)
        if count == n:
            return tuple(range(k))
        if count >= k:
            winners = []
            pos = -1
            for _ in range(k):
                pos = values.index(best, pos + 1)
                winners.append(pos)
            return tuple(winners)

    # Unrelated keys can still produce periodic final scores. A partial
    # period inside an already shortened block would not prove this.
    if p == n and n >= 32:
        values = _block(values)
        p = len(values)
        if p == 1:
            return tuple(range(k))

    key = values.__getitem__
    order = sorted(range(p), key=key, reverse=True)
    if p == n:
        return tuple(order[:k])

    # Enumerate cycles *inside* each tie so that tied offsets from the
    # same cycle precede every occurrence from a later cycle.
    winners = []
    for _, group in groupby(order, key):
        offsets = tuple(group)
        for base in range(0, n, p):
            for offset in offsets:
                if base + offset >= n:
                    break
                winners.append(base + offset)
                if len(winners) == k:
                    return tuple(winners)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._limit = capacity
        self._sources = OrderedDict()   # source key -> final integer
        self._posts = OrderedDict()     # score -> final integer
        self._deps = {}
        self._users = defaultdict(set)
        self._last = None

    def _remove(self, x):
        value = self._sources.pop(x)
        for field in self._deps.pop(x, ()):
            users = self._users[field]
            users.remove(x)
            if not users:
                del self._users[field]
        return value

    def _compute(self, x, keep, scratch):
        fields = self._fields
        if fields is None:
            raw = self._score(x)
        elif not keep:
            raw = self._score(x, fields.__getitem__)
        else:
            used = set()

            def read(field):
                used.add(field)
                return fields[field]

            raw = self._score(x, read)
            if used:
                self._deps[x] = used
                for field in used:
                    self._users[field].add(x)

        posts = self._posts
        value = scratch.get(raw) if scratch is not None else None
        if value is None:
            value = posts.get(raw)
            if value is None:
                value = self._post(raw)
                if self._limit:
                    posts[raw] = value
                    if len(posts) > self._limit:
                        posts.popitem(last=False)
            else:
                posts.move_to_end(raw)
            if scratch is not None:
                scratch[raw] = value
        if keep:
            self._sources[x] = value
        return value

    def _resolve(self, block, active):
        limit, sources = self._limit, self._sources
        if len(active) <= limit:
            for x in active:
                if x not in sources:
                    self._compute(x, True, None)
            values = tuple(map(sources.__getitem__, block))
        else:
            # Only the first limit distinct keys need persistent read traces.
            # Keep all old hits usable until the entire frame is resolved.
            scratch = {}
            for i, x in enumerate(active):
                value = sources.get(x)
                if value is None:
                    value = self._compute(x, i < limit, scratch)
                active[x] = value
            values = tuple(map(active.__getitem__, block))

        if len(sources) > limit:
            for x in islice(active, limit):
                sources.move_to_end(x)
            while len(sources) > limit:
                self._remove(next(iter(sources)))
        return values

    def apply(self, items, changes):
        last = self._last
        same = last is not None and items == last[0]
        if same and not changes:
            return last[4]
        dirty = set()
        for name, new in changes.items():
            if self._fields[name] != new:
                self._fields[name] = new
                if self._limit:
                    dirty.update(self._users.get(name, ()))

        if same:
            if not dirty:
                return last[4]
            _, block, active, _, reply = last
            cutoff = self._sources[items[reply[-1]]] if self._k else None
            different = relevant = False
            for x in dirty:
                old = self._remove(x)
                if x in active:
                    new = self._compute(x, True, None)
                    if old != new:
                        different = True
                        if cutoff is None or old >= cutoff or new >= cutoff:
                            relevant = True
            if not relevant:
                if different:
                    self._last = (items, block, active, None, reply)
                return reply
            values = tuple(map(self._sources.__getitem__, block))
        else:
            for x in dirty:
                self._remove(x)
            block = _block(items)
            active = dict.fromkeys(block)
            values = self._resolve(block, active)

        n = len(items)
        if last is not None and n == len(last[0]) and values == last[3]:
            reply = last[4]
        else:
            reply = _answer(values, n, self._k)
        if self._limit and n <= self._limit:
            self._last = (items, block, active, values, reply)
        else:
            self._last = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
