"""Online mapping and ranking with a deferred index of observed read paths."""

from heapq import nlargest
from itertools import islice


class _Posts(dict):
    __slots__ = ("compute",)

    def __init__(self, post):
        self.compute = post

    def __missing__(self, raw):
        value = self[raw] = self.compute(raw)
        return value


class _Paths:
    """Each live key belongs to at most one bucket of equal read paths."""

    __slots__ = ("seen", "read", "groups", "directory", "edges", "credit",
                 "indexed", "empty")

    def __init__(self, fields):
        seen = self.seen = {}

        def read(name):
            seen[name] = None
            return fields[name]

        self.read = read
        self.groups = {}
        self.directory = {}
        self.edges = self.credit = self.empty = 0
        self.indexed = False

    def bind(self, key):
        if not self.seen:
            return
        path = tuple(self.seen)
        self.seen.clear()
        group = self.groups.get(path)
        if group is None:
            group = self.groups[path] = []
            self.edges += len(path)
            if self.indexed:
                for name in path:
                    self.directory.setdefault(name, []).append(group)
            else:
                for name in path:
                    self.directory[name] = None
        elif not group:
            self.empty -= 1
        group.append(key)

    def index(self):
        directory = {}
        for path, group in self.groups.items():
            for name in path:
                directory.setdefault(name, []).append(group)
        self.directory = directory
        self.indexed = True

    def invalidate(self, fields, changes):
        dirty = set()
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                if name in self.directory:
                    dirty.add(name)
        if not dirty:
            return ()

        # Pay for the reverse links only after past sparse scans have
        # skipped enough unrelated dependencies to justify construction.
        if not self.indexed and self.credit >= 2 * self.edges:
            self.index()
        victims = []
        use_links = self.indexed and (
            len(dirty) == 1 or
            sum(len(self.directory[f]) for f in dirty) <= len(self.groups)
        )
        if use_links:
            for name in dirty:
                for group in self.directory[name]:
                    if group:
                        victims.extend(group)
                        group.clear()
                        self.empty += 1
        else:
            for path, group in self.groups.items():
                if dirty.isdisjoint(path):
                    if not self.indexed:
                        self.credit += len(path)
                elif group:
                    victims.extend(group)
                    group.clear()
                    self.empty += 1
        return victims

    def retain(self, keep):
        for group in self.groups.values():
            if group:
                group[:] = [key for key in group if key in keep]
                if not group:
                    self.empty += 1

    def compact(self):
        # A cleared list stays linked so returning paths can refill it.
        if self.empty * 2 <= len(self.groups) + 8:
            return
        self.groups = {p: g for p, g in self.groups.items() if g}
        self.edges = sum(map(len, self.groups))
        self.credit = self.empty = 0
        if self.indexed and self.groups:
            self.index()
        else:
            self.directory = {name: None for path in self.groups for name in path}
            self.indexed = False


class _Values(dict):
    __slots__ = ("score", "posts", "paths", "read")

    def __init__(self, score, post, fields, capacity):
        self.score = score
        self.posts = _Posts(post)
        self.paths = None
        if fields is None:
            self.read = None
        elif fields and capacity:
            self.paths = _Paths(fields)
            self.read = self.paths.read
        else:
            self.read = fields.__getitem__

    def __missing__(self, key):
        if self.read is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.read)
            if self.paths is not None:
                self.paths.bind(key)
        value = self[key] = self.posts[raw]
        return value


class _Stream:
    __slots__ = ("fields", "k", "capacity", "values", "last", "members",
                 "answer", "floor", "positions", "passes")

    def __init__(self, score, post, initial, k, capacity):
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.values = _Values(score, post, self.fields, capacity)
        self.last = self.members = self.answer = self.floor = None
        self.positions = None
        self.passes = 0

    def _trim(self, items):
        values, cap = self.values, self.capacity
        if not cap:
            values.clear()
            values.posts.clear()
            return
        if len(values) > cap:
            # Keep the current frame when possible. A longer frame keeps
            # only distinct keys from its last capacity positions.
            keep = set(items[-cap:])
            retained = {key: values[key] for key in keep}
            values.clear()
            values.update(retained)
            if values.paths is not None:
                values.paths.retain(keep)
        if values.paths is not None:
            values.paths.compact()
        posts = values.posts
        if len(posts) > cap:
            kept = {raw: posts[raw] for raw in islice(reversed(posts), (cap + 1) // 2)}
            posts.clear()
            posts.update(kept)

    def _repair(self, items, moved):
        """Try a small repair before gathering every output again."""
        k, values, n = self.k, self.values, len(items)
        if n < 64 or 8 * len(moved) > n or (k and 8 * k > n):
            return None
        if self.positions is None:
            if self.passes < 2:
                self.passes += 1
                return None
            positions = {}
            for i, key in enumerate(items):
                positions.setdefault(key, []).append(i)
            self.members = self.positions = positions
        positions = self.positions
        if k is None:
            if sum(len(positions[key]) for key in moved) * 4 > n:
                return None
            updated = list(self.answer)
            for key in moved:
                value = values[key]
                for i in positions[key]:
                    updated[i] = value
            return tuple(updated)

        # No unchanged loser can beat the old cutoff pair. Keep all old
        # winners whose keys stayed fixed and test changed contenders.
        touched = set(moved)
        pool = [i for i in self.answer if items[i] not in touched]
        boundary = self.answer[-1]
        for key in moved:
            value = values[key]
            if value >= self.floor:
                for i in positions[key][:k]:
                    if value == self.floor and i > boundary:
                        break
                    pool.append(i)
        if len(pool) < k or 4 * len(pool) > n:
            return None
        pool.sort(key=lambda i: (-values[items[i]], i))
        return tuple(pool[:k])

    def apply(self, items, changes):
        values = self.values
        victims = ()
        if changes:
            if values.paths is None:
                self.fields.update(changes)
            else:
                victims = values.paths.invalidate(self.fields, changes)

        if items == self.last:
            if not victims:
                return self.answer
            # Delay the membership set until a repeated order actually
            # has invalidations. Cold entries need no speculative scoring.
            if self.members is None:
                self.members = set(items)
            moved = []
            floor = self.floor
            for key in victims:
                old = values.pop(key)
                if key in self.members:
                    new = values[key]
                    if old != new and (floor is None or old >= floor or new >= floor):
                        moved.append(key)
            if not moved:
                self._trim(items)
                return self.answer
            repaired = self._repair(items, moved)
            if repaired is not None:
                self.answer = repaired
                if self.k is not None:
                    self.floor = values[items[repaired[-1]]]
                self._trim(items)
                return repaired
        else:
            self.members = self.positions = None
            self.passes = 0
            for key in victims:
                del values[key]

        scores = tuple(map(values.__getitem__, items))
        if self.k is None:
            answer = scores
        elif self.k == 1:
            answer = (scores.index(max(scores)),)
        elif self.k * 32 < len(items):
            answer = tuple(nlargest(self.k, range(len(items)), key=scores.__getitem__))
        else:
            answer = tuple(sorted(range(len(items)), key=scores.__getitem__,
                                  reverse=True)[:self.k])

        self._trim(items)
        if self.capacity and len(items) <= self.capacity:
            self.last = items
            self.answer = answer
            if self.k is not None:
                self.floor = scores[answer[-1]]
        else:
            self.last = self.answer = self.floor = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
