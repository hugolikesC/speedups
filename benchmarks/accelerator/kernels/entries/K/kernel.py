"""Bounded reuse for composed scalar maps and position rankings."""

from collections import defaultdict, deque
from heapq import nlargest
from itertools import repeat


def _finish(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if k * 8 < n:
        # A broad maximum needs only the first k matching positions.
        best = max(values)
        if values.count(best) >= k:
            positions = []
            start = 0
            for _ in range(k):
                pos = values.index(best, start)
                positions.append(pos)
                start = pos + 1
            return tuple(positions)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = (
        "_score", "_post", "_state", "_k", "_capacity",
        "_values", "_readers", "_stale", "_posts", "_fifo",
        "_items", "_keys", "_reply", "_witness", "_deferred",
    )

    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._state = None if initial is None else initial.copy()
        self._k = k
        self._capacity = capacity
        self._values = {}  # Source key -> final integer, even while stale.
        self._readers = defaultdict(set)
        self._stale = set()
        self._posts = {}
        self._fifo = deque()
        self._items = self._keys = self._reply = self._witness = None
        self._deferred = False

    def _refresh(self, needed, same_order):
        """Refresh each needed key once. Report whether to rebuild the reply."""
        state, readers = self._state, self._readers
        score, post = self._score, self._post
        values, posts = self._values, self._posts
        fifo, capacity = self._fifo, self._capacity
        floor = self._witness[self._reply[-1]] if same_order and self._k else None
        rebuild = not same_order

        def read(name):
            readers[name].add(key)
            return state[name]

        for key in needed:
            raw = score(key) if state is None else score(key, read)
            final = posts.get(raw)
            if final is None:
                final = post(raw)
                if len(posts) == capacity:
                    del posts[fifo.popleft()]
                fifo.append(raw)
                posts[raw] = final
            if not rebuild:
                old = values[key]
                if old != final and (floor is None or old >= floor or final >= floor):
                    rebuild = True
            values[key] = final
        self._stale.difference_update(needed)
        return rebuild

    def _restrict(self, wanted, missing):
        """Keep only resident keys in the new demand on capacity pressure."""
        if len(missing) == len(wanted):
            self._values.clear()
            self._readers.clear()
            self._stale.clear()
            return
        for key in self._values.keys() - wanted:
            del self._values[key]
        for readers in self._readers.values():
            readers.intersection_update(wanted)
        self._stale.intersection_update(wanted)

    def _transient(self, items, wanted):
        """Gather a scan without evicting or admitting any persistent keys."""
        d = len(wanted)
        if 2 * len(self._values) >= d:
            # Borrow clean residents only. No reads on this path register
            # dependencies, so no new answer may enter persistent state.
            page = self._values.copy()
            for key in self._stale:
                del page[key]
            keys = tuple(wanted.difference(page))
        elif d * 8 <= 7 * len(items):
            page = {}
            keys = tuple(wanted)
        else:
            page = None
            keys = items
        wanted.clear()  # Release this scratch set before the post stage.

        if self._state is None:
            raw = tuple(map(self._score, keys))
        else:
            raw = tuple(map(self._score, keys, repeat(self._state.__getitem__)))
        distinct = dict.fromkeys(raw)
        if len(distinct) == 1 and not page:
            value = self._posts.get(raw[0])
            if value is None:
                value = self._post(raw[0])
            return (value,) * len(items)
        if len(distinct) * 8 <= 7 * len(raw) or len(distinct) <= 2 * len(self._posts):
            for r in distinct:
                found = self._posts.get(r)
                distinct[r] = self._post(r) if found is None else found
            projected = map(distinct.__getitem__, raw)
        else:
            del distinct
            projected = map(self._post, raw)

        if page is not None:
            page.update(zip(keys, projected))
            projected = map(page.__getitem__, items)
        return tuple(projected)

    def apply(self, items, changes):
        if changes:
            for name, value in changes.items():
                if self._state[name] != value:
                    self._state[name] = value
                    # Consume this field's subscriptions on its first change.
                    # Old branches on other fields may cause one extra refresh.
                    readers = self._readers.pop(name, None)
                    if readers:
                        self._stale.update(readers)
        if not items:
            return ()

        deferred = self._deferred
        self._deferred = False
        if items == self._items:
            if not self._stale:
                return self._reply
            wanted = self._keys
            needed = self._stale & wanted
            if not needed or not self._refresh(needed, True):
                return self._reply
        else:
            wanted = set(items)
            d = len(wanted)
            if d == 1 and self._k is not None:
                return tuple(range(self._k))
            if d > self._capacity:
                return _finish(self._transient(items, wanted), self._k)

            # Defer a sudden, mostly distinct expansion once. A second
            # consecutive expansion can establish a new working set.
            if (not deferred and self._values and d >= 4 * len(self._values)
                    and d * 8 > 7 * len(items)):
                self._deferred = True
                return _finish(self._transient(items, wanted), self._k)

            self._items = self._keys = None
            if not self._values:
                needed = wanted
            else:
                needed = {x for x in wanted if x not in self._values}
                if len(self._values) + len(needed) > self._capacity:
                    self._restrict(wanted, needed)
                if self._stale:
                    needed.update(self._stale & wanted)
            if needed:
                self._refresh(needed, False)
            if len(items) <= self._capacity:
                self._items, self._keys = items, wanted

        if len(wanted) == 1:
            ordered = (self._values[items[0]],) * len(items)
        else:
            ordered = tuple(map(self._values.__getitem__, items))
        # A different order of source keys can have exactly the same
        # projected sequence. The old witness still proves that ranking.
        if self._k is not None and ordered == self._witness:
            reply = self._reply
        else:
            reply = _finish(ordered, self._k)
        if self._items is not None:
            self._reply = reply
            self._witness = ordered if self._k is not None else None
        else:
            self._reply = self._witness = None
        return reply


def make(score, post, initial, k, capacity):
    """Create a processor private to one stream of complete frames."""
    return _Stream(score, post, initial, k, capacity)
