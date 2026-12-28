"""Online map and ranking with deferred dependency indexing."""

from collections import defaultdict
from heapq import nlargest
from itertools import compress, islice
from operator import ne


def _result(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 8 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _near(items, known):
    # Sample for scheduling only. A hit never authorises a cached answer.
    n = len(items)
    return ((items[n // 6] in known) + (items[n // 2] in known) +
            (items[5 * n // 6] in known)) >= 2


class _Index(dict):
    """Final values by source, with exact subscriptions once edits start."""

    def __init__(self, score, post, fields, trace):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = fields
        self.trace = trace
        self.users = defaultdict(set)
        self.reads = {}
        self.outputs = {}

    def __missing__(self, key):
        score = self.score
        fields = self.fields
        if fields is None:
            raw = score(key)
        elif not self.trace:
            raw = score(key, fields.__getitem__)
        else:
            seen = set()

            def read(name):
                seen.add(name)
                return fields[name]

            raw = score(key, read)
            if seen:
                self.reads[key] = seen
                for field in seen:
                    self.users[field].add(key)

        value = self.outputs.get(raw)
        if value is None:
            value = self.outputs[raw] = self.post(raw)
        self[key] = value
        return value

    def affected(self, dirty):
        stale = set()
        bound = 3 * len(self) // 4
        for name in dirty:
            readers = self.users.get(name)
            if readers:
                if len(readers) > bound:
                    return None
                stale.update(readers)
                if len(stale) > bound:
                    return None
        return stale

    def remove(self, keys):
        for key in keys:
            del self[key]
            for field in self.reads.pop(key, ()):
                self.users[field].discard(key)

    def gather(self, items, capacity):
        values = tuple(map(self.__getitem__, items))
        if len(self) > capacity:
            self.remove(self.keys() - set(items))
        if len(self.outputs) > capacity:
            self.outputs.clear()
        return values


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self._forget()

    def _forget(self):
        self.items = self.values = self.reply = None
        self.index = self.pending = None
        self.armed = False

    def _direct(self, items, distinct=None):
        # Only make a temporary de-duplication table on evidence of repeats.
        if distinct is None:
            sample = items[:16]
            if len(set(sample)) < len(sample):
                distinct = dict.fromkeys(items)
        keys = items if distinct is None else distinct
        score, post = self.score, self.post
        if self.fields is None:
            values = tuple(map(post, map(score, keys)))
        else:
            read = self.fields.__getitem__
            values = tuple(post(score(x, read)) for x in keys)
        if distinct is None or len(distinct) == len(items):
            return values
        table = dict(zip(distinct, values))
        return tuple(map(table.__getitem__, items))

    def _save(self, items, order, values, edits=None):
        k = self.k
        if len(items) > self.capacity:
            # Retain only the distinct order. Ranks always refer to real slots.
            self.items, self.values, self.reply = order, values, None
            by_key = dict(zip(order, values))
            return _result(tuple(map(by_key.__getitem__, items)), k)
        if k is None:
            reply = values
        elif self.reply is None or len(values) != len(self.values):
            reply = _result(values, k)
        elif values == self.values:
            reply = self.reply
        elif k == 1:
            reply = _result(values, k)
        else:
            # If no winner changed and no outsider can reach the old cutoff,
            # the ranked positions are still exact.
            old = self.values
            edge = self.reply[-1]
            cutoff = old[edge]
            if edits is None:
                edits = compress(range(len(values)), map(ne, old, values))
            reply = self.reply
            for i in edits:
                if old[i] == values[i]:
                    continue
                high = max(old[i], values[i])
                if high > cutoff or (high == cutoff and i <= edge):
                    reply = _result(values, k)
                    break
        self.items, self.values, self.reply = order, values, reply
        return reply

    def _bypass(self, items, dirty, distinct=None):
        # Protect one indexed cohort through an isolated rewrite. The saved
        # field values describe the index, not the bypassed frame.
        self.pending = dirty
        return _result(self._direct(items, distinct), self.k)

    def apply(self, items, changes):
        parked = self.pending is not None
        if not parked and not changes and self.reply is not None and items == self.items:
            return self.reply
        dirty = self.pending if parked else {}
        self.pending = None
        for name, value in changes.items():
            prior = self.fields[name]
            if prior != value:
                if name not in dirty:
                    dirty[name] = prior
                elif dirty[name] == value:
                    del dirty[name]
                self.fields[name] = value

        capacity = self.capacity
        if not capacity:
            return _result(self._direct(items), self.k)
        if not items:
            self._forget()
            return ()

        order = items
        if len(items) > capacity:
            distinct = dict.fromkeys(items)
            if len(distinct) > capacity:
                if self.index is not None and not parked:
                    return self._bypass(items, dirty, distinct)
                self._forget()
                return _result(self._direct(items, distinct), self.k)
            order = tuple(distinct)

        same = order == self.items
        if same and not dirty:
            if self.reply is not None and len(items) <= capacity:
                return self.reply
            return self._save(items, order, self.values)

        index = self.index
        if index is not None:
            if not same and not _near(order, index):
                stale = None
            else:
                stale = index.affected(dirty) if dirty else ()
            if stale is None:
                if not parked:
                    return self._bypass(items, dirty)
                self._forget()
            else:
                if dirty and not index.trace:
                    # Values imported from a snapshot have no read sets.
                    index.clear()
                    index.trace = True
                elif not stale and same:
                    return self._save(items, order, self.values)
                else:
                    index.remove(stale)
                return self._save(items, order, index.gather(order, capacity))

        # A few positional edits can be repaired without any persistent index.
        if not dirty and self.items is not None and len(order) == len(self.items):
            bound = max(1, len(order) // 16)
            diffs = compress(range(len(order)), map(ne, self.items, order))
            edits = tuple(islice(diffs, bound + 1))
            if len(edits) <= bound:
                values = list(self.values)
                fresh = self._direct(tuple(order[i] for i in edits))
                for i, value in zip(edits, fresh):
                    values[i] = value
                return self._save(items, order, tuple(values), edits)

        # Two promising transitions trigger construction of the persistent maps.
        promising = (self.items is not None and
                     (not dirty or len(dirty) <= max(1, len(self.fields) // 2)) and
                     (same or _near(order, self.items)))
        if promising and self.armed:
            index = self.index = _Index(self.score, self.post, self.fields, bool(dirty))
            if not dirty:
                index.update(zip(self.items, self.values))
            values = index.gather(order, capacity)
        else:
            self.armed = promising
            values = self._direct(order)
        return self._save(items, order, values)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
