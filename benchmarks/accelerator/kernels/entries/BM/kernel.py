"""Online mapping and stable ranking with grouped dependency invalidation."""

from heapq import nlargest
from itertools import islice
from operator import itemgetter


class _Memo(dict):
    """Keep a resident prefix in insertion order, then a frame-local spill."""

    __slots__ = ("idle", "pressure")

    def __init__(self):
        self.idle = None
        self.pressure = 0

    def expired(self, requests):
        # One skipped scan does not remove a resident. A second absence does.
        cold = self.idle
        self.idle = None
        if cold:
            cold.difference_update(requests)
        return cold

    def trim(self, limit, requests):
        spill = len(self) - limit
        if spill <= 0:
            return
        if spill <= limit:
            for _ in range(spill):
                self.popitem()
        else:
            # Release an unusually large transient hash table as well.
            keep = dict(islice(self.items(), limit))
            self.clear()
            self.update(keep)
        self.pressure += spill
        if 4 * self.pressure >= limit:
            cold = set(self)
            cold.difference_update(requests)
            self.idle = cold or None
            self.pressure = 0


class _Post(_Memo):
    __slots__ = ("compute",)

    def __init__(self, post):
        super().__init__()
        self.compute = post

    def __missing__(self, raw):
        value = self.compute(raw)
        self[raw] = value
        return value


class _Values(_Memo):
    __slots__ = ("score", "post", "raw", "limit", "fields", "seen", "read",
                 "groups", "watch")

    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self.score = score
        self.post = _Post(post)
        self.raw = []
        self.limit = capacity
        self.fields = None if initial is None else initial.copy()
        self.groups = {}
        self.watch = {}
        if initial is not None:
            seen = self.seen = set()
            fields = self.fields

            def read(name):
                seen.add(name)
                return fields[name]

            self.read = read

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif len(self) >= self.limit:
            # Spill entries die before any changes, so they need no watch.
            raw = self.score(key, self.fields.__getitem__)
        else:
            raw = self.score(key, self.read)
            signature = frozenset(self.seen)
            self.seen.clear()
            members = self.groups.get(signature)
            if members is None:
                members = self.groups[signature] = set()
                for name in signature:
                    self.watch.setdefault(name, set()).add(signature)
            members.add(key)

        if self.limit:
            self.raw.append(raw)
        value = self.post[raw]
        self[key] = value
        return value

    def _detach(self, signature):
        for name in signature:
            row = self.watch[name]
            row.remove(signature)
            if not row:
                del self.watch[name]
        return self.groups.pop(signature)

    def change(self, changes):
        fields = self.fields
        if not self.watch:
            fields.update(changes)
            return False
        invalid = set()
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                invalid.update(self.watch.get(name, ()))
        if not invalid:
            return False
        if len(invalid) == len(self.groups):
            self.clear()
            self.groups.clear()
            self.watch.clear()
            self.idle = None
        else:
            for signature in invalid:
                members = self._detach(signature)
                if self.idle:
                    self.idle.difference_update(members)
                for key in members:
                    del self[key]
        return True

    def gather(self, items):
        if self.idle:
            expired = self.expired(items)
            if expired:
                for key in expired:
                    del self[key]
                empty = []
                for signature, members in self.groups.items():
                    if len(expired) > len(members):
                        members.difference_update(members & expired)
                    else:
                        members.difference_update(expired)
                    if not members:
                        empty.append(signature)
                for signature in empty:
                    self._detach(signature)

        # No Python-level recency writes or validation on individual hits.
        if len(items) == 1:
            values = (self[items[0]],)
        else:
            values = itemgetter(*items)(self)
        resident = len(self) <= self.limit
        if not self.limit:
            self.clear()
            self.post.clear()
        elif self.raw:
            self.trim(self.limit, items)
            if self.post.idle:
                for raw in self.post.expired(self.raw):
                    del self.post[raw]
            self.post.trim(self.limit, self.raw)
            self.raw.clear()
        return values, resident


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = ("_data", "_k", "_order", "_values", "_answer")

    def __init__(self, score, post, initial, k, capacity):
        self._data = _Values(score, post, initial, capacity)
        self._k = k
        self._order = self._values = self._answer = None

    def apply(self, items, changes):
        data = self._data
        if changes and data.change(changes):
            self._order = None
        if not items:
            return ()
        if items == self._order:
            return self._answer

        values, resident = data.gather(items)
        if self._k is None:
            answer = values
        elif values == self._values:
            answer = self._answer
        else:
            answer = _rank(values, self._k)

        if resident and len(items) <= data.limit:
            self._order = items
            self._values = values if self._k is not None else None
            self._answer = answer
        else:
            self._order = self._values = self._answer = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
