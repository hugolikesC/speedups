"""Online integer pipelines with shared invalidation and ordered gathering."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice
from operator import itemgetter


class _Reads(dict):
    """One scratch dictionary per stream, emptied after each tracked score."""

    def __init__(self, state):
        self.state = state

    def __missing__(self, name):
        value = self.state[name]
        self[name] = value
        return value


class _Route:
    __slots__ = ("names", "keys")

    def __init__(self, names):
        self.names = names
        self.keys = []


class _Values(dict):
    """Source keys map directly to final integers, including on cache hits."""

    def __init__(self, score, post, initial):
        self.score = score
        self.post = post
        self.posts = {}
        self.state = None if initial is None else initial.copy()
        self.routes = {}
        self.watch = defaultdict(set)
        if self.state is not None:
            self.trace = _Reads(self.state)
            self.read = self.trace.__getitem__
            self.untracked = self.state.__getitem__

    def __missing__(self, key):
        if self.state is None:
            raw = self.score(key)
        elif not self.track:
            raw = self.score(key, self.untracked)
        else:
            self.track -= 1
            raw = self.score(key, self.read)
            if self.trace:
                names = tuple(self.trace)
                self.trace.clear()
                route = self.routes.get(names)
                if route is None:
                    route = self.routes[names] = _Route(names)
                    for name in names:
                        self.watch[name].add(route)
                route.keys.append(key)

        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        self[key] = value
        return value

    def _unlink(self, route):
        del self.routes[route.names]
        for name in route.names:
            routes = self.watch[name]
            routes.remove(route)
            if not routes:
                del self.watch[name]

    def replace(self, changes):
        stale = None
        for name, value in changes.items():
            if self.state[name] != value:
                self.state[name] = value
                affected = self.watch.get(name)
                if affected:
                    if stale is None:
                        stale = affected.copy()
                    else:
                        stale.update(affected)
        if stale is None:
            return False
        for route in stale:
            self._unlink(route)
            for key in route.keys:
                del self[key]
        return True

    def trim(self, items, capacity):
        if not capacity:
            self.clear()
            self.posts.clear()
            return
        if len(self) > capacity:
            # A retained key must occur among the first capacity distinct
            # requests. These can incur at most capacity new misses.
            keep = {}
            for key in items:
                keep[key] = self[key]
                if len(keep) == capacity:
                    break
            self.clear()
            self.update(keep)
            for route in tuple(self.routes.values()):
                route.keys = [key for key in route.keys if key in keep]
                if not route.keys:
                    self._unlink(route)

        if len(self.posts) > capacity:
            skip = len(self.posts) - capacity
            self.posts = dict(islice(self.posts.items(), skip, None))


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 32 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.cache = _Values(score, post, initial)
        self.k = k
        self.capacity = capacity
        self.previous = None

    def apply(self, items, changes):
        cache = self.cache
        invalidated = changes and cache.replace(changes)
        if not items:
            self.previous = None
            return ()

        prior = self.previous
        same = prior is not None and items == prior[0]
        if same and not invalidated:
            return prior[3]

        n = len(items)
        cache.track = min(self.capacity, n)
        if n == 1:
            gather = None
            values = (cache[items[0]],)
        else:
            gather = prior[1] if same else itemgetter(*items)
            values = gather(cache)
        cache.trim(items, self.capacity)

        if self.k is None:
            answer = values
        elif prior is not None and values == prior[2]:
            answer = prior[3]
        else:
            answer = _rank(values, self.k)
        self.previous = (items, gather, values, answer) if n <= self.capacity else None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
