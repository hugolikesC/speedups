"""Online composition with second-touch admission and shared read sets."""

from functools import cache
from heapq import nlargest
from itertools import islice


_REFRESH = object()


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    ids = range(len(values))
    if k * 10 < len(values):
        return tuple(nlargest(k, ids, key=values.__getitem__))
    return tuple(sorted(ids, key=values.__getitem__, reverse=True)[:k])


class _Frame:
    """Without persistent storage, share only inside the current call."""

    def __init__(self, score, post, initial, k):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k

    def apply(self, items, changes):
        score = self.score
        finish = cache(self.post)
        if self.fields is None:
            run = cache(lambda x: finish(score(x)))
        else:
            self.fields.update(changes)
            read = self.fields.__getitem__
            run = cache(lambda x: finish(score(x, read)))
        return _reply(tuple(map(run, items)), self.k)


def _newest(mapping, count):
    """Copy the most recent insertions, preserving insertion order."""
    keys = list(islice(reversed(mapping), count))
    return {x: mapping[x] for x in reversed(keys)}


class _Bank(dict):
    """Second uses promote an entry to the direct lookup table."""

    __slots__ = ("once", "load")

    def __init__(self, load):
        self.once = {}
        self.load = load

    def __missing__(self, key):
        result = self.once.pop(key, None)
        if result is None:
            result = self.load(key)
            self.once[key] = result
        else:
            if result is _REFRESH:
                result = self.load(key)
            self[key] = result
        return result

    def trim(self, limit):
        if len(self) + len(self.once) <= limit:
            return False
        # Leave slack for new keys. Reserve a probationary share under
        # pressure, but use it for promotions when probation is short.
        target = limit - limit // 8
        reserve = min(len(self.once), max(1, target // 4))
        promoted = _newest(self, min(len(self), target - reserve))
        self.once = _newest(self.once, min(len(self.once), target - len(promoted)))
        self.clear()
        self.update(promoted)
        return True


class _Watch:
    """Collect one read mask per miss. Equal masks own one set of keys."""

    __slots__ = ("fields", "groups", "mask", "score", "finish")

    def __init__(self, initial, score, finish):
        self.fields = {name: (i, value) for i, (name, value) in enumerate(initial.items())}
        self.groups = {}
        self.mask = 0
        self.score = score
        self.finish = finish

    def read(self, name):
        i, value = self.fields[name]
        self.mask |= 1 << i
        return value

    def __call__(self, key):
        self.mask = 0
        raw = self.score(key, self.read)
        if self.mask:
            owners = self.groups.get(self.mask)
            if owners is None:
                self.groups[self.mask] = {key}
            else:
                owners.add(key)
        return self.finish[raw]

    def update(self, changes, bank):
        dirty = 0
        for name, value in changes.items():
            i, old = self.fields[name]
            if value != old:
                self.fields[name] = (i, value)
                dirty |= 1 << i
        if not dirty:
            return False
        invalidated = False
        for mask in tuple(self.groups):
            if mask & dirty:
                invalidated = True
                for key in self.groups.pop(mask):
                    if bank.pop(key, None) is None:
                        bank.once.pop(key, None)
                    else:
                        # Drop the result but remember the previous promotion.
                        # The next use must refresh from the current fields.
                        bank.once[key] = _REFRESH
        return invalidated

    def prune(self, bank):
        if self.groups:
            live = set(bank)
            live.update(bank.once)
            self.groups = {mask: kept for mask, owners in self.groups.items()
                           if (kept := owners & live)}


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.k = k
        self.capacity = capacity
        self.finish = finish = _Bank(post)
        if initial is None:
            self.watch = None
            self.values = _Bank(lambda x: finish[score(x)])
        else:
            self.watch = _Watch(initial, score, finish)
            self.values = _Bank(self.watch)
        self.last_items = self.last_values = self.answer = None

    def apply(self, items, changes):
        bank = self.values
        watch = self.watch
        if changes and watch is not None and watch.update(changes, bank):
            self.last_items = None
        if items == self.last_items:
            return self.answer

        # A hit gives the final value, bypassing both callbacks. Post
        # inputs are independent of field invalidation and may be shared.
        before = len(bank) + len(bank.once)
        values = tuple(map(bank.__getitem__, items))
        size = len(bank) + len(bank.once)
        limit = self.capacity
        if size > limit:
            bank.trim(limit)
            if watch is not None:
                watch.prune(bank)
            self.last_items = None
        self.finish.trim(limit)

        # Even a new read set or order can yield the same final vector.
        # Equality here certifies the same positional ranking, ties included.
        if self.k is not None and values == self.last_values:
            answer = self.answer
        else:
            answer = _reply(values, self.k)

        if len(items) <= limit:
            # A first touch must still see its second lookup for promotion.
            # No new entries implies all used keys have been promoted.
            self.last_items = items if size == before else None
            self.last_values = values if self.k is not None else None
            self.answer = answer
        return answer


def make(score, post, initial, k, capacity):
    if not capacity:
        return _Frame(score, post, initial, k)
    return _Stream(score, post, initial, k, capacity)
