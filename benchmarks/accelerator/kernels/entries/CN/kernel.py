"""Online map and stable positional top-k with a bounded cutoff certificate."""

from bisect import bisect_left, insort
from heapq import nlargest
from itertools import compress, islice
from operator import itemgetter, ne


def _select(values, count):
    """Position order is the stable tie breaker for both selection methods."""
    positions = range(len(values))
    at = values.__getitem__
    if count == 1:
        return (max(positions, key=at),)
    if count * 16 < len(values):
        return tuple(nlargest(count, positions, key=at))
    return tuple(sorted(positions, key=at, reverse=True)[:count])


class _Rank:
    """All positions at least as good as a fixed (score, position) cutoff."""

    def __init__(self, k):
        self.k = k
        self.spare = min(32, max(4, k // 4))
        self.clear()

    def clear(self):
        self.values = self.answer = self.prefix = self.cutoff = None

    def fresh(self, values, refill=False):
        # Avoid speculating on future edits in a stream of unrelated frames.
        k = self.k
        count = min(len(values), k + self.spare) if refill else k
        order = _select(values, count)
        self.values = values
        self.answer = order[:k]
        self.prefix = [(-values[i], i) for i in order] if refill else None
        end = order[-1]
        self.cutoff = (-values[end], end) if count < len(values) else None
        return self.answer

    def patch(self, positions, items, outputs):
        values, prefix, cutoff = self.values, self.prefix, self.cutoff
        last = self.answer[-1]
        kth = -values[last], last
        disturbed = False
        for i in positions:
            new = outputs[items[i]]
            old = values[i]
            if new == old:
                continue
            before, after = (-old, i), (-new, i)
            inside = cutoff is None or before <= cutoff
            enters = cutoff is None or after <= cutoff
            if inside or enters:
                # Any earlier edits before materialization were below the cutoff.
                if prefix is None:
                    prefix = [(-values[j], j) for j in self.answer]
                if inside:
                    del prefix[bisect_left(prefix, before)]
                if enters:
                    insort(prefix, after)
                if before <= kth or after <= kth:
                    disturbed = True
            values[i] = new

        if prefix is None:
            return self.answer
        k = self.k
        if len(prefix) < k:
            # Some unknown outsider could now win. Buy extra coverage once.
            return self.fresh(values, refill=True)
        if len(prefix) > k + self.spare:
            del prefix[k + self.spare:]
            self.cutoff = prefix[-1]
        self.prefix = prefix
        if disturbed:
            self.answer = tuple(map(itemgetter(1), islice(prefix, k)))
        return self.answer


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.rank = None if k is None else _Rank(k)
        self.capacity = capacity
        self.outputs = {}
        self.dependencies = {}
        self.projected = {}
        self.listeners = self.where = None
        self.items = self.reply = None

    def _fill(self, keys, outputs, dependencies, touched):
        # On a patch keys contains only dirty or new keys. On a rewrite
        # reuse the previous projection if every observed input still agrees.
        patch = touched is None
        score, post, fields = self.score, self.post, self.fields
        old, prior = self.outputs, self.dependencies
        listeners = self.listeners
        projected = self.projected
        capacity = self.capacity
        changed = []

        untracked = fields.__getitem__ if fields is not None else None

        def read(name):
            observed.add(name)
            return fields[name]

        for key in keys:
            previous = old.get(key)
            if not patch and previous is not None and (
                    not touched or touched.isdisjoint(prior[key])):
                outputs[key] = previous
                if fields is not None and len(dependencies) < capacity:
                    dependencies[key] = prior[key]
                continue
            if fields is None:
                raw = score(key)
            elif not patch and len(dependencies) >= capacity:
                # Only the first capacity distinct keys survive a rewrite.
                raw = score(key, untracked)
            else:
                observed = set()
                raw = score(key, read)
                if listeners is not None:
                    deps = dependencies.get(key)
                    if deps is None:
                        deps = set()
                    if observed != deps:
                        for name in deps - observed:
                            listeners[name].remove(key)
                        for name in observed - deps:
                            listeners.setdefault(name, set()).add(key)
                dependencies[key] = observed
            value = projected.get(raw)
            if value is None:
                projected[raw] = value = post(raw)
            outputs[key] = value
            if patch and previous is not None and previous != value:
                changed.append(key)

        if len(projected) > capacity:
            self.projected = dict(islice(reversed(projected.items()), capacity))
        return changed

    def _rewrite(self, items, touched):
        self.where = self.listeners = None
        outputs = dict.fromkeys(items)
        dependencies = {}
        self._fill(outputs, outputs, dependencies, touched)
        capacity = self.capacity
        if len(outputs) > capacity:
            self.outputs = dict(islice(outputs.items(), capacity))
        else:
            self.outputs = outputs
        self.dependencies = dependencies

        keep = capacity and len(items) <= capacity
        self.items = items if keep else None
        if self.rank is None:
            result = tuple(map(outputs.__getitem__, items))
        else:
            values = list(map(outputs.__getitem__, items))
            if keep:
                result = self.rank.fresh(values)
            else:
                self.rank.clear()
                result = _select(values, self.rank.k)
        self.reply = result if keep else None
        return result

    def _index(self):
        if self.where is None:
            where = {}
            for i, key in enumerate(self.items):
                where.setdefault(key, set()).add(i)
            self.where = where
        return self.where

    def _move(self, items, edits, dirty):
        where = self._index()
        for i in edits:
            where[self.items[i]].remove(i)
            where.setdefault(items[i], set()).add(i)
            if items[i] not in self.outputs:
                dirty.add(items[i])
        # Evict only after all moves so a swap can retain both computations.
        for key in {self.items[i] for i in edits}:
            if not where[key]:
                del where[key], self.outputs[key]
                if self.fields is not None:
                    deps = self.dependencies.pop(key)
                    if self.listeners is not None:
                        for name in deps:
                            self.listeners[name].remove(key)
        self.items = items

    def _positions(self, edits, changed, limit):
        # One changed key can affect many positions. Cap work by fan-out.
        if not changed:
            return edits
        if len(changed) > limit:
            return None
        where = self._index()
        positions = set(edits)
        for key in changed:
            if len(where[key]) > limit:
                return None
            positions.update(where[key])
            if len(positions) > limit:
                return None
        return positions

    def _patch(self, items, touched, edits, limit):
        dirty = set()
        if edits:
            self._move(items, edits, dirty)
        if touched:
            if self.listeners is None:
                listeners = {}
                for key, deps in self.dependencies.items():
                    for name in deps:
                        listeners.setdefault(name, set()).add(key)
                self.listeners = listeners
            for name in touched:
                dirty.update(self.listeners.get(name, ()))

        changed = self._fill(dirty, self.outputs, self.dependencies, None) if dirty else ()
        if not changed and not edits:
            return self.reply

        at = self.outputs.__getitem__
        if self.rank is None:
            self.reply = tuple(map(at, items))
            return self.reply

        positions = self._positions(edits, changed, limit)
        if positions is None:
            self.reply = self.rank.fresh(list(map(at, items)))
        else:
            self.reply = self.rank.patch(positions, items, self.outputs)
        return self.reply

    def apply(self, items, changes):
        if changes:
            fields = self.fields
            touched = {name for name, value in changes.items() if fields[name] != value}
            if touched:
                fields.update(changes)
        else:
            touched = ()

        previous = self.items
        if previous is not None and len(previous) == len(items):
            limit = min(32, max(1, len(items) // 12))
            if previous == items:
                if not touched:
                    return self.reply
                return self._patch(items, touched, (), limit)
            differences = compress(range(len(items)), map(ne, previous, items))
            edits = tuple(islice(differences, limit + 1))
            if len(edits) <= limit:
                return self._patch(items, touched, edits, limit)
        return self._rewrite(items, touched)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
