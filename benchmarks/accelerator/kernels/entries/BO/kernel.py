"""Adaptive value reuse and stable position selection for integer streams."""

from collections import defaultdict
from itertools import compress, repeat
from operator import ne


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 48:
        left, middle, right = values[n // 4], values[n // 2], values[3 * n // 4]
        # Skip the count if no two probes agree. A missed plateau only costs
        # a fallback sort, and a matching pair must still pass a full count.
        pivot = left if left == right else middle
        same = values.count(pivot) if pivot == left or pivot == right else 0
        if same == n:
            return tuple(range(k))
        if 8 * same >= 7 * n:
            # Keep exceptions in position order. The gaps between them are
            # the equal-score tier, already ordered by the tie breaker.
            exceptions = list(compress(range(n), map(ne, values, repeat(pivot))))
            result = [i for i in exceptions if values[i] > pivot]
            result.sort(key=values.__getitem__, reverse=True)
            if len(result) >= k:
                return tuple(result[:k])
            target = min(k, len(result) + same)
            start = 0
            for stop in exceptions:
                if start < stop:
                    result.extend(range(start, min(stop, start + target - len(result))))
                    if len(result) == target:
                        break
                start = stop + 1
            if len(result) < target:
                result.extend(range(start, start + target - len(result)))
            if len(result) < k:
                bottom = [i for i in exceptions if values[i] < pivot]
                bottom.sort(key=values.__getitem__, reverse=True)
                result.extend(bottom[:k - len(result)])
            return tuple(result)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Adaptive(dict):
    def __init__(self):
        self.hot = False
        self.wait = 0

    def use(self, keys, capacity):
        n = len(keys)
        sample = keys if n <= 32 else keys[::((n + 31) // 32)]
        unique = set(sample)
        hits = len(sample) - len(unique)
        if self:
            hits += sum(map(self.__contains__, unique))
        if hits * (6 if self.hot else 3) >= len(sample):
            return True
        # A cold stream needs occasional admission to discover temporal reuse.
        if n <= capacity:
            if not self.wait:
                return True
            self.wait -= 1
        return False

    def account(self, calls, before, capacity):
        # Evictions and invalidation never occur during a lookup pass.
        misses = len(self) - before
        if calls and capacity:
            hits = calls - misses
            self.hot = 2 * hits >= calls
            self.wait = 3 if 3 * hits < calls else 0
        return misses


class _Post(_Adaptive):
    def __init__(self, function):
        super().__init__()
        self.function = function

    def __missing__(self, raw):
        value = self.function(raw)
        self[raw] = value
        return value


class _Source(_Adaptive):
    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.track = initial is not None and capacity > 0
        self.users = defaultdict(set)
        self.names = {}
        self.reads = None

    def clear(self):
        super().clear()
        self.users.clear()
        self.names.clear()

    def read(self, field):
        self.reads.add(field)
        return self.fields[field]

    def __missing__(self, item):
        if self.fields is None:
            raw = self.score(item)
        elif self.track:
            self.reads = used = set()
            raw = self.score(item, self.read)
            self.reads = None
            if used:
                self.names[item] = used
                for field in used:
                    self.users[field].add(item)
        else:
            raw = self.score(item, self.fields.__getitem__)
        value = self.post[raw]
        self[item] = value
        return value

    def change(self, changes):
        dirty = set()
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                dirty.update(self.users.get(field, ()))
        if dirty:
            self.evict(dirty)
            return True
        return False

    def evict(self, dirty):
        if len(dirty) == len(self):
            self.clear()
        else:
            for item in dirty:
                del self[item]
                for field in self.names.pop(item, ()):
                    self.users[field].discard(item)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.source = _Source(score, _Post(post), initial, capacity)
        self.k = k
        self.capacity = capacity
        self.previous = self.ranked = self.answer = None

    def apply(self, items, changes):
        source = self.source
        if changes and source.change(changes):
            self.previous = None
        if not items:
            return ()
        if items == self.previous:
            return self.answer

        cap = self.capacity
        post = source.post
        before_post = len(post)
        use_source = source.use(items, cap)
        if use_source:
            before = len(source)
            values = tuple(map(source.__getitem__, items))
            calls = source.account(len(items), before, cap)
            post.account(calls, before_post, cap)
            if len(source) > cap:
                if len(items) <= cap:
                    source.evict(set(source).difference(items))
                else:
                    source.clear()
        else:
            if source.fields is None:
                raw = tuple(map(source.score, items))
            else:
                raw = tuple(map(source.score, items, repeat(source.fields.__getitem__)))
            if post.use(raw, cap):
                values = tuple(map(post.__getitem__, raw))
                post.account(len(raw), before_post, cap)
            else:
                values = tuple(map(post.function, raw))

        if len(post) > cap:
            post.clear()
        if self.k is None:
            answer = values
        elif values == self.ranked:
            answer = self.answer
        else:
            answer = _rank(values, self.k)
        if len(items) <= cap:
            self.previous = items if use_source else None
            self.ranked = values if self.k is not None else None
            self.answer = answer
        else:
            self.previous = self.ranked = self.answer = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
