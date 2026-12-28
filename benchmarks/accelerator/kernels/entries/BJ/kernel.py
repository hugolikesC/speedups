"""Online integer maps with bounded admission and exact dependency tracking."""

from collections import OrderedDict
from heapq import nlargest


class _Cache(dict):
    """A resident dictionary and an overflow dictionary local to one frame."""

    def __init__(self, function, capacity):
        super().__init__()
        self.function = function
        self.limit = capacity
        self.overflow = {}
        self.ring = None
        self.depleted = 0
        self.hits = set()
        self.phase = 0

    def _evaluate(self, key, track):
        return self.function(key), ()

    def _install(self, key, value, dependencies):
        self[key] = value

    def _remove(self, key):
        del self[key]

    def __missing__(self, key):
        limit = self.limit
        if not limit:
            value, _ = self._evaluate(key, False)
            self[key] = value
            return value
        if len(self) < limit:
            value, fields = self._evaluate(key, True)
            self._install(key, value, fields)
            if self.ring is not None:
                self.ring[key] = 1
            return value
        pair = self.overflow.get(key)
        if pair is None:
            # Each slot faces at most one offer. If all have credit, or
            # all were hit, no overflow result can survive this frame.
            may_enter = self.depleted != 0 and len(self.hits) < limit
            pair = self._evaluate(key, may_enter)
            self.overflow[key] = pair
        return pair[0]

    def finish(self):
        if not self.limit:
            self.clear()
            return
        overflow = self.overflow
        if not overflow:
            return

        ring = self.ring
        if ring is None:
            ring = self.ring = OrderedDict.fromkeys(self, 1)
        offers = overflow
        if len(overflow) > self.limit:
            # At most one visit per slot per frame. Rotate the sampled
            # positions instead of always considering just the first keys.
            stride = (len(overflow) + self.limit - 1) // self.limit
            offset = self.phase % stride
            offers = tuple(overflow)[offset::stride]
            self.phase = (offset + 1) % stride

        hits = self.hits
        for key in offers:
            old, credit = ring.popitem(last=False)
            if credit == 0:
                self.depleted -= 1
            if old in hits:
                hits.remove(old)
                credit = min(credit + 2, 3)
            if credit:
                # Charge the resident instead of searching for another victim.
                ring[old] = credit - 1
                if credit == 1:
                    self.depleted += 1
            else:
                self._remove(old)
                self._install(key, *overflow[key])
                ring[key] = 1
        overflow.clear()


class _Sources(_Cache):
    def __init__(self, score, post, initial, capacity):
        super().__init__(score, capacity)
        self.posts = _Cache(post, capacity)
        self.fields = None if initial is None else initial.copy()
        self.reverse = {}
        self.forward = {}
        self.names = set()

    def _read(self, name):
        self.names.add(name)
        return self.fields[name]

    def _evaluate(self, key, track):
        fields = self.fields
        dependencies = ()
        if fields is None:
            raw = self.function(key)
        elif not track:
            raw = self.function(key, fields.__getitem__)
        else:
            raw = self.function(key, self._read)
            dependencies = tuple(self.names)
            self.names.clear()

        posts = self.posts
        if posts.ring is not None and raw in posts:
            posts.hits.add(raw)
        return posts[raw], dependencies

    def _install(self, key, value, dependencies):
        self[key] = value
        if dependencies:
            self.forward[key] = dependencies
            for name in dependencies:
                group = self.reverse.get(name)
                if group is None:
                    group = self.reverse[name] = set()
                group.add(key)

    def _remove(self, key):
        del self[key]
        for name in self.forward.pop(key, ()):
            group = self.reverse[name]
            group.remove(key)
            if not group:
                del self.reverse[name]

    def revise(self, changes):
        dirty = set()
        for name, value in changes.items():
            if value != self.fields[name]:
                self.fields[name] = value
                dirty.update(self.reverse.get(name, ()))
        for key in dirty:
            self._remove(key)
            if self.ring is not None:
                if self.ring.pop(key) == 0:
                    self.depleted -= 1
                self.hits.discard(key)
        return bool(dirty)

    def record_hits(self, items):
        if self.ring is None or not items:
            return
        if len(items) == 1:
            if items[0] in self:
                self.hits.add(items[0])
        else:
            # Mark current residents before deciding whether to trace misses.
            self.hits.update(self.keys() & set(items))


def _positions(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.sources = _Sources(score, post, initial, capacity)
        self.k = k
        self.saved = None

    def apply(self, items, changes):
        cache = self.sources
        dirty = changes and cache.revise(changes)
        if not dirty and self.saved is not None and items == self.saved[0]:
            return self.saved[1]

        cache.record_hits(items)
        values = tuple(map(cache.__getitem__, items))
        retain = cache.limit and len(items) <= cache.limit and not cache.overflow
        cache.finish()
        cache.posts.finish()
        reply = values if self.k is None else _positions(values, self.k)
        self.saved = (items, reply) if retain else None
        return reply


def make(score, post, initial, k, capacity):
    """Construct a private processor for one stream of frames."""
    return _Stream(score, post, initial, k, capacity)
