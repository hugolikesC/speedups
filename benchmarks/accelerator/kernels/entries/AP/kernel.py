"""Stream one frame at a time with selective memoization after scoring."""

from collections import defaultdict
from functools import lru_cache
from heapq import nlargest
from itertools import chain, islice, repeat


class _Project:
    """Measure reuse on new evaluations, bypass the second table on cold runs."""

    def __init__(self, post, capacity):
        self._post = post
        # With zero retention we can still share work within the frame.
        limit = min(capacity, 1 << 30) if capacity else None
        self._memo = lru_cache(maxsize=limit)(post)
        self._reset()

    def _reset(self):
        self._transform = self._memo
        self._hits = 0
        self._width = self._left = 16
        self._skip = 49

    def clear(self):
        self._memo.cache_clear()
        self._reset()

    def _advance(self):
        if self._transform is self._post:
            self._transform = self._memo
            self._width = self._left = 16
            return

        hits = self._memo.cache_info().hits
        if (hits - self._hits) * 8 >= self._width:
            self._width = self._left = min(256, 2 * self._width)
            self._skip = 49
        else:
            self._transform = self._post
            self._left = self._skip
            self._skip = min(241, 2 * self._skip + 15)
        self._hits = hits

    def fill(self, table, keys, scores):
        # Advance two independent cursors over the same ordered misses.
        # zip pulls a key first, so block boundaries never consume extra scores.
        pending = iter(keys)
        count = len(keys)
        while count:
            take = min(count, self._left)
            block = pending if take == count else islice(pending, take)
            table.update(zip(block, map(self._transform, scores)))
            count -= take
            self._left -= take
            if not self._left:
                self._advance()


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k <= len(values) // 32:
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._project = _Project(post, capacity)
        self._k = k
        self._cap = capacity
        self._values = {}
        self._users = defaultdict(set)
        self._deps = {}
        self._last = self._reply = self._members = None
        self._fields = None
        if initial is not None:
            fields = self._fields = initial.copy()
            seen = self._seen = set()

            def read(field):
                seen.add(field)
                return fields[field]

            self._read = read

    def _tracked(self, key):
        result = self._score(key, self._read)
        seen = self._seen
        if seen:
            self._deps[key] = tuple(seen)
            for field in seen:
                self._users[field].add(key)
            seen.clear()
        return result

    def _drop(self, key):
        del self._values[key]
        for field in self._deps.pop(key, ()):
            users = self._users[field]
            users.remove(key)
            if not users:
                del self._users[field]

    def _edit(self, changes, repeated):
        fields = self._fields
        old = None
        for field, value in changes.items():
            if fields[field] != value:
                fields[field] = value
                affected = self._users.get(field)
                if affected:
                    if repeated and old is None:
                        old = {}
                    for key in tuple(affected):
                        if repeated:
                            old[key] = self._values[key]
                        self._drop(key)
        return old

    def _unchanged(self, old):
        # Only build a membership index when an edit intersects the cache
        # and we might avoid materializing the whole reply again.
        if self._members is None:
            self._members = frozenset(self._last)
        keys = tuple(key for key in old if key in self._members)
        if not keys:
            return True
        # Even when projection hides a change, rebuild its read edges.
        self._project.fill(self._values, keys, self._scores(keys, len(keys)))
        return all(old[key] == self._values[key] for key in keys)

    def _scores(self, keys, keep):
        if self._fields is None:
            return map(self._score, keys)
        if not keep or not self._fields:
            return map(self._score, keys, repeat(self._fields.__getitem__))
        if keep == len(keys):
            return map(self._tracked, keys)
        # The tail is ephemeral. Its reads need no dependency records.
        it = iter(keys)
        return chain(map(self._tracked, islice(it, keep)),
                     map(self._score, it, repeat(self._fields.__getitem__)))

    def _resolve(self, items):
        values = self._values
        if values:
            try:
                return tuple(map(values.__getitem__, items))
            except KeyError:
                pass

        unique = dict.fromkeys(items)
        misses = tuple(x for x in unique if x not in values) if values else unique
        if len(values) + len(misses) > self._cap:
            # Give the current frame priority. Keep any hits even in a
            # frame larger than the table. Drop old keys only on overflow.
            hits = len(unique) - len(misses)
            if not hits:
                values.clear()
                self._deps.clear()
                self._users.clear()
            elif hits < len(values):
                for key in tuple(values):
                    if key not in unique:
                        self._drop(key)

        keep = min(self._cap - len(values), len(misses))
        if not values:
            # Replace only the placeholder values. The ordered keys are
            # stable under both iterators and can serve as the output table.
            table = unique
            if keep == len(misses):
                self._values = values = table
        else:
            table = values if keep == len(misses) else values.copy()
        self._project.fill(table, misses, self._scores(misses, keep))
        if table is not values and keep:
            values.update((key, table[key]) for key in islice(misses, keep))
        return tuple(map(table.__getitem__, items))

    def apply(self, items, changes):
        repeated = self._last == items
        old = self._edit(changes, repeated) if changes else None
        if repeated:
            if not old or self._unchanged(old):
                return self._reply
            values = tuple(map(self._values.__getitem__, items))
        else:
            self._members = None
            values = self._resolve(items)
        reply = values if self._k is None else _rank(values, self._k)
        if not self._cap:
            self._project.clear()
        elif len(items) <= self._cap:
            self._last, self._reply = items, reply
        else:
            self._last = self._reply = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
