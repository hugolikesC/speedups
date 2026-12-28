"""Online map and position ranking with field-sensitive source reuse."""

from collections import defaultdict
from heapq import nlargest
from itertools import compress, islice, repeat
from operator import ne


class _Values(dict):
    """Map source keys to final values. Only misses enter the callback path."""

    __slots__ = ("_score", "_post", "_outputs", "_fields", "_capacity",
                 "_paths", "_users", "_trace")

    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self._score = score
        self._post = post
        self._outputs = {}
        self._fields = None if initial is None else initial.copy()
        self._capacity = capacity
        self._paths = {}
        self._users = defaultdict(set)
        self._trace = set()

    def _read(self, field):
        self._trace.add(field)
        return self._fields[field]

    def __missing__(self, key):
        if self._fields is None:
            raw = self._score(key)
        elif not self._capacity:
            raw = self._score(key, self._fields.__getitem__)
        else:
            raw = self._score(key, self._read)
            if self._trace:
                self._paths[key] = tuple(self._trace)
                for field in self._trace:
                    self._users[field].add(key)
                self._trace.clear()
        value = self._outputs.get(raw)
        if value is None:
            value = self._outputs[raw] = self._post(raw)
        self[key] = value
        return value

    def replace(self, changes):
        dirty = False
        for field, value in changes.items():
            if self._fields[field] == value:
                continue
            self._fields[field] = value
            group = self._users.get(field)
            if not group:
                continue
            dirty = True
            if len(group) == len(self):
                self.clear()
                self._paths.clear()
                self._users.clear()
                continue
            while group:
                key = group.pop()
                del self[key]
                for name in self._paths.pop(key):
                    self._users[name].discard(key)
        return dirty

    def bound(self, items):
        cap = self._capacity
        if not cap:
            self.clear()
            self._outputs.clear()
            return
        if len(self) > cap:
            # Keep the whole current frame if it fits. Otherwise leave room
            # for a new working set and keep a suffix of this frame.
            tail = items if len(items) <= cap else items[-((cap+1)//2):]
            keep = {key: self[key] for key in tail}
            self.clear()
            self.update(keep)
            if self._fields is not None:
                paths = self._paths
                self._paths = {}
                self._users.clear()
                for key in keep:
                    if key in paths:
                        self._paths[key] = paths[key]
                        for name in paths[key]:
                            self._users[name].add(key)
        if len(self._outputs) > cap:
            newest = tuple(islice(reversed(self._outputs), (cap+1)//2))
            self._outputs = {v: self._outputs[v] for v in reversed(newest)}


def _rare(values, k, common):
    """Sort only exceptions. Emit the middle tie in consecutive index ranges."""
    n = len(values)
    holes = list(compress(range(n), map(ne, values, repeat(common))))
    result = [i for i in holes if values[i] > common]
    result.sort(key=values.__getitem__, reverse=True)
    if len(result) >= k:
        return tuple(result[:k])

    # Each excluded index before the planned end requires one more position.
    limit = k - len(result)
    cursor = 0
    for i in holes:
        if i >= limit:
            break
        result.extend(range(cursor, i))
        cursor = i + 1
        limit += 1
    result.extend(range(cursor, min(limit, n)))
    if limit > n:
        below = [i for i in holes if values[i] < common]
        below.sort(key=values.__getitem__, reverse=True)
        result.extend(below[:limit-n])
    return tuple(result)


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 32:
        a, b, c = values[0], values[n//2], values[-1]
        common = a if a == b or a == c else (b if b == c else None)
        if common is not None:
            exceptions = n - values.count(common)
            if not exceptions:
                return tuple(range(k))
            if 16 * exceptions <= n:
                return _rare(values, k, common)
    if 16 * k < n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    order = sorted(range(n), key=values.__getitem__, reverse=True)
    return tuple(order) if k == n else tuple(order[:k])


class _Stream:
    __slots__ = ("_cache", "_k", "_cap", "_keys", "_values", "_reply")

    def __init__(self, score, post, initial, k, capacity):
        self._cache = _Values(score, post, initial, capacity)
        self._k = k
        self._cap = capacity
        self._keys = self._values = self._reply = None

    def apply(self, items, changes):
        cache = self._cache
        dirty = changes and cache.replace(changes)
        if not dirty and items == self._keys:
            return self._reply
        values = tuple(map(cache.__getitem__, items))
        if self._k is None:
            answer = values
        elif values == self._values:
            answer = self._reply
        else:
            answer = _rank(values, self._k)

        cache.bound(items)
        if self._cap and len(items) <= self._cap:
            self._keys, self._values, self._reply = items, values, answer
        else:
            self._keys = self._values = self._reply = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
