"""Online direct execution and memoized gathers with bounded retention."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice, repeat
from operator import itemgetter

_DIRECT, _GATHER, _UNIFORM = range(3)


def _sample(items):
    n = len(items)
    if n <= 64:
        return items
    # A contiguous prefix and up to 48 positions across the rest.
    return items[:16] + items[16::(n - 16 + 47) // 48]


class _Bank(dict):
    """A dict of completed results, with a separate policy for short batches."""

    def __init__(self, capacity):
        super().__init__()
        self._cap = capacity
        self._gain = [4, 4]
        self._witness = None
        self._cold = 0

    def _reset(self):
        self.clear()

    def _drop(self):
        self.popitem()

    def _before(self, keys, plan):
        # Avoid pinning the first key forever in a full single-slot bank.
        if plan == _UNIFORM and self and len(self) == self._cap and keys[0] not in self:
            self._drop()
        return len(self)

    def _plan(self, keys):
        n = len(keys)
        if n == 1:
            return _UNIFORM
        if n <= 8 and self._gain[0] >= 5:
            return _GATHER

        # Only the choice of algorithm depends on sampling.
        sample = _sample(keys)
        distinct = set(sample)
        m = len(sample)
        if len(distinct) == 1 and (m == n or keys.count(keys[0]) == n):
            return _UNIFORM

        known = sum(map(self.__contains__, distinct)) if self else 0
        overlap = known
        if self._witness:
            overlap = max(overlap, len(self._witness.intersection(distinct)))

        # Pair collisions become more informative as n grows relative to
        # the sample. Cap that extrapolation to resist a lone coincidence.
        span = min(n, max(m, m * m // 8))
        evidence = overlap * m + (m - len(distinct)) * span
        if evidence * self._gain[n > 64] >= m * m:
            if self and not known and len(self) == self._cap:
                self._reset()
            return _GATHER

        if self._cap:
            self._cold = min(3, self._cold + 1)
            if self._cold == 3 and not known and self:
                self._reset()
                self._cold = 1
        return _DIRECT

    def _seed(self, keys, values, watched=False):
        # Direct work should not displace a hot set on a single cold frame.
        room = min(64, self._cap - len(self))
        if room:
            probes = _sample(keys)[:room]
            if watched:
                # Keep hints alone. These results have no dependency trace.
                self._witness = frozenset(probes)
            else:
                self.update(zip(probes, _sample(values)))

    def _finish(self, n, before):
        # During a gather the dictionary only grows, once per distinct miss.
        misses = len(self) - before
        if not self._cap:
            self.clear()
            return misses
        self._gain[n > 64] = 2 + 4 * (n - misses) // n
        self._cold = 0
        self._witness = None
        extra = len(self) - self._cap
        if extra > self._cap:
            keep = tuple(islice(self.items(), self._cap))
            self.clear()
            self.update(keep)
        elif extra > 0:
            for _ in range(extra):
                self.popitem()
        return misses


def _gather(bank, keys, plan):
    if plan == _UNIFORM:
        return (bank[keys[0]],) * len(keys)
    return itemgetter(*keys)(bank)


class _Projection(_Bank):
    def __init__(self, post, capacity):
        super().__init__(capacity)
        self._post = post

    def __missing__(self, value):
        self[value] = result = self._post(value)
        return result

    def _batch(self, values):
        plan = self._plan(values)
        if plan == _DIRECT:
            result = tuple(map(self._post, values))
            self._seed(values, result)
        else:
            before = self._before(values, plan)
            result = _gather(self, values, plan)
            self._finish(len(values), before)
        return result


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n >= 64 and len(set(values[:16])) <= 8:
        top = max(values)
        count = values.count(top)
        if count == n:
            return tuple(range(k))
        if count >= k:
            result = []
            start = 0
            for _ in range(k):
                i = values.index(top, start)
                result.append(i)
                start = i + 1
            return tuple(result)
    if 8 * k <= n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream(_Bank):
    def __init__(self, score, post, initial, k, capacity):
        super().__init__(capacity)
        self._score = score
        self._project = _Projection(post, capacity)
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._users = defaultdict(set)
        self._links = {}
        self._active = self._trace = None
        self._last = self._reply = None
        self._covered = False

    def _reset(self):
        self.clear()
        self._users.clear()
        self._links.clear()

    def _drop(self):
        key, _ = self.popitem()
        for bucket in self._links.pop(key, ()):
            bucket.discard(key)

    def _read(self, name):
        bucket = self._users[name]
        if self._active not in bucket:
            bucket.add(self._active)
            self._trace.append(bucket)
        return self._fields[name]

    def __missing__(self, key):
        if self._fields is None:
            raw = self._score(key)
        elif len(self) < self._cap:
            self._active, self._trace = key, []
            raw = self._score(key, self._read)
            if self._trace:
                self._links[key] = self._trace
            self._active = self._trace = None
        else:
            # Entries beyond the admission limit live only in this gather.
            raw = self._score(key, self._fields.__getitem__)
        self[key] = value = self._project[raw]
        return value

    def _replace(self, changes):
        changed = False
        for name, value in changes.items():
            if self._fields[name] == value:
                continue
            changed = True
            self._fields[name] = value
            bucket = self._users.get(name)
            while bucket:
                key = bucket.pop()
                del self[key]
                for other in self._links.pop(key):
                    other.discard(key)
        return changed

    def apply(self, items, changes):
        invalidate = False
        if changes:
            before = len(self)
            changed = self._replace(changes)
            # A fully traced reply survives edits with no affected source.
            invalidate = changed and (not self._covered or len(self) != before)
        if not invalidate and self._last == items:
            return self._reply
        self._last = self._reply = None
        if not items:
            return ()

        n = len(items)
        plan = self._plan(items)
        if plan == _DIRECT:
            retain = len(self) + n <= self._cap
            if self._fields is None:
                raw = tuple(map(self._score, items))
            else:
                raw = tuple(map(self._score, items, repeat(self._fields.__getitem__)))
            values = self._project._batch(raw)
            self._seed(items, values, self._fields is not None)
        else:
            if plan == _UNIFORM and self._k is not None:
                return tuple(range(self._k))
            before, post_before = self._before(items, plan), len(self._project)
            values = _gather(self, items, plan)
            retain = n <= self._cap and len(self) <= self._cap
            misses = self._finish(n, before)
            if misses:
                self._project._finish(misses, post_before)

        reply = values if self._k is None else _rank(values, self._k)
        if retain:
            self._last, self._reply = items, reply
            self._covered = plan != _DIRECT
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
