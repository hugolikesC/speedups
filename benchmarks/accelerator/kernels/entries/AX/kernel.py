"""Deferred indexing of pure integer streams, with bounded retirement."""

from collections import defaultdict
from heapq import heapify, heapreplace
from itertools import repeat


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (max(range(n), key=values.__getitem__),)
    if k * 12 >= n:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])
    # In position order a score tied with the worst winner cannot displace it.
    heap = [(values[i], -i) for i in range(k)]
    heapify(heap)
    floor = heap[0][0]
    for i in range(k, n):
        v = values[i]
        if v > floor:
            heapreplace(heap, (v, -i))
            floor = heap[0][0]
    heap.sort(reverse=True)
    return tuple(-neg for _, neg in heap)


def _bulk(score, post, fields, items):
    # Probe one tuple value in native code before creating any key index.
    collapse = len(items) >= 32 and items.count(items[0]) >= 3
    keys = dict.fromkeys(items) if collapse else items
    if fields is None:
        raw = map(score, keys)
    else:
        raw = map(score, keys, repeat(fields.__getitem__))
    values = map(post, raw)
    if collapse:
        lookup = dict(zip(keys, values))
        return tuple(map(lookup.__getitem__, items))
    return tuple(values)


class _Index(dict):
    """Values are final outputs. A missing key evaluates the pipeline once."""

    def __init__(self, score, post, fields):
        super().__init__()
        self.score, self.post, self.fields = score, post, fields
        self.users = self.known = None

    def invalidate(self, changed):
        if self.users is None:
            # The first shared snapshot had no read barrier. Replace it
            # wholesale when moving to selective dependency tracking.
            self.clear()
            self.users = defaultdict(set)
            self.known = set()
            return True
        before = len(self)
        for field in changed:
            for key in self.users.pop(field, ()):
                self.pop(key, None)
        return len(self) != before

    def _read(self, name):
        self.users[name].add(self.active)
        return self.fields[name]

    def __missing__(self, x):
        if self.fields is None:
            v = self.score(x)
        elif self.users is None:
            v = self.score(x, self.fields.__getitem__)
        else:
            self.known.add(x)
            self.active = x
            v = self.score(x, self._read)
            self.active = None
        value = self[x] = self.post(v)
        return value

    def limit(self, capacity, items):
        # Count stale reverse links too. Compact only on overflow, retaining
        # all current keys when the frame fits, otherwise a bounded prefix.
        if len(self if self.known is None else self.known) <= capacity:
            return
        keep = set(items[:capacity])
        current = {x: self[x] for x in keep}
        self.clear()
        self.update(current)
        if self.known is not None:
            self.known = keep
            for users in self.users.values():
                users.intersection_update(keep)


def _overlap(previous, items):
    # A tiny admitted prefix matching a few keys in a large batch gives
    # little evidence that indexing the entire batch will pay off.
    if 4 * len(previous) < len(items):
        return False
    # A cold probe only needs a few representatives of the smaller side.
    if len(previous) > len(items):
        previous, items = items, previous
    sample = set(previous[:8])
    return len(sample.intersection(items)) * 2 >= len(sample)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post = score, post
        self.fields = None if initial is None else initial.copy()
        self.k, self.capacity = k, capacity
        self.pending = {}
        self.keys = self.values = self.reply = self.bank = None
        self.cold = self.wait = 0

    def apply(self, items, changes):
        fields, k, capacity = self.fields, self.k, self.capacity
        if not capacity:
            if changes:
                fields.update(changes)
            values = _bulk(self.score, self.post, fields, items)
            return values if k is None else _rank(values, k)

        # Record the net difference from the last admitted frame. A detour
        # can touch and restore a field before any indexed lookup takes place.
        pending = self.pending
        for f, value in changes.items():
            old = fields[f]
            if old != value:
                if pending.setdefault(f, old) == value:
                    del pending[f]
                fields[f] = value
        if not items:
            return ()

        same = self.reply is not None and items == self.keys
        if same and not pending:
            self.cold = 0
            return self.reply

        bank = self.bank
        if bank is not None and not same:
            sample = items[::max(1, len(items) // 16)]
            if 3 * sum(map(bank.__contains__, sample)) < len(sample):
                self.cold += 1
                if self.cold < 3:
                    # No admission, eviction or dependency maintenance.
                    values = _bulk(self.score, self.post, fields, items)
                    return values if k is None else _rank(values, k)
                self.bank = bank = None
                self.wait = 3

        if bank is None:
            if self.wait:
                self.wait -= 1
            elif self.keys and (same or _overlap(self.keys, items)):
                self.bank = bank = _Index(self.score, self.post, fields)
                if not pending:
                    bank.update(zip(self.keys, self.values))
                self.cold = 0

        if bank is None:
            values = _bulk(self.score, self.post, fields, items)
        else:
            if pending and not bank.invalidate(pending) and same:
                pending.clear()
                self.cold = 0
                return self.reply
            before = len(bank)
            values = tuple(map(bank.__getitem__, items))
            if 2 * (len(bank) - before) > len(items):
                self.cold += 1
            else:
                self.cold = 0
            if self.cold >= 3:
                self.bank = None
                self.wait = 2
            else:
                bank.limit(capacity, items)
        pending.clear()

        if k is None:
            reply = values
        elif self.reply is not None and values == self.values:
            reply = self.reply
        else:
            reply = _rank(values, k)
        if len(items) <= capacity:
            self.keys, self.values, self.reply = items, values, reply
        elif self.bank is None:
            self.keys, self.values = items[:capacity], values[:capacity]
            self.reply = None
        else:
            self.keys = self.values = self.reply = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
