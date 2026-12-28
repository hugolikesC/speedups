"""Online map and rank with separate caches for keys and intermediate values."""

from heapq import nlargest
from itertools import filterfalse
from operator import itemgetter


def _gather(table, keys):
    # Callers handle empty input. itemgetter returns a scalar for one argument.
    if len(keys) == 1:
        return (table[keys[0]],)
    return itemgetter(*keys)(table)


class _Memo:
    """Values seen in a second batch earn protection from single-use sweeps."""

    def __init__(self, capacity):
        self.limit = capacity
        self.table = {}
        self.cold = set()
        self.offset = 0
        self.try_gather = False

    def _drop(self, key):
        del self.table[key]

    def _reserve(self, count, ceiling=None):
        # All hits in this batch have already been taken out of cold.
        if not self.limit:
            return slice(0)
        free = self.limit - len(self.table)
        offered = count if ceiling is None else min(count, ceiling)
        if count <= free and count == offered:
            return slice(None)
        quota = min(offered, max(free, 1, self.limit // 4))
        evict = max(0, quota - free)
        victims = min(evict, len(self.cold))
        for _ in range(victims):
            self._drop(self.cold.pop())
        if victims < evict:
            # Defer further eviction until a later batch has had a chance
            # to identify the still useful members of this generation.
            self.cold = set(self.table)
        take = min(offered, free + victims)
        if take == count:
            return slice(None)
        if not take:
            return slice(0)
        stride = count // take
        start = self.offset % (count - (take - 1) * stride)
        self.offset = (self.offset + 1) % 65536
        return slice(start, start + take * stride, stride)

    def run(self, keys):
        if not keys:
            return ()
        table = self.table
        if len(keys) == 1:
            key = keys[0]
            hit = table.get(key)
            if hit is not None:
                self.cold.discard(key)
                return (hit,)
            retained = keys[self._plan(1, 1)]
            values = self._compute(keys, retained)
            if retained:
                table[key] = values[0]
                self.cold.add(key)
            return values
        if self.try_gather and table:
            try:
                answer = _gather(table, keys)
            except KeyError:
                pass
            else:
                if self.cold:
                    self.cold.difference_update(keys)
                return answer

        unique = set(keys)
        if not table:
            absent = unique
        elif len(table) > 4 * len(unique):
            absent = set(filterfalse(table.__contains__, unique))
        else:
            absent = unique.difference(table)
        hits = len(unique) - len(absent)
        if hits and self.cold:
            self.cold.difference_update(unique)
        if not absent:
            self.try_gather = True
            return _gather(table, keys)

        direct = len(absent) == len(keys)
        missing = keys if direct else tuple(absent)
        self.try_gather = bool(self.limit and (hits or len(absent) <= self.limit))
        keep = self._plan(len(missing), len(keys))
        retained = missing[keep]
        values = self._compute(missing, retained)
        if retained:
            table.update(zip(retained, values[keep]))
            self.cold.update(retained)
        if direct:
            return values
        if len(retained) == len(missing):
            return _gather(table, keys)
        local = dict(zip(missing, values))
        if hits:
            for key in unique - absent:
                local[key] = table[key]
        return _gather(local, keys)

    def _plan(self, count, total):
        return self._reserve(count)


class _Post(_Memo):
    """Avoid grouping each batch when the intermediate values look unique."""

    def __init__(self, post, capacity):
        super().__init__(capacity)
        self.post = post
        self.bypass = 0

    def apply(self, raw):
        if len(raw) <= 8:
            values = self.run(raw)
            # A short burst can disappear for many sweeps before its first
            # recurrence. Give it early protection only within half the budget.
            if self.cold and len(self.table) - len(self.cold) + len(raw) <= self.limit // 2:
                self.cold.difference_update(raw)
            return values
        if self.bypass and len(raw) > 24:
            self.bypass -= 1
            # A bounded probe can re-enable grouping before the next audit.
            step = len(raw) // 12
            sample = raw[self.bypass % step::step]
            seen = set(sample)
            if len(seen) == len(sample) and self.table.keys().isdisjoint(seen):
                return tuple(map(self.post, raw))
            self.bypass = 0
        return self.run(raw)

    def _plan(self, count, total):
        if self.limit and total > 24 and (total - count) * 16 < total:
            # On a low-reuse batch, save a sparse sample for the next probes.
            self.bypass = 7
            self.try_gather = False
            return self._reserve(count, 8)
        return self._reserve(count)

    def _compute(self, keys, retained):
        if len(keys) == 1:
            return (self.post(keys[0]),)
        return tuple(map(self.post, keys))


class _Stream(_Memo):
    def __init__(self, score, post, initial, k, capacity):
        super().__init__(capacity)
        self.score = score
        self.finish = _Post(post, capacity)
        self.k = k
        self.fields = None if initial is None else initial.copy()
        self.reads = {}
        self.users = {}

    def _drop(self, key):
        del self.table[key]
        if self.fields is not None:
            for field in self.reads.pop(key):
                readers = self.users[field]
                readers.remove(key)
                if not readers:
                    del self.users[field]

    def _replace(self, changes):
        invalid = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                if name in self.users:
                    invalid.update(self.users[name])
        self.cold.difference_update(invalid)
        for key in invalid:
            self._drop(key)

    def _compute(self, keys, retained):
        score = self.score
        fields = self.fields
        if fields is None:
            raw = tuple(map(score, keys))
        elif not retained:
            get = fields.__getitem__
            raw = tuple(score(key, get) for key in keys)
        else:
            # Admission is decided before running the score. Only retained
            # sources need the record of which fields influenced their result.
            tracking = None if len(retained) == len(keys) else set(retained)
            seen = set()
            get = fields.__getitem__

            def read(name):
                seen.add(name)
                return fields[name]

            raw = []
            for key in keys:
                if tracking is not None and key not in tracking:
                    raw.append(score(key, get))
                    continue
                seen.clear()
                raw.append(score(key, read))
                self.reads[key] = tuple(seen)
                for name in seen:
                    if name not in self.users:
                        self.users[name] = set()
                    self.users[name].add(key)
            raw = tuple(raw)
        return self.finish.apply(raw)

    def apply(self, items, changes):
        if changes:
            self._replace(changes)
        values = self.run(items)
        k = self.k
        if k is None:
            return values
        if k == 1:
            return (values.index(max(values)),)
        positions = range(len(values))
        if k * 8 < len(values):
            return tuple(nlargest(k, positions, key=values.__getitem__))
        return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
