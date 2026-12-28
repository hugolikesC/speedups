"""An online map or top-k with reversible read subscriptions."""

from heapq import nlargest
from itertools import islice


class _Post(dict):
    __slots__ = ("transform",)

    def __missing__(self, raw):
        answer = self.transform(raw)
        self[raw] = answer
        return answer


class _Fields:
    __slots__ = ("data", "index", "heads", "current", "last")

    def __init__(self, initial):
        self.data = initial.copy()
        self.index = {}
        self.heads = {}
        self.current = self.last = None

    def read(self, name):
        record = self.index.get(name)
        if record is None:
            # Share the name even if the callback constructs it at each read.
            record = self.index[name] = (name, {})
        tag, links = record
        key = self.current
        if key not in links:
            # The reverse edge itself stores the link to the previous field.
            links[key] = self.last
            self.last = tag
        return self.data[name]

    def replace(self, changes):
        dirty = None
        for name, value in changes.items():
            if self.data[name] != value:
                self.data[name] = value
                field = self.index.get(name)
                if field and field[1]:
                    if dirty is None:
                        dirty = set(field[1])
                    else:
                        dirty.update(field[1])
        return dirty

    def unlink(self, key):
        name = self.heads.pop(key, None)
        while name is not None:
            name = self.index[name][1].pop(key)


class _Values(dict):
    """A direct gather table of final integers, filled on first demand."""

    __slots__ = ("score", "after", "capacity", "fields", "read", "bare")

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.after = _Post()
        self.after.transform = post
        self.capacity = capacity
        self.fields = None if initial is None else _Fields(initial)
        if self.fields is not None:
            self.read = self.fields.read
            self.bare = self.fields.data.__getitem__

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        elif len(self) >= self.capacity:
            # Frame-local spill. No reverse edge can outlive this value.
            raw = self.score(key, self.bare)
        else:
            fields.current = key
            fields.last = None
            raw = self.score(key, self.read)
            if fields.last is not None:
                fields.heads[key] = fields.last
            fields.current = fields.last = None
        answer = self.after[raw]
        self[key] = answer
        return answer


def _trim(cache, limit, recent=False):
    if not limit:
        cache.clear()
    elif recent:
        # Post inputs have no subscriptions. On overflow retain a recent
        # half-window so one additional input need not trigger another copy.
        start = len(cache) - (limit + 1) // 2
        keep = dict(islice(cache.items(), start, None))
        cache.clear()
        cache.update(keep)
    elif len(cache) <= 2 * limit:
        # Only the earliest source entries can own subscriptions.
        while len(cache) > limit:
            cache.popitem()
    else:
        keep = dict(islice(cache.items(), limit))
        cache.clear()
        cache.update(keep)


def _rank(values, k):
    positions = range(len(values))
    if k == 1:
        return (values.index(max(values)),)
    if k * 12 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = ("cache", "k", "items", "reply", "cut")

    def __init__(self, score, post, initial, k, capacity):
        self.cache = _Values(score, post, initial, capacity)
        self.k = k
        self.items = self.reply = self.cut = None

    def apply(self, items, changes):
        cache = self.cache
        fields = cache.fields
        k = self.k
        dirty = fields.replace(changes) if changes else None

        if items == self.items:
            if not dirty:
                return self.reply

            # All residents are active when the previous order was saved.
            # 0 keeps the answer, 1 reorders only winners, 2 gathers afresh.
            action = 0
            for key in dirty:
                fields.unlink(key)
                old = cache.pop(key)
                new = cache[key]
                if old == new or action == 2:
                    continue
                if k is None:
                    action = 2
                elif old > self.cut and new > self.cut:
                    action = 1
                elif old >= self.cut or new >= self.cut:
                    # A tie entirely beyond the cutoff position cannot
                    # displace a winner. Bound this extra scan to one key.
                    if (old <= self.cut and new <= self.cut and len(dirty) == 1
                            and items.index(key) > self.reply[-1]):
                        continue
                    action = 2
            if len(cache.after) > cache.capacity:
                _trim(cache.after, cache.capacity, recent=True)
            if not action:
                return self.reply
            if action == 1:
                # Prior winners need an explicit position tie break now.
                self.reply = tuple(sorted(self.reply, key=lambda i: (-cache[items[i]], i)))
                return self.reply
        elif cache and (fields is not None or len(cache) + len(items) > cache.capacity):
            # Release missing keys and invalidate edited ones. A surviving
            # observation depends on the key and its reads, never its position.
            discard = cache.keys() - items
            if dirty:
                discard.update(dirty)
            for key in discard:
                if fields is not None:
                    fields.unlink(key)
                del cache[key]

        values = tuple(map(cache.__getitem__, items))
        reply = values if k is None else _rank(values, k)
        cap = cache.capacity
        if cap and len(items) <= cap:
            self.items = items
            self.reply = reply
            if k is not None:
                self.cut = values[reply[-1]]
        else:
            self.items = self.reply = self.cut = None
        if len(cache) > cap:
            _trim(cache, cap)
        if len(cache.after) > cap:
            _trim(cache.after, cap, recent=True)
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
