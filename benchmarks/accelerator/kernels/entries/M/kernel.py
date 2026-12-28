"""Online bulk gathering with read tracking and a verified rank threshold."""

from collections import defaultdict
from functools import cache, lru_cache
from itertools import compress, filterfalse, islice, repeat
from operator import gt


def _rank(values, k, floor=None):
    """Use the old threshold only if enough current positions qualify."""
    if k == 1:
        return (values.index(max(values)),), None

    n = len(values)
    if n < 4 * k:
        order = sorted(range(n), key=values.__getitem__, reverse=True)
        return tuple(order[:k]), None

    if floor is None:
        order = list(range(n))
    else:
        order = list(compress(range(n), map(gt, values, repeat(floor))))
        if len(order) < k:
            # Need only the first few positions on the boundary, even
            # when a large fraction of the batch has the same value.
            start = 0
            try:
                while len(order) < k:
                    pos = values.index(floor, start)
                    order.append(pos)
                    start = pos + 1
            except ValueError:
                order = list(range(n))

    order.sort(key=values.__getitem__, reverse=True)
    if len(order) >= 2 * k:
        floor = values[order[2 * k - 1]]
    return tuple(order[:k]), floor


def _direct(keys, score, post, fields):
    if fields is None:
        raw = map(score, keys)
    else:
        raw = map(score, keys, repeat(fields.__getitem__))
    return map(post, raw)


def _fresh(items, score, post, fields=None, store=None):
    """Populate a cold map in bulk. Each distinct key is evaluated once."""
    keys = dict.fromkeys(items)
    values = tuple(_direct(keys, score, post, fields))
    if store is not None:
        store.update(zip(keys, values))
    if len(keys) == len(items):
        return values
    if store is None:
        store = dict(zip(keys, values))
    return tuple(map(store.__getitem__, items))


class _SingleFrame:
    def __init__(self, score, post, initial, k):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k

    def apply(self, items, changes):
        if changes:
            self.fields.update(changes)
        values = _fresh(items, self.score, cache(self.post), self.fields)
        return values if self.k is None else _rank(values, self.k)[0]


def _restrict(table, keys):
    # Clear the backing allocation too, after a possibly very large frame.
    subset = dict(zip(keys, map(table.__getitem__, keys)))
    table.clear()
    table.update(subset)


class _Values(dict):
    def __init__(self, score, post):
        self.score = score
        self.post = post
        self.fields = None

    def __missing__(self, key):
        value = self.post(self.score(key))
        self[key] = value
        return value

    def gather(self, items):
        if not self:
            return _fresh(items, self.score, self.post, store=self)
        return tuple(map(self.__getitem__, items))

    def retain(self, keys):
        _restrict(self, keys)


