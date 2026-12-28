"""Online map and stable ranking with a bounded reserve of runner-up positions."""

from bisect import bisect_left, insort
from collections import Counter, defaultdict
from heapq import nlargest
from itertools import chain, compress, islice, repeat
from operator import ne


def _fresh(values, take):
    positions = range(len(values))
    if 32 * take < len(values):
        return nlargest(take, positions, key=values.__getitem__)
    return sorted(positions, key=values.__getitem__, reverse=True)[:take]


def _weighted(items, counts, table, k):
    """Find the boundary score from multiplicities, then restore tie order."""
    keys = sorted(counts, key=table.__getitem__, reverse=True)
    if table[keys[0]] == table[keys[-1]]:
        return tuple(range(k))
    need = k
    for key in keys:
        need -= counts[key]
        if need <= 0:
            cutoff = table[key]
            break

    above, tied = set(), set()
    for key in keys:
        value = table[key]
        if value < cutoff:
            break
        (above if value > cutoff else tied).add(key)
    positions = range(len(items))
    winners = []
    if above:
        winners = sorted(compress(positions, map(above.__contains__, items)),
                         key=lambda i: table[items[i]], reverse=True)
    boundary = compress(positions, map(tied.__contains__, items))
    winners.extend(islice(boundary, k - len(winners)))
    return tuple(winners)


class _Prefix:
    """Keep a sorted leading slice and spend spare entries on sparse losses."""

    def __init__(self, k):
        self.k = k
        self.limit = k + 8
        self.values = None

    def select(self, values):
        old = self.values
        if old == values:
            return self.answer
        self.values = values
        if old is not None and self._patch(old, values):
            return self.answer
        chosen = _fresh(values, min(len(values), self.limit))
        # On churn, avoid building a list of pairs only to throw it away.
        self.leading, self.pairs = chosen, None
        self.answer = tuple(chosen[:self.k])
        return self.answer

    def _patch(self, old, new):
        m, n = len(old), len(new)
        # A large length change or enough early mismatches ends the probe.
        budget = min(24, n // 12) - abs(n - m)
        if budget < 0 or (budget == 0 and m == n):
            return False
        common = min(m, n)
        positions = compress(range(common), map(ne, old, new))
        changed = list(islice(positions, budget + 1))
        if len(changed) > budget:
            return False

        if self.pairs is None:
            self.pairs = [(-old[i], i) for i in self.leading]
            self.leading = None
        pairs = self.pairs
        fence, kth = pairs[-1], pairs[self.k - 1]
        complete = len(pairs) == m
        touched = False
        for i in chain(changed, range(common, max(m, n))):
            if i < m:
                before = -old[i], i
                if before <= fence:
                    pairs.pop(bisect_left(pairs, before))
                    if before <= kth:
                        touched = True
            if i < n:
                after = -new[i], i
                if complete or after <= fence:
                    insort(pairs, after)
                    if after <= kth:
                        touched = True

        # Every omitted current pair is strictly worse than the old fence.
        # If that proof covers too few positions, rebuild from all values.
        if len(pairs) < self.k:
            return False
        del pairs[self.limit:]
        if touched:
            self.answer = tuple(i for _, i in islice(pairs, self.k))
        return True


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post = score, post
        self.fields = None if initial is None else initial.copy()
        self.k, self.capacity = k, capacity
        self.live, self.posted = {}, {}
        self.reads, self.users = {}, defaultdict(set)
        self.last = None
        self.prefix = _Prefix(k) if k is not None and 1 < k <= capacity else None

    def _forget(self, keys):
        self.last = None
        if len(keys) == len(self.live):
            self.live.clear()
            self.reads.clear()
            self.users.clear()
            return
        for key in keys:
            del self.live[key]
            for name in self.reads.pop(key, ()):
                self.users[name].remove(key)

    def _replace(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users.get(name, ()))
        return dirty

    def _fill(self, requested):
        # An oversized working set can borrow hits without displacing a
        # smaller recurring set. All new entries then die with this call.
        keep = len(requested) <= self.capacity
        table = self.live if keep else self.live.copy()
        memo = self.posted if keep else self.posted.copy()
        fields, score, post = self.fields, self.score, self.post
        if fields is not None:
            if keep:
                def read(name):
                    seen.add(name)
                    return fields[name]
            else:
                read = fields.__getitem__

        for key in requested:
            if key in table:
                continue
            if fields is None:
                raw = score(key)
            elif keep:
                seen = set()
                raw = score(key, read)
                if seen:
                    self.reads[key] = tuple(seen)
                    for name in seen:
                        self.users[name].add(key)
            else:
                raw = score(key, read)
            value = memo.get(raw)
            if value is None:
                memo[raw] = value = post(raw)
            table[key] = value

        if keep:
            if len(table) > self.capacity:
                self._forget(table.keys() - requested.keys())
            if len(memo) > self.capacity:
                memo.clear()
        return table

    def apply(self, items, changes):
        dirty = self._replace(changes) if changes else ()
        n, k, cap = len(items), self.k, self.capacity
        active = None
        if self.last is not None and items == self.last[0]:
            if not dirty:
                return self.last[1]
            if len(dirty) <= 16:
                # Re-evaluate by source before expanding duplicate positions.
                # Changes strictly below the winning score can stay deferred.
                _, reply, active = self.last
                if active is None:
                    active = dict.fromkeys(items)
                before = {x: self.live[x] for x in dirty if x in active}
                cutoff = self.live[items[reply[-1]]] if k is not None else None
                self._forget(dirty)
                dirty = ()
                table = self._fill(before)
                if all(v == table[x] or (k is not None and v < cutoff and table[x] < cutoff)
                       for x, v in before.items()):
                    self.last = items, reply, active
                    return reply
        if dirty:
            self._forget(dirty)
        if not items:
            return ()
        values = None
        if n <= cap and self.live:
            try:
                values = tuple(map(self.live.__getitem__, items))
            except KeyError:
                pass
        if values is None:
            weighted = k is not None and n > cap and n >= 128 and k * 4 <= n
            requested = Counter(items) if weighted else dict.fromkeys(items)
            unique = len(requested)
            if n <= cap and self.fields is not None:
                active = requested
            if unique > cap and n >= 2 * cap and 8 * unique >= 7 * n:
                # Many one-off keys. Direct evaluation needs no dependency log.
                if self.fields is None:
                    raw = map(self.score, items)
                else:
                    raw = map(self.score, items, repeat(self.fields.__getitem__))
                values = tuple(map(self.post, raw))
            else:
                table = self._fill(requested)
                if weighted and 8 * unique <= n:
                    return _weighted(items, requested, table, k)
                values = tuple(map(table.__getitem__, items))

        if k is None:
            result = values
        elif k == 1:
            result = (values.index(max(values)),)
        elif n > cap:
            result = tuple(_fresh(values, k))
        else:
            result = self.prefix.select(values)
        if n <= cap:
            self.last = items, result, active
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
