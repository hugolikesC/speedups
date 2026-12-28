"""Online scoring with independent reuse decisions at the two stages."""
from collections import defaultdict
from heapq import nlargest
from itertools import chain, filterfalse, islice, repeat
from math import isqrt


_TINY = 12
_BLOCK = 4096


def _probe(values):
    """A prefix and two adjacent lanes covering every cyclic displacement."""
    n = len(values)
    if n <= 64:
        return values
    step = isqrt(2 * n)
    return values[:step] + values[step::step] + values[step + 1::step]


def _positions(n):
    if n <= 64:
        return range(n)
    step = isqrt(2 * n)
    return chain(range(step), range(step, n, step), range(step + 1, n, step))


def _route(probe, n, hot, trial):
    """0 for direct, 1 for local sharing, otherwise the overlap count."""
    size = len(probe)
    distinct = set(probe)
    need = max(2, size // 8) if size == n else 2
    if trial and 2 * len(distinct) >= size:
        overlap = sum(map(trial.__contains__, distinct))
        if overlap >= need:
            return overlap
    if size - len(distinct) >= need:
        # Repetition confined to the dense prefix may be unrepresentative.
        if size == n:
            return 1
        d = isqrt(2 * n)
        if len(distinct) < len(set(probe[:d])) + size - d:
            return 1
    if hot and sum(map(hot.__contains__, probe)) >= max(2, size // 8):
        return 1
    return 0


class _Projection(dict):
    """Index a diffuse score vector only after evidence of a later use."""

    __slots__ = "post", "limit", "trial", "saved"

    def __init__(self, post, limit):
        self.post, self.limit = post, limit
        self.trial = {}
        self.saved = None

    def __missing__(self, value):
        result = self.trial.get(value)
        if result is None:
            result = self.post(value)
        elif self.saved is not None:
            result = self.saved[1][result]
        self[value] = result
        return result

    def _aligned(self, raw, sample):
        """Verify an overlap before copying any part of an old result."""
        old, result = self.saved
        n = len(old)
        for i, x in zip(_positions(n), sample):
            j = self.trial.get(x)
            if j is not None:
                offset = (j - i) % n
                break
        else:
            return None
        if not offset:
            return None
        cut = n - offset
        left = raw[0] == old[offset] and raw[:cut] == old[offset:]
        right = raw[-1] == old[offset - 1] and raw[cut:] == old[:offset]
        if (cut if left else 0) + (offset if right else 0) < n // 2:
            return None
        head = result[offset:] if left else tuple(map(self.post, raw[:cut]))
        tail = result[:offset] if right else tuple(map(self.post, raw[cut:]))
        return head + tail

    def _save(self, raw, result, sample):
        self.saved = raw, result
        self.trial = dict(zip(sample, _positions(len(raw))))

    def run(self, raw, shared):
        n = len(raw)
        saved = self.saved
        if saved is not None and raw == saved[0]:
            return saved[1]
        if n <= _TINY:
            if not self.limit and not shared and len(set(raw)) == n:
                return tuple(map(self.post, raw))
            result = tuple(map(self.__getitem__, raw))
            if saved is not None and not shared:
                # A tiny interlude need not displace a large pending vector.
                while len(self) + len(saved[0]) > self.limit:
                    self.popitem()
            return result
        sample = _probe(raw)
        route = _route(sample, n, self, self.trial)
        if route >= 2:
            if saved is not None and n == len(saved[0]):
                result = self._aligned(raw, sample)
                if result is not None:
                    self._save(raw, result, sample)
                    return result
            if route < 4:
                route = _route(sample, n, self, ())
            elif saved is not None and 2 * n >= len(saved[0]):
                self.update(zip(*saved))
                self.saved = None
                self.trial.clear()
        if route:
            return tuple(map(self.__getitem__, raw))

        # Keep aligned vectors when they fit. Building the full dictionary
        # here would pay a hash and insertion even on an injective stream.
        result = tuple(map(self.post, raw))
        if shared:
            if self.saved is not None:
                self.saved = None
                self.trial.clear()
            self.trial.update(zip(sample, _probe(result)))
        elif n <= self.limit:
            room = self.limit - len(self)
            if n <= room:
                self._save(raw, result, sample)
            elif room > 0:
                self.saved = None
                self.trial = dict(zip(sample[:room], _probe(result)))
        return result

    def finish(self):
        limit = self.limit
        if self.saved is not None:
            if len(self) + len(self.saved[0]) <= limit:
                return  # trial keys are a subset of the saved raw vector
            self.saved = None
            self.trial.clear()
        if not limit:
            self.clear()
            self.trial.clear()
            return
        if len(self) > 2 * limit:
            newest = tuple(islice(reversed(self.items()), limit))
            self.clear()
            self.update(reversed(newest))
        elif len(self) > limit:
            for x in tuple(islice(self, len(self) - limit)):
                del self[x]
        room = limit - len(self)
        if not room:
            self.trial.clear()
        elif len(self.trial) > room:
            self.trial = dict(islice(self.trial.items(), room))


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if 16 * k < n:
        # Many-to-one stages often put all winners in the highest class.
        top = max(values)
        if values.count(top) >= k:
            pos = -1
            result = []
            for _ in range(k):
                pos = values.index(top, pos + 1)
                result.append(pos)
            return tuple(result)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = ("score", "project", "fields", "k", "limit", "cache",
                 "dependencies", "readers", "trial", "last")

    def __init__(self, score, post, initial, k, capacity):
        self.score, self.k, self.limit = score, k, capacity
        self.project = _Projection(post, capacity)
        self.fields = None if initial is None else initial.copy()
        self.cache = {}
        self.dependencies = {}
        self.readers = defaultdict(set)
        self.trial = {}
        self.last = None

    def _drop(self, keys):
        for key in keys:
            del self.cache[key]
            for name in self.dependencies.pop(key, ()):
                readers = self.readers[name]
                readers.remove(key)
                if not readers:
                    del self.readers[name]

    def _change(self, items, changes):
        stale = set()
        changed = False
        for name, new in changes.items():
            if self.fields[name] != new:
                self.fields[name] = new
                changed = True
                stale.update(self.readers.get(name, ()))
        if not changed:
            return None

        # Revalidate a tracked, unchanged order at the post boundary.
        # Even an equal final value can have a different read set now.
        prior, self.last = self.last, None
        if prior is not None and prior[2] is not None and prior[0] == items:
            _, answer, members = prior
            relevant = tuple(filter(members.__contains__, stale))
            old = tuple(map(self.cache.__getitem__, relevant))
            self._drop(stale)
            if relevant:
                new = self._evaluate(relevant, True)
                self.cache.update(zip(relevant, new))
                self.project.finish()
                if new != old:
                    answer = _reply(tuple(map(self.cache.__getitem__, items)), self.k)
            self.last = items, answer, members
            return answer
        self._drop(stale)
        return None

    def _raw(self, keys, retain):
        score, fields = self.score, self.fields
        if fields is None:
            return tuple(map(score, keys))
        if not retain:
            return tuple(map(score, keys, repeat(fields.__getitem__)))

        seen = {}

        def read(name):
            seen[name] = None
            return fields[name]

        raw = []
        for key in keys:
            raw.append(score(key, read))
            if seen:
                self.dependencies[key] = tuple(seen)
                for name in seen:
                    self.readers[name].add(key)
                seen.clear()
        return tuple(raw)

    def _evaluate(self, keys, retain):
        if len(keys) <= _BLOCK or len(keys) <= self.limit:
            return self.project.run(self._raw(keys, retain), False)
        # Share post results across chunks without keeping every raw integer.
        it = iter(keys)
        pieces = (self.project.run(self._raw(islice(it, _BLOCK), retain), True)
                  for _ in range(0, len(keys), _BLOCK))
        return tuple(chain.from_iterable(pieces))

    def _grouped(self, items):
        unique = dict.fromkeys(items)
        known = self.cache
        fresh = tuple(filterfalse(known.__contains__, unique)) if known else tuple(unique)
        retain = len(unique) <= self.limit
        if retain:
            over = len(known) + len(fresh) - self.limit
            if over > 0:
                outside = filterfalse(unique.__contains__, known)
                self._drop(tuple(islice(outside, over)))
            room = self.limit - len(known) - len(fresh)
            if len(self.trial) > room:
                self.trial = dict(islice(self.trial.items(), room))
        computed = self._evaluate(fresh, retain)
        if retain:
            known.update(zip(fresh, computed))
            table = known
        elif len(items) == len(fresh):
            return computed, None
        else:
            table = dict(zip(fresh, computed))
            if len(unique) > len(fresh):
                table.update(known)
        if len(items) != len(fresh):
            computed = tuple(map(table.__getitem__, items))
        return computed, unique if retain else None

    def apply(self, items, changes):
        if changes:
            repaired = self._change(items, changes)
            if repaired is not None:
                return repaired
        if not items:
            return ()
        if self.last is not None and self.last[0] == items:
            return self.last[1]
        self.last = None
        known = self.cache
        n = len(items)
        if items[0] in known:
            try:
                values = tuple(map(known.__getitem__, items))
            except KeyError:
                pass
            else:
                answer = _reply(values, self.k)
                if n <= self.limit:
                    members = dict.fromkeys(items) if self.fields else None
                    self.last = items, answer, members
                return answer

        sample = _probe(items)
        if n <= _TINY:
            group = self.limit > 0 or len(set(items)) < n
        else:
            group = _route(sample, n, known, self.trial) != 0
        if group:
            values, members = self._grouped(items)
        else:
            # Keep names only, never a guessed dependency or a guessed result.
            values = self._evaluate(items, False)
            members = None
            if n <= self.limit:
                self.trial = dict.fromkeys(sample[:self.limit - len(known)])
        answer = _reply(values, self.k)
        self.project.finish()
        if n <= self.limit and (members is not None or n + len(known) <= self.limit):
            self.last = items, answer, members if self.fields else None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
