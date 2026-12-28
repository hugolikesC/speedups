"""Online maps and position rankings with demand-built indexes."""

from collections import defaultdict
from functools import lru_cache


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _reordered(values, k, floor):
    # The old positions are unusable. Only borrow their score threshold,
    # checking the count again and resolving ties in the new order.
    higher, tied = [], []
    for i, value in enumerate(values):
        if value > floor:
            higher.append(i)
        elif value == floor and len(tied) < k:
            tied.append(i)
    if len(higher) + len(tied) < k:
        return _reply(values, k)
    higher.sort(key=values.__getitem__, reverse=True)
    if len(higher) < k:
        higher.extend(tied[:k - len(higher)])
    return tuple(higher[:k])


class _Memo(dict):
    """Source key to final value. Keep forward read sets before indexing."""

    def __init__(self, score, finish, fields):
        super().__init__()
        self.score, self.finish, self.fields = score, finish, fields
        self.trace = set()
        self.reads = {}
        self.unused = set()
        self.reverse = None
        self.sparse = 0
        self.broad = False

    def _read(self, name):
        self.trace.add(name)
        return self.fields[name]

    def _index(self, key, names):
        for name in names:
            self.reverse[name].add(key)

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self._read)
            if self.trace:
                self.reads[key] = names = tuple(self.trace)
                self.trace.clear()
                if self.unused:
                    self.unused.difference_update(names)
                if self.reverse is not None:
                    self._index(key, names)
        self[key] = value = self.finish(raw)
        return value

    def expire(self, changed):
        if not self.reads or self.unused.issuperset(changed):
            return {}
        if self.reverse is None:
            misses = changed.isdisjoint
            dead = [key for key, names in self.reads.items() if not misses(names)]
        else:
            dead = set()
            for name in changed:
                dead.update(self.reverse.get(name, ()))
        if not dead:
            # A negative result is useful on its own. Any later read
            # of one of these fields removes that certificate.
            self.unused.update(changed)
            return {}

        # Delay building the reverse map until two selective invalidations.
        # A single broad refresh need not dismantle a useful index.
        if 2 * len(dead) > len(self):
            if self.broad:
                self.reverse = None
                self.sparse = 0
            self.broad = True
        else:
            self.broad = False
            if self.reverse is None and len(self) >= 16:
                self.sparse += 1

        old = {}
        for key in dead:
            old[key] = self.pop(key)
            names = self.reads.pop(key)
            if self.reverse is not None:
                for name in names:
                    self.reverse[name].remove(key)
        if self.reverse is None and self.sparse >= 2:
            self.reverse = defaultdict(set)
            for key, names in self.reads.items():
                self._index(key, names)
        return old

    def trim(self, items, capacity):
        # Current items get first claim on the bounded store.
        kept = {}
        for key in items:
            kept[key] = self[key]
            if len(kept) == capacity:
                break
        self.clear()
        self.update(kept)
        self.reads = {x: self.reads[x] for x in kept if x in self.reads}
        self.reverse = None
        self.sparse = 0
        self.broad = False


