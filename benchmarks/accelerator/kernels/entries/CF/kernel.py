"""Frame-based cache admission for deterministic integer maps and rankings."""

from collections import Counter
from heapq import nlargest


# Saturating countdown for approximate evidence of a prior visit.
_DECAY = b"\0" + bytes(range(255))


class _Credits:
    __slots__ = ("limit", "members", "bands", "trail", "values")

    def __init__(self, limit):
        self.limit = limit
        self.members = {}
        self.bands = [{} for _ in range(16)] if limit else []
        self.trail = None
        self.values = {}

    def remove(self, key):
        del self.members.pop(key)[key]
        del self.values[key]

    def promote(self, demand):
        hot = self.bands[15]
        members = self.members
        for key in demand:
            group = members.get(key)
            if group is not None and group is not hot:
                del group[key]
                hot[key] = None
                members[key] = hot

    def _age(self):
        # Pointers to groups survive the shift. Only expired entries merge.
        bands = self.bands
        expired = bands.pop(1)
        bands.append({})
        if not bands[0]:
            bands[0] = expired
        elif expired:
            bands[0].update(expired)
            self.members.update(dict.fromkeys(expired, bands[0]))

    def select(self, demand):
        """Reserve keys and return misses and displaced residents."""
        members = self.members
        misses = [key for key in demand if key not in members]
        free = self.limit - len(members)
        if len(misses) > free:
            self._age()
        if len(misses) < len(demand):
            self.promote(demand)
        bands = self.bands
        if len(misses) <= free:
            for key in misses:
                group = bands[3 if demand[key] > 1 else 1]
                group[key] = None
                members[key] = group
            return misses, ()

        trail = self.trail
        if trail is None:
            bits = min(15, max(9, (self.limit - 1).bit_length() + 5))
            trail = bytearray(1 << bits)
        mask = len(trail) - 1
        fresh = trail.translate(_DECAY)
        queues = [[] for _ in range(8)]
        for key in misses:
            slot = hash(key) & mask
            weight = 3 if demand[key] > 1 else 1
            queues[weight + (4 if trail[slot] else 0)].append(key)
            fresh[slot] = 8

        lost = []
        lowest = 0
        for weight in (7, 5, 3, 1):
            candidates = queues[weight]
            if not candidates:
                continue
            # Fill vacancies, then take only residents at or below this credit.
            while free < len(candidates) and lowest <= weight:
                group = bands[lowest]
                if not group:
                    lowest += 1
                    continue
                key, _ = group.popitem()
                del members[key]
                lost.append(key)
                fresh[hash(key) & mask] = 8
                free += 1
            if free:
                target = bands[weight]
                for key in candidates[:free]:
                    target[key] = None
                    members[key] = target
            if free < len(candidates):
                break
            free -= len(candidates)
        self.trail = fresh
        return misses, lost

    def trim(self, misses, lost):
        # Small changes can leave the dictionary in place. Rebuild after a sweep
        # to release oversized scratch storage before the next frame.
        values = self.values
        if len(values) > 2 * self.limit:
            self.values = {key: values[key] for key in self.members}
        elif len(values) > self.limit:
            for key in lost:
                del values[key]
            for key in misses:
                if key not in self.members:
                    del values[key]


def _reply(grades, k):
    if k is None:
        return grades
    n = len(grades)
    if k == 1:
        return (grades.index(max(grades)),)
    if 16 * k < n:
        return tuple(nlargest(k, range(n), key=grades.__getitem__))
    return tuple(sorted(range(n), key=grades.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = ("_score", "_post", "_fields", "_k", "_limit", "_source",
                 "_second", "_dependencies", "_users", "_last", "_answer", "_boosted")

    def __init__(self, score, post, initial, k, capacity):
        self._score, self._post = score, post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._limit = capacity
        self._source = _Credits(capacity)
        self._second = _Credits(capacity)
        self._dependencies = {}
        self._users = {}
        self._last = self._answer = None
        self._boosted = False

    def _unlink(self, key):
        for name in self._dependencies.pop(key, ()):
            owners = self._users[name]
            owners.discard(key)
            if not owners:
                del self._users[name]

    def _change(self, changes):
        for name, value in changes.items():
            if self._fields[name] != value:
                self._fields[name] = value
                owners = self._users.get(name)
                if owners:
                    self._last = self._answer = None
                    while owners:
                        key = owners.pop()
                        self._unlink(key)
                        self._source.remove(key)

    def _evaluate(self, misses, values, post_values):
        """Record reads only for keys already chosen for cross-frame reuse."""
        score, post = self._score, self._post
        fields = self._fields
        reserved = self._source.members
        raw_keys = []
        if fields is not None:
            def direct(field_name):
                return fields[field_name]

            def read(field_name):
                used.add(field_name)
                return fields[field_name]

        for key in misses:
            if fields is None:
                raw = score(key)
            elif key not in reserved:
                raw = score(key, direct)
            else:
                used = set()
                raw = score(key, read)
                if used:
                    self._dependencies[key] = used
                    for name in used:
                        owners = self._users.get(name)
                        if owners is None:
                            self._users[name] = {key}
                        else:
                            owners.add(key)
            value = post_values.get(raw)
            if value is None:
                value = post_values[raw] = post(raw)
            values[key] = value
            if self._limit:
                raw_keys.append(raw)

        if raw_keys:
            second = self._second
            new, lost = second.select(Counter(raw_keys))
            second.trim(new, lost)

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        if not items:
            return ()
        if not self._limit:
            values = {}
            self._evaluate(dict.fromkeys(items), values, {})
            return _reply(tuple(map(values.__getitem__, items)), self._k)
        source = self._source
        if items == self._last:
            if not self._boosted:
                source.promote(self._last)
                self._boosted = True
            return self._answer

        self._last = self._answer = None
        values = source.values
        grades = None
        if len(items) <= self._limit and items[0] in values:
            try:
                grades = tuple(map(values.__getitem__, items))
            except KeyError:
                pass
        if grades is not None:
            source.promote(items)
            save = True
            self._boosted = True
        else:
            demand = Counter(items)
            misses, lost = source.select(demand)
            if self._fields is not None:
                for key in lost:
                    self._unlink(key)
            if misses:
                self._evaluate(misses, values, self._second.values)
            grades = tuple(map(values.__getitem__, items))
            source.trim(misses, lost)
            save = len(items) <= self._limit and demand.keys() <= source.members.keys()
            self._boosted = False
        result = _reply(grades, self._k)
        if save:
            self._last = items
            self._answer = result
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
