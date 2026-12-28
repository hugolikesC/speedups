"""Online mapping and stable ranking with conditional reads and deferred eviction."""

from heapq import nlargest
from itertools import islice
from operator import itemgetter


class _Store(dict):
    """Admit into vacant slots. Spill new entries for one frame when full."""

    __slots__ = ("limit", "pressure", "cold", "remaining")

    def __init__(self, capacity):
        self.limit = capacity
        self.pressure = self.remaining = 0
        self.cold = None

    def drop(self, key):
        del self[key]

    def finish(self, lookups, items=None):
        limit = self.limit
        if not limit:
            self.clear()
            return True

        extra = len(self) - limit
        if extra > limit:
            # Rebuild after a large spill to release the oversized hash table.
            keep = dict(islice(self.items(), limit))
            self.clear()
            self.update(keep)
        elif extra > 0:
            for _ in range(extra):
                self.popitem()

        cold = self.cold
        if cold is not None:
            if items is not None:
                cold.difference_update(items)
            self.remaining -= lookups
            if not cold or self.remaining <= 0:
                self.cold = None
                for key in cold:
                    self.drop(key)
        elif extra > 0:
            self.pressure += extra
            if self.pressure >= limit:
                # Observe a fresh interval, starting with the next frame.
                self.cold = set(self)
                self.remaining = 2 * limit
                self.pressure = 0
        return extra > 0


class _Field:
    __slots__ = ("value", "users", "marked")

    def __init__(self, value):
        self.value = value
        self.users = None
        self.marked = False


def _readers(fields, trail):
    def record(name):
        field = fields[name]
        if not field.marked:
            field.marked = True
            trail.append(field)
        return field.value

    def peek(name):
        return fields[name].value

    return record, peek


class _Sources(_Store):
    """Source keys map directly to final values. Only residents subscribe."""

    __slots__ = ("score", "post", "posts", "fields", "record", "peek", "trail", "links")

    def __init__(self, score, post, initial, capacity):
        super().__init__(capacity)
        self.score = score
        self.post = post
        self.posts = _Store(capacity)
        self.fields = None
        self.links = {}
        if initial is not None:
            self.fields = {name: _Field(value) for name, value in initial.items()}
            self.trail = []
            self.record, self.peek = _readers(self.fields, self.trail)

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif len(self) >= self.limit:
            raw = self.score(key, self.peek)
        else:
            raw = self.score(key, self.record)
            trail = self.trail
            if trail:
                self.links[key] = tuple(trail)
                for field in trail:
                    field.marked = False
                    if field.users is None:
                        field.users = {key}
                    else:
                        field.users.add(key)
                trail.clear()

        posts = self.posts
        if posts.cold is not None:
            posts.cold.discard(raw)
        value = posts.get(raw)
        if value is None:
            posts[raw] = value = self.post(raw)
        self[key] = value
        return value

    def drop(self, key):
        del self[key]
        for field in self.links.pop(key, ()):
            field.users.discard(key)
            if not field.users:
                field.users = None

    def replace(self, changes):
        for name, value in changes.items():
            field = self.fields[name]
            if field.value == value:
                continue
            field.value = value
            users = field.users
            while users:
                key = users.pop()
                if self.cold is not None:
                    self.cold.discard(key)
                self.drop(key)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 32 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    ordered = sorted(positions, key=values.__getitem__, reverse=True)
    return tuple(ordered[:k])


class _Stream:
    __slots__ = ("_sources", "_last", "_k")

    def __init__(self, score, post, initial, k, capacity):
        self._sources = _Sources(score, post, initial, capacity)
        self._last = None
        self._k = k

    def apply(self, items, changes):
        cache = self._sources
        if changes:
            before = len(cache)
            cache.replace(changes)
            if len(cache) != before:
                self._last = None
        if self._last is not None and items == self._last[0]:
            return self._last[1]
        self._last = None

        before = len(cache)
        if len(items) > 1:
            values = itemgetter(*items)(cache)
        elif items:
            values = (cache[items[0]],)
        else:
            values = ()
        cache.posts.finish(len(cache) - before)
        spilled = cache.finish(len(items), items)
        answer = values if self._k is None else _rank(values, self._k)
        if not spilled and len(items) <= cache.limit:
            self._last = (items, answer)
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
