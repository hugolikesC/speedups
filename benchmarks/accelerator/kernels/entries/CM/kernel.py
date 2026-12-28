"""Online mapping and ranking with invalidation by shared read paths."""

from collections import defaultdict
from itertools import islice


class _Post(dict):
    def __init__(self, post):
        self.convert = post

    def __missing__(self, raw):
        result = self[raw] = self.convert(raw)
        return result

    def trim(self, limit):
        if not limit:
            self.clear()
        elif len(self) > limit:
            newest = islice(reversed(self), (limit + 1) // 2)
            keep = {x: self[x] for x in newest}
            self.clear()
            self.update(keep)


class _Path:
    __slots__ = ("names", "keys")

    def __init__(self, names):
        self.names = names
        self.keys = []

    def link(self, index):
        for name in self.names:
            index[name].add(self)


class _Values(dict):
    """Cache the final value per item, with one reverse edge per path and field."""

    def __init__(self, score, post, initial, limit):
        self.score = score
        self.after = _Post(post)
        self.paths = {}
        self.index = None
        self.read = self.trace = None
        self.fields = None if initial is None else initial.copy()
        if self.fields is not None:
            fields = self.fields
            if limit and fields:
                trace = self.trace = {}

                def read(name):
                    trace[name] = None
                    return fields[name]

                self.read = read
            else:
                self.read = fields.__getitem__

    def __missing__(self, key):
        if self.read is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.read)
            if self.trace:
                names = tuple(self.trace)
                self.trace.clear()
                path = self.paths.get(names)
                if path is None:
                    path = self.paths[names] = _Path(names)
                    if self.index is not None:
                        path.link(self.index)
                path.keys.append(key)
        value = self[key] = self.after[raw]
        return value

    def replace(self, changes):
        """Apply the whole transaction, then detach invalid paths."""
        if not self.paths:
            self.fields.update(changes)
            return ()
        dirty = {name for name, new in changes.items() if self.fields[name] != new}
        if not dirty:
            return ()
        self.fields.update(changes)

        # A broad edit can retire most links. Test each path once and
        # postpone rebuilding the reverse index until a sparse edit.
        broad = 2 * len(dirty) >= len(self.fields)
        if broad or self.index is None:
            self.index = None if broad else defaultdict(set)
            survivors = {}
            dead = []
            for names, path in self.paths.items():
                if dirty.isdisjoint(names):
                    survivors[names] = path
                    if not broad:
                        path.link(self.index)
                else:
                    dead.append(path)
            self.paths = survivors
            return dead

        dead = set()
        for name in dirty:
            dead.update(self.index.get(name, ()))
        for path in dead:
            del self.paths[path.names]
            for name in path.names:
                self.index[name].remove(path)
        return dead

    def trim(self, items, limit):
        """Prioritize the current frame. Make room for new arrivals on overflow."""
        if not limit:
            self.clear()
            return
        if len(self) <= limit:
            return
        keep = dict.fromkeys(items)
        if len(keep) < limit // 2:
            for key in reversed(self):
                keep[key] = None
                if len(keep) >= limit // 2:
                    break
        values = {key: self[key] for key in islice(keep, limit)}
        self.clear()
        self.update(values)
        if self.paths:
            self.index = None
            survivors = {}
            for names, path in self.paths.items():
                path.keys = [x for x in path.keys if x in values]
                if path.keys:
                    survivors[names] = path
            self.paths = survivors


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._values = _Values(score, post, initial, capacity)
        self._k = k
        self._limit = capacity
        self._items = self._reply = self._positions = self._cut = None

    def _try_candidates(self, positions):
        # Every omitted old loser is still behind the old boundary or
        # follows at least k copies of its own key.
        items, values, k = self._items, self._values, self._k
        order = sorted(positions)
        order.sort(key=lambda i: values[items[i]], reverse=True)
        end = order[k - 1]
        value = values[items[end]]
        if value < self._cut or (value == self._cut and end > self._reply[-1]):
            return False
        self._reply = tuple(order[:k])
        self._cut = value
        return True

    def _repair(self, dead):
        """Same ordered frame, a small number of expired keys."""
        if self._positions is None:
            positions = defaultdict(list)
            for i, x in enumerate(self._items):
                positions[x].append(i)
            self._positions = positions
        positions = self._positions
        values = self._values
        patched = candidates = None
        full = False
        for path in dead:
            for x in path.keys:
                old = values.pop(x)
                where = positions.get(x)
                if not where or full:
                    continue
                new = values[x]
                if new == old:
                    continue
                if self._k is None:
                    if patched is None:
                        patched = list(self._reply)
                    for i in where:
                        patched[i] = new
                    continue
                best = max(old, new)
                if best < self._cut or (best == self._cut and where[0] > self._reply[-1]):
                    continue
                if self._k * 4 > len(self._items):
                    full = True
                    continue
                if candidates is None:
                    candidates = set(self._reply)
                if new >= self._cut:
                    candidates.update(where[:self._k])
                    full = len(candidates) * 4 > len(self._items)
        if full:
            return False
        if candidates is not None:
            return self._try_candidates(candidates)
        if patched is not None:
            self._reply = tuple(patched)
        return True

    def apply(self, items, changes):
        values = self._values
        dead = values.replace(changes) if changes else ()
        same = self._items == items
        if not dead:
            if same:
                return self._reply
        else:
            count = sum(len(path.keys) for path in dead)
            if same and count * 4 <= len(items):
                if self._repair(dead):
                    values.after.trim(self._limit)
                    return self._reply
            elif count == len(values):
                values.clear()
            else:
                for path in dead:
                    for x in path.keys:
                        del values[x]

        scores = tuple(map(values.__getitem__, items))
        k = self._k
        if k is None:
            reply = scores
        elif k == 1:
            reply = (max(range(len(scores)), key=scores.__getitem__),)
        else:
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            reply = tuple(order[:k])

        limit = self._limit
        values.trim(items, limit)
        values.after.trim(limit)
        if not same:
            self._positions = None
        if limit and len(items) <= limit:
            self._items, self._reply = items, reply
            if k is not None:
                self._cut = scores[reply[-1]]
        else:
            self._items = self._reply = self._cut = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
