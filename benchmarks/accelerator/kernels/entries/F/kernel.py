"""On-demand indexes for an online map and optional stable ranking."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice, repeat


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Layer:
    """One retained group. A second instance can share pure post results."""

    def __init__(self, fn, capacity, fields=None, post=None, k=None):
        self.fn, self.capacity, self.fields = fn, capacity, fields
        self.post, self.tail, self.k = post, None, k
        self._drop()

    def _drop(self):
        self.keys = self.values = self.ranking = None
        self.table = self.residents = self.users = None
        self.pending = None
        self.gap = 0

    def _work(self, keys, track=False):
        """Compute a batch of misses, retaining only final values by source."""
        fn, fields = self.fn, self.fields
        if self.post is None:
            return tuple(map(fn, keys))
        if fields is None:
            raw = map(fn, keys)
        elif not track or self.users is None:
            raw = map(fn, keys, repeat(fields.__getitem__))
        else:
            users, residents = self.users, self.residents
            direct = fields.__getitem__

            def read(name):
                users[name].add(key)
                return fields[name]

            raw = []
            for key in keys:
                raw.append(fn(key, read if key in residents else direct))

        tail = self.tail
        if tail is None:
            if len(keys) < 8:
                return tuple(map(self.post, raw))
            tail = _Layer(self.post, self.capacity)
            if self.capacity:
                self.tail = tail
        return tail._run(tuple(raw))

    def _activate(self):
        """Apply deferred invalidations only once the retained group is used."""
        if self.table is None:
            self.residents = self.table = dict(zip(self.keys, self.values))
        if not self.pending:
            return None
        if self.users is None:
            # Cold evaluations had no reader overhead. Their first edit needs
            # a conservative retirement before recording individual reads.
            self.residents = frozenset(self.table)
            self.users = defaultdict(set)
            lost, self.table = self.table, {}
        else:
            lost = {}
            for name in self.pending:
                for key in self.users.pop(name, ()):
                    old = self.table.pop(key, None)
                    if old is not None:
                        lost[key] = old
        self.pending = None
        return lost

    def _same(self):
        # A saved order always spans every resident and all were valid when
        # saved. A partial invalidation on another layout discards the order.
        self.gap = 0
        if not self.pending:
            return self.values
        lost = self._activate()
        if not lost:
            return self.values
        cutoff = self.values[self.ranking[-1]] if self.ranking is not None else None
        changed = False
        for key, value in zip(lost, self._work(lost, True)):
            self.table[key] = value
            old = lost[key]
            if value != old:
                changed = True
                if cutoff is not None and (old >= cutoff or value >= cutoff):
                    self.ranking = None
        if changed:
            self.values = tuple(map(self.table.__getitem__, self.keys))
        return self.values

    def _overlap(self, sample, n):
        if self.residents is not None:
            # Leave deferred field maintenance parked for tiny interruptions.
            if self.pending and len(self.residents) > 4 * n:
                return False
            return 4 * sum(map(self.residents.__contains__, sample)) >= len(sample)
        prior = self.keys
        if prior is None or len(prior) > 4 * n:
            return False
        # A short request cannot trigger an arbitrarily large promotion.
        if len(prior) > 96:
            seen = set(sample)
            return len(seen.intersection(prior[:384])) >= min(2, len(seen))
        if n > 4 * len(prior):
            return 4 * sum(map(set(prior).__contains__, sample)) >= len(sample)
        return sample[0] in prior or sample[-1] in prior or sample[len(sample) // 2] in prior

    def _mixed(self, items):
        self.gap = 0
        if self._activate():
            self.keys = self.values = self.ranking = None
        table = self.table
        local = dict.fromkeys(items)
        missing = []
        for key in local:
            value = table.get(key)
            if value is None:
                missing.append(key)
            else:
                local[key] = value
        external = False
        if missing:
            for key, value in zip(missing, self._work(missing, True)):
                local[key] = value
                if key in self.residents:
                    table[key] = value
                else:
                    external = True
        result = tuple(map(local.__getitem__, items))
        if not external and len(local) == len(self.residents) and len(items) <= self.capacity:
            self.keys, self.values, self.ranking = items, result, None
        return result

    def _run(self, items):
        n = len(items)
        if not n:
            return ()
        if items == self.keys:
            return self._same()
        if self.table and not self.pending and items[0] in self.table:
            try:
                values = tuple(map(self.table.__getitem__, items))
            except KeyError:
                pass
            else:
                self.gap = 0
                return values

        # Samples affect admission only. All returned values use exact keys.
        sample = items
        if n > 96:
            stride = (n - 33) // 64 + 1
            sample = items[:16] + items[16:-16:stride] + items[-16:]
        if self._overlap(sample, n):
            return self._mixed(items)
        if self.keys is not None or self.residents is not None:
            # Ignore isolated scans. A third consecutive low-overlap batch
            # replaces the group, avoiding lockstep with two alternating loads.
            self.gap += 1
            if self.gap == 3:
                self._drop()
        admit = self.capacity and self.keys is None and self.residents is None

        distinct = len(set(sample)) if n > 1 else 1
        repeated = (8 * distinct <= 7 * n if n <= 96 else
                    distinct + 2 <= len(sample))
        if repeated:
            local = dict.fromkeys(items)
            if 10 * len(local) <= 9 * n:
                local.update(zip(local, self._work(local)))
                result = tuple(map(local.__getitem__, items))
                if admit:
                    if len(local) > self.capacity:
                        local = {x: local[x] for x in islice(local, self.capacity)}
                    self.residents = self.table = local
                    if n <= self.capacity:
                        self.keys, self.values = items, result
                return result

        result = self._work(items)
        if admit:
            # Cold data can pay for an index on a later overlap. Until then
            # only the bounded input and output prefixes are kept.
            self.keys = items[:self.capacity]
            self.values = result[:self.capacity]
        return result

    def apply(self, items, changes):
        fields = self.fields
        if changes:
            if self.keys is None and self.residents is None:
                fields.update(changes)
            else:
                for name, value in changes.items():
                    if fields[name] != value:
                        fields[name] = value
                        if self.pending is None:
                            self.pending = {}
                        self.pending[name] = None
        values = self._run(items)
        if self.k is None:
            return values
        if values is self.values:
            if self.ranking is None:
                self.ranking = _rank(values, self.k)
            return self.ranking
        return _rank(values, self.k)


def make(score, post, initial, k, capacity):
    fields = None if initial is None else initial.copy()
    return _Layer(score, capacity, fields, post, k)
