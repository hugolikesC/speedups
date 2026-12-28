"""Online score composition with staged read tracking and ranking by position."""

from collections import defaultdict
from functools import lru_cache
from heapq import nlargest
from itertools import repeat


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 8 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _direct(score, post, fields, items):
    if fields is None:
        return tuple(map(post, map(score, items)))
    return tuple(map(post, map(score, items, repeat(fields.__getitem__))))


class _Uncached:
    def __init__(self, score, post, fields, k):
        self.score = score
        self.post = post
        self.fields = fields
        self.k = k

    def apply(self, items, changes):
        if changes:
            self.fields.update(changes)
        values = _direct(self.score, self.post, self.fields, items)
        return values if self.k is None else _rank(values, self.k)


class _Reads(dict):
    """A cold batch shares a single record of the fields it used."""

    def __init__(self, fields):
        super().__init__()
        self.fields = fields

    def __missing__(self, name):
        value = self.fields[name]
        self[name] = value
        return value


class _Projection(dict):
    """Clean entries map source keys directly to final values."""

    def __init__(self, score, finish, fields):
        super().__init__()
        self.score = score
        self.finish = finish
        self.fields = fields
        self.users = defaultdict(set)
        self.shared = None
        self.stale = set()
        self.current = None

    def cold(self, items, keys):
        # An entirely new working set needs no per-key subscriptions yet.
        self.clear()
        self.stale.clear()
        self.users.clear()
        self.shared = _Reads(self.fields) if self.fields is not None else None
        values = _direct(self.score, self.finish, self.shared, keys)
        self.update(zip(keys, values))
        if len(keys) == len(items):
            return values
        return tuple(map(self.__getitem__, items))

    def read(self, name):
        self.users[name].add(self.current)
        return self.fields[name]

    def evaluate(self, key):
        if self.fields is None:
            raw = self.score(key)
        else:
            self.current = key
            raw = self.score(key, self.read)
            self.current = None
        value = self.finish(raw)
        self[key] = value
        self.stale.discard(key)
        return value

    __missing__ = evaluate

    def replace(self, changes):
        affected = None
        for name, value in changes.items():
            if self.fields[name] == value:
                continue
            self.fields[name] = value
            if self.shared is not None and name in self.shared:
                # Promote the retained keys to individual tracking on demand.
                self.shared = None
                affected = set(self)
            users = self.users.pop(name, None)
            if users:
                if affected is None:
                    affected = users
                else:
                    affected.update(users)
        return affected

    def defer(self, keys):
        for key in keys:
            self.pop(key, None)
        self.stale.update(keys)

    def retain(self, items):
        # Never leave discarded source keys behind in subscriptions.
        live = set(items)
        keep = {key: self[key] for key in live}
        self.clear()
        self.update(keep)
        self.stale.clear()
        for users in self.users.values():
            users.intersection_update(live)
        return live


class _Stream:
    def __init__(self, score, post, fields, k, capacity):
        self.k = k
        self.capacity = capacity
        self.previous = self.members = self.witness = None
        self.reply = self.cut = None
        # Keep the C cache bound representable even for huge capacities.
        finish = lru_cache(min(capacity, 2**31 - 1))(post)
        self.memo = _Projection(score, finish, fields)

    def _refresh(self, items, affected):
        # Position-to-key correspondence is unchanged.
        memo = self.memo
        if self.members is None:
            self.members = set(items)
        must_gather = reorder = False
        for key in affected:
            if key not in self.members:
                memo.pop(key, None)
                memo.stale.add(key)
                continue
            old = memo[key]
            new = memo.evaluate(key)
            if new == old:
                continue
            if self.k is None:
                must_gather = True
            elif old < self.cut and new < self.cut:
                continue
            elif old > self.cut and new > self.cut and 2 * self.k < len(items):
                reorder = True
            else:
                must_gather = True
        if reorder and not must_gather:
            # All occurrences strictly above the cutoff were already winners.
            # No tie at the cutoff moved. Only the winners' order can change.
            self.reply = tuple(sorted(self.reply, key=lambda i: (-memo[items[i]], i)))
            self.witness = None
        return must_gather

    def apply(self, items, changes):
        memo = self.memo
        affected = memo.replace(changes) if changes else None
        keep = len(items) <= self.capacity
        if self.previous is items or self.previous == items:
            if not affected or not self._refresh(items, affected):
                return self.reply
            values = tuple(map(memo.__getitem__, items))
        else:
            self.members = None
            keys = None if keep else dict.fromkeys(items)
            if not keep and len(keys) > self.capacity:
                # The complete key set cannot fit. Use a transient bulk map.
                if affected:
                    memo.defer(affected)
                values = _direct(memo.score, memo.finish, memo.fields, keys)
                if len(keys) != len(items):
                    lookup = dict(zip(keys, values))
                    values = tuple(map(lookup.__getitem__, items))
            elif items and memo.keys().isdisjoint(items):
                values = memo.cold(items, dict.fromkeys(items) if keep else keys)
                if keep:
                    self.members = memo.keys()
            else:
                if affected:
                    memo.defer(affected)
                values = tuple(map(memo.__getitem__, items))
                if len(memo) + len(memo.stale) > self.capacity:
                    live = memo.retain(items)
                    if keep:
                        self.members = live

        if not keep:
            self.previous = self.witness = self.reply = self.cut = None
            return values if self.k is None else _rank(values, self.k)

        self.previous = items
        if self.k is None:
            self.reply = values
        elif self.witness != values:
            self.reply = _rank(values, self.k)
            self.cut = values[self.reply[-1]]
            self.witness = values
        return self.reply


def make(score, post, initial, k, capacity):
    fields = None if initial is None else dict(initial)
    if capacity == 0:
        return _Uncached(score, post, fields, k)
    return _Stream(score, post, fields, k, capacity)
