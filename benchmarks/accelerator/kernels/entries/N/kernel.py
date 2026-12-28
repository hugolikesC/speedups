"""Online mapping and stable top-k with conditional read tracking."""

from bisect import bisect_left, bisect_right
from collections import OrderedDict, defaultdict
from heapq import nlargest
from itertools import islice


def _reader(fields, seen):
    record = seen.add

    def read(name):
        record(name)
        return fields[name]

    return read


def _best(items, values, count):
    # Both selection methods retain the iteration order on equal scores.
    scores = list(map(values.__getitem__, items))
    indices = range(len(items))
    if count * 8 < len(items):
        return nlargest(count, indices, key=scores.__getitem__)
    return sorted(indices, key=scores.__getitem__, reverse=True)[:count]


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.k = k
        self.capacity = capacity
        self.fields = None if initial is None else initial.copy()
        self.seen = set()
        self.read = None if initial is None else _reader(self.fields, self.seen)
        self.dependencies = {}
        self.users = defaultdict(set)
        self.values = {}
        self.posts = OrderedDict()
        self.frame = self.answer = self.places = None
        self.head = []

    def apply(self, items, changes):
        same = self.frame is items
        if not same and self.frame == items:
            self.frame = items  # Remember the latest equal tuple for identity hits.
            same = True
        if not changes:
            return self.answer if same else self._reshape(items, ())

        # Borrow a single affected bucket. Its keys must read that field
        # again, since every earlier read still gives its old answer. With
        # several affected buckets, a branch can drop a later dependency.
        dirty = None
        borrowed = False
        for name, value in changes.items():
            if self.fields[name] == value:
                continue
            self.fields[name] = value
            bucket = self.users.get(name)
            if bucket:
                if dirty is None:
                    dirty = bucket
                    borrowed = True
                elif borrowed:
                    dirty = dirty.union(bucket)
                    borrowed = False
                else:
                    dirty.update(bucket)
        if not same:
            # Eviction can remove subscribers even before rescoring starts.
            if borrowed:
                dirty = dirty.copy()
            return self._reshape(items, dirty or ())
        if not dirty:
            return self.answer

        # A read path can change even when the raw or final value stays equal.
        moved = {}
        values = self.values
        for key in dirty:
            old = values[key]
            new = self._evaluate(key)
            if old != new:
                moved[key] = old
                values[key] = new
        self._trim()
        if moved:
            if self.k is None:
                self.answer = self._patch(moved)
            elif self.head:
                self.answer = self._repair(moved)
            else:
                self.answer = tuple(_best(items, values, self.k))
        return self.answer

    def _unlink(self, key, name):
        bucket = self.users[name]
        bucket.remove(key)
        if not bucket:
            del self.users[name]

    def _evaluate(self, key):
        if self.read is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.read)
            seen = self.seen
            old = self.dependencies.get(key)
            if old != seen:
                if old:
                    for name in old:
                        if name not in seen:
                            self._unlink(key, name)
                if seen:
                    for name in seen:
                        if not old or name not in old:
                            self.users[name].add(key)
                    self.dependencies[key] = seen.copy()
                elif old:
                    del self.dependencies[key]
            seen.clear()
        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        return value

    def _trim(self):
        while len(self.posts) > self.capacity:
            self.posts.popitem(last=False)

    def _reshape(self, items, dirty):
        # Admit the first C distinct keys. Keep overflow entirely transient.
        cap = self.capacity
        spill = None
        if len(items) <= cap:
            active = set(items)
        else:
            unique = dict.fromkeys(items)
            if len(unique) <= cap:
                active = set(unique)
            else:
                spill = unique
                active = set(islice(unique, cap))

        values = self.values
        leaving = values.keys() - active
        for key in leaving:
            if spill is not None and key in spill and key not in dirty:
                spill[key] = values[key]
            del values[key]
            for name in self.dependencies.pop(key, ()):
                self._unlink(key, name)

        needed = active.difference(values)
        if dirty:
            needed.update(dirty - leaving)
        for key in needed:
            values[key] = self._evaluate(key)
        if spill is not None:
            self._overflow(spill)
            values = spill
        self._trim()

        retain = cap and len(items) <= cap
        self.frame = items if retain else None
        self.answer = self.places = None
        self.head = []
        if self.k is None:
            answer = tuple(map(values.__getitem__, items))
        elif retain and self.read is not None and self.k * 4 < len(items):
            answer = self._refill()
        else:
            answer = tuple(_best(items, values, self.k))
        if retain:
            self.answer = answer
        return answer

    def _overflow(self, spill):
        # Avoid recording dependencies for keys that cannot survive this call.
        spill.update(self.values)
        read = None if self.fields is None else self.fields.__getitem__
        extra = {}
        score = self.score
        for key in islice(spill, self.capacity, None):
            if spill[key] is not None:
                continue
            raw = score(key) if read is None else score(key, read)
            value = self.posts.get(raw)
            if value is None:
                value = extra.get(raw)
                if value is None:
                    value = extra[raw] = self.post(raw)
            spill[key] = value

    def _index(self):
        if self.places is None:
            if len(self.frame) == len(self.values):
                self.places = {key: (i,) for i, key in enumerate(self.frame)}
            else:
                places = defaultdict(list)
                for i, key in enumerate(self.frame):
                    places[key].append(i)
                self.places = places
        return self.places

    def _patch(self, moved):
        if len(moved) * 4 > len(self.values):
            return tuple(map(self.values.__getitem__, self.frame))
        places = self._index()
        if len(places) < len(self.frame):
            if sum(len(places[x]) for x in moved) * 4 > len(self.frame):
                return tuple(map(self.values.__getitem__, self.frame))
        answer = list(self.answer)
        for key in moved:
            value = self.values[key]
            for i in places[key]:
                answer[i] = value
        return tuple(answer)

    def _refill(self):
        # The head is an exact sorted prefix, including a few spare positions.
        self.width = min(len(self.frame), self.k + 8)
        best = _best(self.frame, self.values, self.width)
        self.head = [(-self.values[self.frame[i]], i) for i in best]
        return tuple(best[:self.k])

    def _repair(self, moved):
        if len(moved) * 4 > len(self.frame):
            return self._refill()
        head = self.head
        limit = head[-1]
        floor = -limit[0]
        values = self.values
        relevant = set()
        for key, old in moved.items():
            peak = max(old, values[key])
            if peak < floor:
                continue
            places = self._index()
            if peak > floor or places[key][0] <= limit[1]:
                relevant.add(key)
        if not relevant:
            return self.answer

        # Common case with one edited position. If its rank stays fixed or
        # only the spare positions move, the existing answer is still exact.
        if len(relevant) == 1:
            key = next(iter(relevant))
            if len(places[key]) == 1:
                i = places[key][0]
                before = (-moved[key], i)
                after = (-values[key], i)
                start = end = self.width
                if before <= limit:
                    start = bisect_left(head, before)
                    head.pop(start)
                if after <= limit:
                    end = bisect_left(head, after)
                    head.insert(end, after)
                    if len(head) > self.width:
                        head.pop()
                if len(head) < self.k:
                    return self._refill()
                if start == end or min(start, end) >= self.k:
                    return self.answer
                return tuple(i for _, i in head[:self.k])

        # Any unchanged position outside the old prefix is strictly worse
        # than limit. Retain only candidates proven to precede that tail.
        pool = [pair for pair in head if self.frame[pair[1]] not in relevant]
        for key in relevant:
            value = values[key]
            if value >= floor:
                indices = places[key]
                stop = min(len(indices), self.width)
                if value == floor:
                    stop = bisect_right(indices, limit[1], 0, stop)
                if len(pool) + stop > 2 * self.width:
                    return self._refill()
                pool.extend((-value, i) for i in indices[:stop])
        if len(pool) < self.k:
            return self._refill()
        pool.sort()
        self.head = pool[:self.width]
        return tuple(i for _, i in self.head[:self.k])


def make(score, post, initial, k, capacity):
    """Build a private processor for one stream."""
    return _Stream(score, post, initial, k, capacity)
