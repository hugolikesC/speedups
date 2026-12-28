"""Bounded online projections with an exact, repairable ranking prefix."""

from bisect import bisect_left, insort
from collections import defaultdict
from heapq import nlargest
from itertools import chain, islice
from operator import itemgetter


class _Memo(dict):
    """Evict only between batches. A small overflow gets temporary admission."""

    def __init__(self, function, capacity):
        self.function = function
        self.capacity = capacity
        self.pressure = 0

    def __missing__(self, key):
        value = self.function(key)
        self[key] = value
        return value

    def _spill(self, count):
        for _ in range(count):
            self.popitem()

    def _replace(self, retained):
        self.clear()
        self.update(retained)

    def trim(self):
        capacity = self.capacity
        excess = len(self) - capacity
        if excess <= 0:
            return True
        if not capacity:
            self.clear()
            return False
        self.pressure += excess
        if self.pressure < capacity:
            self._spill(excess)
        else:
            # Refresh only after enough misses to pay for rebuilding the table.
            newest = tuple(islice(reversed(self), capacity))
            self._replace({x: self[x] for x in reversed(newest)})
            self.pressure = 0
        return False


class _Values(_Memo):
    """The source cache holds final results. Only the post table needs raw scores."""

    def __init__(self, score, post, initial, capacity):
        super().__init__(score, capacity)
        self.post = _Memo(post, capacity)
        self.fields = None if initial is None else initial.copy()
        self.track = bool(capacity and initial)
        self.paths = {}
        self.users = defaultdict(set)

    def __missing__(self, x):
        fields = self.fields
        if fields is None:
            raw = self.function(x)
        elif not self.track:
            raw = self.function(x, fields.__getitem__)
        else:
            path = set()

            def read(name):
                path.add(name)
                return fields[name]

            raw = self.function(x, read)
            if path:
                self.paths[x] = path
                # Overflow paths only need reverse links if a refresh admits them.
                if len(self) < self.capacity:
                    for name in path:
                        self.users[name].add(x)
        result = self.post[raw]
        self[x] = result
        return result

    def _spill(self, count):
        if not self.track:
            return super()._spill(count)
        for _ in range(count):
            x, _ = self.popitem()
            self.paths.pop(x, None)

    def _replace(self, retained):
        super()._replace(retained)
        if self.track:
            self.paths = {x: self.paths[x] for x in retained if x in self.paths}
            self.users.clear()
            for x, names in self.paths.items():
                for name in names:
                    self.users[name].add(x)

    def change(self, changes):
        if not self.track:
            self.fields.update(changes)
            return False
        stale = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                if name in self.users:
                    stale.update(self.users[name])
        if not stale:
            return False
        if len(stale) == len(self):
            self.clear()
            self.paths.clear()
            self.users.clear()
            self.pressure = 0
        else:
            for x in stale:
                del self[x]
                for name in self.paths.pop(x):
                    users = self.users[name]
                    users.remove(x)
                    if not users:
                        del self.users[name]
        return True


def _select(scores, positions, size, count):
    """Positions already have the desired tie order within equal scores."""
    key = scores.__getitem__
    if count == 1:
        return [max(positions, key=key)]
    if count * 32 < size:
        return nlargest(count, positions, key=key)
    return sorted(positions, key=key, reverse=True)[:count]


def _edits(old, new):
    """Bound the repair work and skip equal runs with tuple comparisons."""
    common = min(len(old), len(new))
    length = max(len(old), len(new))
    budget = min(64, max(3, length // 32))
    if length - common > budget:
        return None
    changed = list(range(common, length))
    for start in range(0, common, 64):
        stop = min(start + 64, common)
        if old[start:stop] != new[start:stop]:
            for i in range(start, stop):
                if old[i] != new[i]:
                    changed.append(i)
                    if len(changed) > budget:
                        return None
    return changed


class _Front:
    """An exact leading segment in worst-first order, with spare winners."""

    def __init__(self, k):
        self.k = k
        self.width = k + min(32, 4 + k // 4)
        self.old = ()
        self.leaders = []
        self.answer = ()

    def _repair(self, scores):
        old = self.old
        changed = _edits(old, scores)
        if changed is None:
            return False
        leaders = self.leaders
        floor = leaders[0]
        drop, add = [], []
        for i in changed:
            if i < len(old):
                before = (old[i], -i)
                if before >= floor:
                    drop.append(before)
            if i < len(scores):
                after = (scores[i], -i)
                if after >= floor:
                    add.append(after)
        if not drop and not add:
            return True
        if len(leaders) - len(drop) + len(add) < self.k:
            return False

        # Unchanged outsiders are strictly below the old floor. Every position
        # still reaching it is represented, even if the old floor itself fell.
        if len(drop) + len(add) <= 8:
            for entry in drop:
                del leaders[bisect_left(leaders, entry)]
            for entry in add:
                insort(leaders, entry)
        else:
            removed = {entry[1] for entry in drop}
            leaders = [e for e in leaders if e[1] not in removed]
            leaders.extend(add)
            leaders.sort()
            self.leaders = leaders
        if len(leaders) > self.width:
            del leaders[:-self.width]
        self.answer = tuple(-pos for _, pos in leaders[:-self.k - 1:-1])
        return True

    def rank(self, values, capacity):
        n = len(values)
        if n > 2 * capacity:
            self.old = self.answer = ()
            self.leaders = []
            return tuple(_select(values, range(n), n, self.k))

        scores = values[:capacity]
        m = len(scores)
        if self.old != scores:
            if not self.old or not self._repair(scores):
                top = _select(scores, range(m), m, min(m, self.width))
                self.leaders = [(scores[i], -i) for i in reversed(top)]
                self.answer = tuple(top[:self.k])
            self.old = scores
        if n == m or max(values[m:]) <= values[self.answer[-1]]:
            return self.answer
        # All tied tail positions follow every prefix position.
        candidates = chain(self.answer, range(m, n))
        return tuple(_select(values, candidates, self.k + n - m, self.k))


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.source = _Values(score, post, initial, capacity)
        self.k = k
        self.front = _Front(k) if k is not None and k <= capacity else None
        self.items = None
        self.reply = None

    def apply(self, items, changes):
        source = self.source
        if changes and source.change(changes):
            self.items = self.reply = None
        if self.items == items:
            return self.reply

        n = len(items)
        if n > 1:
            values = itemgetter(*items)(source)
        elif n:
            values = (source[items[0]],)
        else:
            values = ()
        resident = source.trim()
        source.post.trim()

        if self.k is None:
            result = values
        elif self.front is None:
            result = tuple(_select(values, range(n), n, self.k))
        else:
            result = self.front.rank(values, source.capacity)

        # A retained input tuple must introduce no extra source keys.
        if resident and n <= source.capacity and source.capacity:
            self.items, self.reply = items, result
        else:
            self.items = self.reply = None
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