class _Watched(_Values):
    def __init__(self, score, post, initial):
        super().__init__(score, post)
        self.fields = initial.copy()
        self.users = defaultdict(set)
        self.links = {}
        self.seen = set()

    def read(self, name):
        self.seen.add(name)
        return self.fields[name]

    def __missing__(self, key):
        value = self.post(self.score(key, self.read))
        groups = tuple(map(self.users.__getitem__, self.seen))
        self.seen.clear()
        for group in groups:
            group.add(key)
        self.links[key] = groups
        self[key] = value
        return value

    def gather(self, items):
        return tuple(map(self.__getitem__, items))

    def replace(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                users = self.users.get(name)
                if users:
                    dirty.update(users)
        return dirty

    def forget(self, key):
        for group in self.links.pop(key):
            group.remove(key)
        return self.pop(key)

    def discard(self, dirty):
        if len(dirty) == len(self):
            self.clear()
            self.links.clear()
            self.users.clear()
        else:
            for key in dirty:
                self.forget(key)

    def retain(self, keys):
        _restrict(self, keys)
        _restrict(self.links, keys)
        kept = frozenset(keys)
        for group in self.users.values():
            group.intersection_update(kept)


class _Stream:
    def __init__(self, store, k, capacity):
        self.store = store
        self.k = k
        self.capacity = capacity
        self.items = self.members = self.vector = self.answer = None
        self.floor = None

    def _oversized(self, items):
        # Track dependencies only on the keys we are going to retain.
        by_key = dict.fromkeys(items)
        head = tuple(islice(by_key, self.capacity))
        store = self.store
        store.gather(head)
        if len(by_key) > self.capacity:
            missing = tuple(filterfalse(store.__contains__, by_key))
            by_key.update(store)
            tail = _direct(missing, store.score, store.post, store.fields)
            by_key.update(zip(missing, tail))
        else:
            by_key = store
        if len(store) > self.capacity:
            store.retain(head)
        return tuple(map(by_key.__getitem__, items))

    def _recertify(self, boundary, rising):
        """Recheck old winners and the first k occurrences of each promotion."""
        n, k = len(self.items), self.k
        positions = set(self.answer)
        if len(self.members) == n:
            positions.update(map(self.members.__getitem__, rising))
        elif len(rising) <= 2:
            for key in rising:
                last = self.members[key]
                start = 0
                for _ in range(k):
                    i = self.items.index(key, start)
                    positions.add(i)
                    if i == last:
                        break
                    start = i + 1
        else:
            return False

        order = sorted(positions)
        keys = map(self.items.__getitem__, order)
        scores = dict(zip(order, map(self.store.__getitem__, keys)))
        order.sort(key=scores.__getitem__, reverse=True)
        i = order[k - 1]
        # Unchanged outsiders can still tie the previous boundary at
        # later positions. The new last winner must beat all of them.
        if scores[i] < boundary or (scores[i] == boundary and i > self.answer[-1]):
            return False
        self.answer = tuple(order[:k])
        self.vector = None
        return True

    def _repair(self, dirty):
        """A strict loser may change without changing any ranked position."""
        narrow = self.k is not None and len(self.items) >= 8 * self.k
        if self.members is None:
            if narrow:
                self.members = dict(zip(self.items, range(len(self.items))))
            else:
                self.members = frozenset(self.items)
        # The previous winner's value is still resident until forget().
        boundary = None if self.k is None else self.store[self.items[self.answer[-1]]]
        reusable = True
        rising = []
        for key in dirty:
            old = self.store.forget(key)
            if key in self.members:
                new = self.store[key]
                if old != new and (boundary is None or old >= boundary or new >= boundary):
                    reusable = False
                    if narrow and old <= boundary <= new:
                        rising.append(key)
        return reusable or (narrow and self._recertify(boundary, rising))

    def apply(self, items, changes):
        same = items is self.items or items == self.items
        dirty = self.store.replace(changes) if changes else None
        if dirty:
            if same and len(dirty) <= max(4, len(items) // 8):
                if self._repair(dirty):
                    return self.answer
            else:
                self.store.discard(dirty)
        elif same:
            return self.answer

        if len(items) > self.capacity:
            values = self._oversized(items)
        else:
            values = self.store.gather(items)
            if len(self.store) > self.capacity:
                self.store.retain(tuple(dict.fromkeys(items)))
        if self.k is None:
            answer = values
        elif values == self.vector:
            # This vector produced the stored answer. Strict losers may
            # have changed in between without changing that answer.
            answer = self.answer
        else:
            answer, self.floor = _rank(values, self.k, self.floor)

        if not same:
            self.members = None
        if len(items) <= self.capacity:
            self.items = items
            self.vector = values if self.k is not None else None
            self.answer = answer
        else:
            self.items = self.vector = self.answer = None
        return answer


def make(score, post, initial, k, capacity):
    """Construct an independent processor exposing apply(items, changes)."""
    if not capacity:
        return _SingleFrame(score, post, initial, k)
    # The public capacity can exceed the platform's signed size limit.
    convert = lru_cache(maxsize=min(capacity, 2**31 - 1))(post)
    if initial is None:
        store = _Values(score, convert)
    else:
        store = _Watched(score, convert, initial)
    return _Stream(store, k, capacity)