class _Layout:
    """Indexed positions for an order with demonstrated sparse changes."""

    def __init__(self, items, values, k):
        self.slots = defaultdict(list)
        for i, key in enumerate(items):
            self.slots[key].append(i)
        self.values = list(values)
        self.k = k
        self.pool = None
        if k is not None and 3 * k < len(items):
            self.limit = k + max(8, k // 2)
            self._select(range(len(items)))
        else:
            self.answer = _reply(values, k)

    def _select(self, positions):
        # Input positions are ascending. Stable sorting therefore breaks
        # final-score ties by current position, even for duplicate keys.
        order = sorted(positions, key=self.values.__getitem__, reverse=True)
        self.answer = tuple(order[:self.k])
        if len(order) >= self.limit:
            self.end = order[self.limit - 1]
            self.floor = self.values[self.end]
            self.pool = set(order[:self.limit])

    def repair(self, memo, invalid):
        pool, values = self.pool, self.values
        modified = relevant = False
        for key in invalid:
            places = self.slots.get(key)
            if places is None:
                continue
            value = memo[key]
            if value == values[places[0]]:
                continue
            modified = True
            for i in places:
                values[i] = value
                if pool is not None:
                    if value > self.floor or (value == self.floor and i <= self.end):
                        pool.add(i)
                        relevant = True
                    elif i in pool:
                        pool.remove(i)
                        relevant = True

        if pool is None:
            if modified:
                self.answer = tuple(values) if self.k is None else _reply(values, self.k)
        elif relevant:
            # The qualified positions are a complete prefix of the order.
            # Refill from all positions only when this prefix gets too short.
            self._select(sorted(pool) if len(pool) >= self.k else range(len(values)))
        return self.answer


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.fields = None if initial is None else initial.copy()
        self.k, self.capacity = k, capacity
        self.score = score
        if capacity:
            @lru_cache(maxsize=min(capacity, (1 << 31) - 1))
            def finish(raw):
                return post(raw)
            self.finish = finish
            self.memo = _Memo(score, finish, self.fields)
        else:
            self.finish = post
            self.memo = None
        self.order = self.answer = self.layout = self.cut = None
        self.unindexed = None
        self.grace = False
        self.pending = {}
        self.sparse = 0

    def _temporary(self, items):
        # Do not spend persistent source slots on a single order excursion.
        memo, fields = self.memo, self.fields
        if memo:
            values = tuple(map(memo.get, items))
            if None not in values:
                return values
        local = dict.fromkeys(items)
        read = None if fields is None else fields.__getitem__
        final = {}
        for key in local:
            value = memo.get(key) if memo is not None else None
            if value is None:
                raw = self.score(key) if read is None else self.score(key, read)
                if raw not in final:
                    final[raw] = self.finish(raw)
                value = final[raw]
            local[key] = value
        return tuple(map(local.__getitem__, items))

    def apply(self, items, changes):
        fields = self.fields
        changed = None
        if changes:
            changed = {name for name, value in changes.items() if fields[name] != value}
            fields.update(changes)
        if not self.capacity:
            return _reply(self._temporary(items), self.k)

        memo = self.memo
        dead = memo.expire(changed) if changed else {}
        same = items == self.order
        if not same and self.unindexed is not None:
            memo.update(zip(self.order, self.unindexed))
            self.unindexed = None
        if same:
            self.grace = True
            if self.pending:
                dead.update(self.pending)
                self.pending = {}
            if not dead:
                return self.answer
            if self.layout is not None:
                self.answer = self.layout.repair(memo, dead)
                return self.answer
        elif self.grace and len(self.order) <= 2 * len(items) <= 4 * len(self.order):
            self.grace = False
            self.pending = dead
            values = self._temporary(items)
            if self.k is not None and 1 < self.k < len(items) // 3:
                floor = self.cut
                if self.layout is not None and self.layout.pool is not None:
                    floor = self.layout.floor
                return _reordered(values, self.k, floor)
            return _reply(values, self.k)
        else:
            self.order = self.answer = self.layout = self.cut = None
            self.pending = {}
            self.sparse = 0
            self.grace = False

        if fields is None and not memo and len(items) <= self.capacity:
            # A single use of a plain, duplicate-free batch needs no
            # persistent key lookup. Build it only on the first reorder.
            keys = dict.fromkeys(items)
            distinct = tuple(map(self.finish, map(self.score, keys)))
            if len(keys) == len(items):
                values = self.unindexed = distinct
            else:
                memo.update(zip(keys, distinct))
                values = tuple(map(memo.__getitem__, items))
        else:
            values = tuple(map(memo.__getitem__, items))
        if len(memo) > self.capacity:
            memo.trim(items, self.capacity)
        if len(items) > self.capacity:
            return _reply(values, self.k)

        if same:
            if len(items) >= 32 and 4 * len(dead) <= len(memo):
                self.sparse += 1
                if self.sparse == 2:
                    self.layout = _Layout(items, values, self.k)
                    self.answer = self.layout.answer
                    return self.answer
            # Before building a layout, changes strictly below the last
            # winning score in both versions cannot change any winner.
            if self.k is not None:
                for key, old in dead.items():
                    new = memo.get(key)
                    if new is not None and new != old and (old >= self.cut or new >= self.cut):
                        break
                else:
                    return self.answer

        self.order = items
        self.answer = _reply(values, self.k)
        if self.k is not None:
            self.cut = values[self.answer[-1]]
        return self.answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
