"""Online gather of final values, with admission deferred to frame boundaries."""

from collections import Counter, defaultdict
from functools import cache, lru_cache
from heapq import nlargest
from itertools import islice


def _rank(values, k, distinct):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if 16 * k < n:
        # A common maximum can supply the whole prefix. The estimates
        # only choose whether to try this; the exact count decides.
        if distinct * k <= n:
            top = max(values)
            if values.count(top) >= k:
                find = values.index
                result = []
                i = -1
                for _ in range(k):
                    i = find(top, i + 1)
                    result.append(i)
                return tuple(result)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _FrameOnly:
    """Zero capacity. Share repeated work within this call to apply only."""

    __slots__ = ("fields", "k", "lookup", "transform")

    def __init__(self, score, post, initial, k):
        self.fields = {} if initial is None else initial.copy()
        self.k = k
        transform = self.transform = cache(post)
        if initial is None:
            self.lookup = cache(lambda x: transform(score(x)))
        else:
            read = self.fields.__getitem__
            self.lookup = cache(lambda x: transform(score(x, read)))

    def apply(self, items, changes):
        self.fields.update(changes)
        values = tuple(map(self.lookup, items))
        self.lookup.cache_clear()
        self.transform.cache_clear()
        if self.k is None:
            return values
        return _rank(values, self.k, len(values))


class _Answers(dict):
    """A hit returns the final integer without calling any Python wrapper."""

    __slots__ = ("score", "transform", "capacity", "credit", "offset")

    def __init__(self, score, post, capacity):
        super().__init__()
        self.score = score
        self.transform = lru_cache(maxsize=min(capacity, 2**31 - 1))(post)
        self.capacity = capacity
        self.credit = {}
        self.offset = 0

    def __missing__(self, key):
        self[key] = value = self.transform(self.score(key))
        return value

    def trim(self, items, before, previous):
        # Existing survivors precede all inserts. Sampling only on overflow
        # avoids maintaining recency or frequency on the normal hit path.
        votes = Counter(items)
        if previous:
            # A short all-hit frame preceding a sweep is evidence too.
            votes.update(previous)
        for key in islice(self, before):
            weight = self.credit.get(key, 4)
            if key in votes:
                votes[key] += weight + 1
            elif weight > 2:
                votes[key] = weight - 1

        # Age out unconfirmed keys. Rotate equal-vote trials so a repeated
        # scan does not permanently favor its earliest one-off entries.
        keys = list(votes)
        if len(keys) > self.capacity:
            split = self.offset % len(keys)
            self.offset = (split + 1 + self.capacity // 2) % len(keys)
            if split:
                keys = keys[split:] + keys[:split]
            keys.sort(key=votes.__getitem__, reverse=True)
            del keys[self.capacity:]
        self.credit = {x: min(8, votes[x]) for x in keys}
        keep = {x: self[x] for x in keys}
        self.clear()
        self.update(keep)


class _Watched(_Answers):
    __slots__ = ("fields", "read", "used", "deps", "users")

    def __init__(self, score, post, capacity, initial):
        super().__init__(score, post, capacity)
        self.fields = fields = initial.copy()
        self.used = used = set()
        self.deps = {}
        self.users = defaultdict(set)

        def read(name):
            used.add(name)
            return fields[name]

        self.read = read

    def __missing__(self, key):
        self[key] = value = self.transform(self.score(key, self.read))
        if self.used:
            names = self.deps[key] = tuple(self.used)
            self.used.clear()
            # Beyond capacity, defer index construction until admission.
            if len(self) <= self.capacity:
                for name in names:
                    self.users[name].add(key)
        return value

    def replace(self, changes):
        for field, new in changes.items():
            if self.fields[field] == new:
                continue
            self.fields[field] = new
            for key in self.users.pop(field, ()):
                del self[key]
                self.credit.pop(key, None)
                for name in self.deps.pop(key):
                    if name != field:
                        group = self.users[name]
                        group.remove(key)
                        if not group:
                            del self.users[name]

    def trim(self, items, before, previous):
        super().trim(items, before, previous)
        old = self.deps
        self.deps = {}
        self.users.clear()
        for key in self:
            names = old.get(key)
            if names:
                self.deps[key] = names
                for name in names:
                    self.users[name].add(key)


class _Stream:
    __slots__ = ("answers", "gather", "k", "previous", "reply")

    def __init__(self, answers, k):
        self.answers = answers
        self.gather = answers.__getitem__
        self.k = k
        self.previous = self.reply = None

    def apply(self, items, changes):
        memo = self.answers
        if changes:
            size = len(memo)
            memo.replace(changes)
            if len(memo) != size:
                self.previous = self.reply = None
        if items == self.previous:
            return self.reply

        before = len(memo)
        values = tuple(map(self.gather, items))
        reply = values if self.k is None else _rank(values, self.k, len(memo))
        if len(memo) > memo.capacity:
            memo.trim(items, before, self.previous)
            self.previous = self.reply = None
        elif len(items) <= memo.capacity:
            self.previous, self.reply = items, reply
        else:
            self.previous = self.reply = None
        return reply


def make(score, post, initial, k, capacity):
    if capacity == 0:
        return _FrameOnly(score, post, initial, k)
    if initial is None:
        return _Stream(_Answers(score, post, capacity), k)
    return _Stream(_Watched(score, post, capacity, initial), k)
