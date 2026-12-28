"""Online map and ranking with local invalidation and shared position lists."""

from bisect import bisect_left, insort
from collections import defaultdict
from functools import cache, lru_cache
from heapq import heappop, heapreplace


class _Values(dict):
    """One final value per valid source key, with exact reverse read edges."""

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.post = lru_cache(maxsize=min(capacity, 2**31 - 1))(post)
        self.fields = None if initial is None else initial.copy()
        self.users = {} if initial is None else {name: set() for name in initial}
        self.edges = {}

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        else:
            edges = []
            users = self.users

            def read(name):
                group = users[name]
                if key not in group:
                    group.add(key)
                    edges.append(group)
                return fields[name]

            raw = self.score(key, read)
            if edges:
                self.edges[key] = edges
        result = self.post(raw)
        self[key] = result
        return result

    def discard(self, key):
        for group in self.edges.pop(key, ()):
            group.remove(key)
        return self.pop(key)

    def invalidate(self, changes):
        dirty = None
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                users = self.users[name]
                if users:
                    if dirty is None:
                        dirty = users.copy()
                    else:
                        dirty.update(users)
        if dirty is None:
            return ()
        return {key: self.discard(key) for key in dirty}

    def transient(self, items):
        # An oversize job can reuse existing entries without retaining new edges.
        score, post, lookup = self.score, self.post, self.get
        read = None if self.fields is None else self.fields.__getitem__

        @cache
        def evaluate(key):
            known = lookup(key)
            if known is not None:
                return known
            return post(score(key) if read is None else score(key, read))

        return tuple(map(evaluate, items))


def _edits(before, after):
    """Locate sparse substitutions, abandoning the search on dense changes."""
    n = len(after)
    if before is None or n != len(before) or n < 128:
        return None
    edits = []
    for start in range(0, n, 64):
        stop = min(start + 64, n)
        if before[start:stop] != after[start:stop]:
            for pos in range(start, stop):
                if before[pos] != after[pos]:
                    edits.append(pos)
                    if len(edits) > 12:
                        return None
    return edits


def _fresh(values, k):
    if k is None:
        return values
    positions = range(len(values))
    if k == 1:
        return (max(positions, key=values.__getitem__),)
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _winners(order, sites, k):
    """Merge the first k source representatives and their duplicate tails."""
    if k == 1:
        return (order[0][1],)
    # Sorted first positions already form a heap. Later positions of a key
    # have the same priority except for their larger position tie-breaker.
    heap = [(v, p, x, 0) for v, p, x in order[:k]]
    answer = []
    while len(answer) < k:
        v, pos, key, step = heap[0]
        answer.append(pos)
        places = sites[key]
        step += 1
        if step < len(places):
            heapreplace(heap, (v, places[step], key, step))
        else:
            heappop(heap)
    return tuple(answer)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial, capacity)
        self.k = k
        self.capacity = capacity
        self.items = self.answer = self.cutoff = None
        self.sites = self.buffer = self.order = self.heads = None
        self.all_active = False

    def apply(self, items, changes):
        table = self.values
        stale = table.invalidate(changes) if changes else ()
        if items == self.items:
            if not stale:
                return self.answer
            edits = ()
        else:
            edits = _edits(self.items, items)

        if edits is None:
            return self._replace(items)

        # Post collisions and changes strictly below the cutoff can leave the
        # entire answer stable, even before any position index exists.
        if self.sites is None:
            if not stale and self.k is None:
                self.items = items
                self.all_active = False
                self.answer = self._patch((), edits)
                self._trim()
                return self.answer
            if not edits and self.all_active:
                limit = None if self.k is None else -self.cutoff[0]
                for key, old in stale.items():
                    new = table[key]
                    if new != old and (limit is None or old >= limit or new >= limit):
                        break
                else:
                    return self.answer

            # Pay for grouping once, on the first update that needs it.
            sites = defaultdict(list)
            for pos, key in enumerate(self.items):
                sites[key].append(pos)
            self.sites = sites

        sites = self.sites
        touched = set(stale) if edits and self.k is not None else None
        for pos in edits:
            old, new = self.items[pos], items[pos]
            places = sites[old]
            places.pop(bisect_left(places, pos))
            if not places:
                del sites[old]
            insort(sites[new], pos)
            if touched is not None:
                touched.add(old)
                touched.add(new)

        previous = self.items
        self.items = items
        if self.k is None:
            self.answer = self._patch(stale, edits)
        else:
            self.answer = self._rank(stale if touched is None else touched, bool(edits))

        if len(table) > self.capacity:
            for pos in edits:
                key = previous[pos]
                if key not in sites and key in table:
                    table.discard(key)
            self._trim()
        return self.answer

    def _trim(self):
        table = self.values
        if len(table) > self.capacity:
            for key in table.keys() - set(self.items):
                table.discard(key)
            self.all_active = True

    def _replace(self, items):
        self.sites = self.buffer = self.order = self.heads = None
        self.items = self.answer = self.cutoff = None
        table = self.values
        if not self.capacity or len(items) > self.capacity:
            if not self.capacity or len(set(items)) > self.capacity:
                values = table.transient(items)
            else:
                values = tuple(map(table.__getitem__, items))
                for key in table.keys() - set(items):
                    table.discard(key)
            return _fresh(values, self.k)

        self.items = items
        self.all_active = not table
        values = tuple(map(table.__getitem__, items))
        self._trim()
        self.answer = _fresh(values, self.k)
        if self.k is not None:
            last = self.answer[-1]
            self.cutoff = (-values[last], last, items[last])
        return self.answer

    def _patch(self, stale, edits):
        sites, table = self.sites, self.values
        buffer = self.buffer
        changed = False
        for key in stale:
            places = sites.get(key)
            if not places:
                continue
            value = table[key]
            if value == stale[key]:
                continue
            if buffer is None:
                buffer = self.buffer = list(self.answer)
            changed = True
            if len(places) >= 8 and places[-1] - places[0] + 1 == len(places):
                buffer[places[0]:places[-1] + 1] = [value] * len(places)
            else:
                for pos in places:
                    buffer[pos] = value

        for pos in edits:
            value = table[self.items[pos]]
            if value != self.answer[pos]:
                if buffer is None:
                    buffer = self.buffer = list(self.answer)
                buffer[pos] = value
                changed = True
        return tuple(buffer) if changed else self.answer

    def _rank(self, affected, moved):
        sites, table, k = self.sites, self.values, self.k
        order = self.order
        if order is None or len(affected) > min(48, 2 + len(sites) // 8):
            self.heads = {x: (-table[x], ps[0], x) for x, ps in sites.items()}
            self.order = order = sorted(self.heads.values())
        else:
            # A representative strictly below the old cutoff cannot contribute
            # a winner unless its new representative crosses that cutoff.
            cutoff = self.cutoff
            select = False
            heads = self.heads
            for key in affected:
                old = heads.get(key)
                places = sites.get(key)
                new = (-table[key], places[0], key) if places else None
                if old == new and not moved:
                    continue
                if old is not None and old <= cutoff:
                    select = True
                if new is not None and new <= cutoff:
                    select = True
                if old != new:
                    if old is not None:
                        order.pop(bisect_left(order, old))
                        del heads[key]
                    if new is not None:
                        insort(order, new)
                        heads[key] = new
            if not select:
                return self.answer

        answer = _winners(order, sites, k)
        last = answer[-1]
        key = self.items[last]
        self.cutoff = (-table[key], last, key)
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
