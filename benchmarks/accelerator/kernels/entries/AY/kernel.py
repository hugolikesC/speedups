"""Online fused map and stable top-position queries with bounded admission."""

from collections import Counter, OrderedDict, defaultdict
from heapq import nlargest
from itertools import filterfalse, repeat
from operator import itemgetter


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 64 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _gather(table, items):
    if len(items) == 1:
        return (table[items[0]],)
    return itemgetter(*items)(table)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.balance = None
        self.memo = OrderedDict()
        # A resident outside both sets has two credits.
        self.zero = set()
        self.one = set()
        self.reads = {}
        self.users = defaultdict(set)
        self.last = None

    def _raw(self, items):
        if self.fields is None:
            return map(self.post, map(self.score, items))
        return map(self.post, map(self.score, items, repeat(self.fields.__getitem__)))

    def _forget(self, x):
        del self.memo[x]
        self.zero.discard(x)
        self.one.discard(x)
        for name in self.reads.pop(x, ()):
            users = self.users[name]
            users.remove(x)
            if not users:
                del self.users[name]

    def _change(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users.get(name, ()))
        if dirty:
            self.last = None
            if len(dirty) == len(self.memo):
                self.memo.clear()
                self.zero.clear()
                self.one.clear()
                self.reads.clear()
                self.users.clear()
            else:
                for x in dirty:
                    self._forget(x)

    def _touch(self, items):
        # Recharge an entire request without touching the queue on hits.
        if self.zero:
            self.zero.difference_update(items)
        if self.one:
            self.one.difference_update(items)

    def _slots(self, requested, demand):
        memo = self.memo
        free = self.capacity - len(memo)
        if free >= demand:
            return demand
        # Inspect at most two candidates per contested slot and at most
        # one turn of the queue. Current answers cannot be displaced.
        for _ in range(min(len(memo), 2 * (demand - free))):
            x = next(iter(memo))
            if x not in requested:
                if x in self.zero:
                    self._forget(x)
                    free += 1
                    if free == demand:
                        break
                    continue
                if x in self.one:
                    self.one.remove(x)
                    self.zero.add(x)
                else:
                    self.one.add(x)
            memo.move_to_end(x)
        return free

    def _fill(self, keys, counts, all_distinct):
        if not keys:
            return
        if self.fields is None:
            self.memo.update(zip(keys, self._raw(keys)))
        else:
            fields = self.fields

            def read(name):
                trace.add(name)
                return fields[name]

            for x in keys:
                trace = set()
                self.memo[x] = self.post(self.score(x, read))
                if trace:
                    self.reads[x] = trace
                    for name in trace:
                        self.users[name].add(x)
        if all_distinct:
            self.zero.update(keys)
        else:
            for x in keys:
                (self.one if counts[x] > 1 else self.zero).add(x)

    def _miss(self, items):
        memo = self.memo
        m = len(items)
        target = min(self.capacity, m)
        refill = (target + 7) // 8
        if self.balance is None:
            self.balance = target
        if m >= 64 and self.balance < target:
            # A likely sweep can go straight to native maps. Credit grows
            # even on bypass, so a misleading sample cannot veto forever.
            sample = items[::(m + 31) // 32]
            probe = set(sample)
            unseen = len(probe) - sum(map(memo.__contains__, probe))
            if 4 * unseen >= 3 * len(sample):
                self._touch(probe)
                self.balance = min(self.capacity, self.balance + refill)
                return _reply(tuple(self._raw(items)), self.k)

        counts = Counter(items)
        fresh = list(filterfalse(memo.__contains__, counts))
        need = len(fresh)
        self._touch(counts)
        # Cross-frame hits and within-frame repeats fund admission.
        # A trickle of credit allows a new working set to replace an old one.
        self.balance = min(self.capacity, self.balance + refill + 3 * (m - need))
        if need > self.balance and 4 * need >= 3 * m:
            if need > self.capacity:
                self.balance = 0
            return _reply(tuple(self._raw(items)), self.k)

        self.balance = max(0, self.balance - need)
        self.last = None
        slots = self._slots(counts, need)
        if slots < need and slots and len(counts) < m:
            frequent, single = [], []
            for x in fresh:
                (frequent if counts[x] > 1 else single).append(x)
            fresh = frequent + single
        self._fill(fresh[:slots], counts, len(counts) == m)
        if slots == need:
            return self._resident_reply(items, False)

        # Spill only to a frame-local view. Never trace unadmitted work.
        if not slots and need == m:
            return _reply(tuple(self._raw(items)), self.k)
        view = {x: memo[x] for x in counts if x in memo}
        spill = fresh[slots:]
        view.update(zip(spill, self._raw(spill)))
        return _reply(_gather(view, items), self.k)

    def _resident_reply(self, items, charged):
        result = _reply(_gather(self.memo, items), self.k)
        if len(items) <= self.capacity:
            self.last = (items, result, charged)
        return result

    def apply(self, items, changes):
        if changes:
            if self.capacity:
                self._change(changes)
            else:
                self.fields.update(changes)
        if not items:
            return ()
        if not self.capacity:
            return _reply(tuple(self._raw(items)), self.k)
        if self.last is not None and self.last[0] == items:
            if not self.last[2]:
                self._touch(items)
                self.last = (items, self.last[1], True)
            self.balance = min(self.capacity, self.balance + len(items))
            return self.last[1]

        if self.memo:
            try:
                result = self._resident_reply(items, True)
            except KeyError:
                pass
            else:
                self._touch(items)
                self.balance = min(self.capacity, self.balance + len(items))
                return result
        return self._miss(items)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
