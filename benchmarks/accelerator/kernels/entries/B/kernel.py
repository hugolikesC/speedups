"""Online map and stable top-k with bounded, scan-resistant memoization."""

from collections import defaultdict
from heapq import nlargest
from itertools import repeat
from operator import itemgetter


def _gather(table, items):
    if len(items) == 1:
        return (table[items[0]],)
    return itemgetter(*items)(table)


def _bulk(table, items, missing, limit, produce):
    """Resolve a nonempty batch. Take ownership of its distinct-key set."""
    fit = len(missing) <= limit
    if table:
        if len(table) > len(missing):
            missing -= table.keys() & missing
        else:
            missing.difference_update(table)
    if not missing:
        return _gather(table, items)

    # Very little avoidable work. Stream in input order without building a
    # scatter table. The oversized case intentionally leaves old entries alone.
    if len(missing) == len(items) or (not fit and 16 * len(missing) >= 15 * len(items)):
        missing.clear()  # Release this index before forming the next one.
        result = tuple(produce(items))
        if fit:
            table.update(zip(items, result))
        return result

    # For a nonfitting batch the scratch copy starts with fewer entries
    # than the number of distinct requests.
    todo = tuple(missing)
    missing.clear()
    dest = table if fit else table.copy()
    dest.update(zip(todo, produce(todo)))
    return _gather(dest, items)


class _Post(dict):
    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, raw):
        value = self.fn(raw)
        self[raw] = value
        return value

    def many(self, raw):
        return map(self.fn, raw)


class _Answers(dict):
    """A hit from itemgetter needs no Python callback."""

    def __init__(self, score, post, initial):
        self.score = score
        self.project = _Post(post)
        self.fields = None
        self.deps = {}
        if initial is not None:
            fields = self.fields = initial.copy()
            self.users = defaultdict(set)
            self.seen = set()
            record = self.seen.add

            def read(name):
                record(name)
                return fields[name]

            self.read = read

    def __missing__(self, item):
        if self.fields is None:
            raw = self.score(item)
        else:
            raw = self.score(item, self.read)
            if self.seen:
                names = self.deps[item] = tuple(self.seen)
                self.seen.clear()
                for name in names:
                    self.users[name].add(item)
        value = self.project[raw]
        self[item] = value
        return value

    def discard(self, keys):
        if not self.deps:
            for item in keys:
                del self[item]
            return
        for item in keys:
            del self[item]
            for name in self.deps.pop(item, ()):
                group = self.users[name]
                group.remove(item)
                if not group:
                    del self.users[name]

    def replace(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users.get(name, ()))
        if not dirty:
            return False
        if len(dirty) == len(self.deps):
            # Every tracked key is dirty. Keep any field-independent keys.
            self.deps.clear()
            self.users.clear()
            if len(dirty) == len(self):
                self.clear()
                return True
        self.discard(dirty)
        return True

    def raw(self, items):
        # Watched bulk evaluation is only used for transient answers.
        if self.fields is None:
            return map(self.score, items)
        return map(self.score, items, repeat(self.fields.__getitem__))


def _reply(values, k):
    if k is None:
        return values
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 12 * k < n:
        # For a frequent maximum, search disjoint suffixes for the first
        # k equal positions. Otherwise use stable heap selection.
        best = max(values)
        if values.count(best) >= k:
            start = 0
            positions = []
            for _ in range(k):
                index = values.index(best, start)
                positions.append(index)
                start = index + 1
            return tuple(positions)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    order = sorted(range(n), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._answers = _Answers(score, post, initial)
        self._limit = capacity
        self._k = k
        self._layout = self._saved = None

    def _fresh(self, items):
        raw = tuple(self._answers.raw(items))
        project = self._answers.project
        if len(raw) <= self._limit and (
            len(raw) < 32 or not project.keys().isdisjoint(raw[:8])
        ):
            return _gather(project, raw)
        return _bulk(project, raw, set(raw), self._limit, project.many)

    def apply(self, items, changes):
        """Apply replacements first, then return the whole immutable reply."""
        table = self._answers
        if changes and table.replace(changes):
            self._layout = self._saved = None
        if not items:
            return ()
        if items == self._layout:
            return self._saved

        n = len(items)
        limit = self._limit
        keys = set(items) if n > limit else None
        spill = keys is not None and len(keys) > limit
        if keys is not None and len(keys) == 1:
            if self._k is not None:
                return tuple(range(self._k))
            if not limit:
                return (table.project.fn(next(table.raw(items))),) * n
            values = (table[items[0]],) * n
        elif spill or (table.fields is None and n >= 32 and
                       (not table or table.keys().isdisjoint(items[:8]))):
            if keys is None:
                keys = set(items)
            values = _bulk(table, items, keys, limit, self._fresh)
        else:
            values = _gather(table, items)

        if len(table) > limit:
            table.discard(table.keys() - items)
            self._layout = self._saved = None
        if len(table.project) > limit:
            table.project.clear()

        result = _reply(values, self._k)
        if n <= limit:
            self._layout, self._saved = items, result
        return result


def make(score, post, initial, k, capacity):
    """Start one independent stream. Use initial=None for a plain unary score."""
    return _Stream(score, post, initial, k, capacity)
