"""Bounded source and projection caches for a pure batch calculation."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice
from operator import itemgetter


class _Admission:
    """Keep early admissions until a sample identifies unused residents."""

    __slots__ = ("limit", "pressure", "cold", "remaining", "frames", "tail")

    def __init__(self, limit, tail=False):
        self.limit = limit
        self.pressure = 0
        self.cold = None
        self.tail = tail

    def finish(self, table, traffic, keys=None):
        # Temporary entries follow every resident in dict insertion order.
        cap = self.limit
        excess = len(table) - cap
        if excess > 0:
            if self.tail:
                # On the first projection overflow favor the end of the
                # scan. Source retention already covers the beginning.
                keep = dict(islice(reversed(table.items()), cap))
                table.clear()
                table.update(keep)
                self.tail = False
            elif excess > cap:
                keep = dict(islice(table.items(), cap))
                table.clear()
                table.update(keep)
            else:
                pop = table.popitem
                for _ in range(excess):
                    pop()

        cold = self.cold
        if cold is not None:
            if keys is not None:
                cold.difference_update(keys)
            # For projections we remove observed values as they arrive.
            if not cold:
                self.cold = None
            elif traffic:
                self.remaining = max(0, self.remaining - traffic)
                self.frames -= 1
                if not self.remaining and self.frames <= 0:
                    self.cold = None
                    return cold
        elif excess > 0:
            self.pressure += excess
            if self.pressure >= cap:
                self.cold = set(table)
                self.remaining = 2 * cap
                self.frames = 2
                self.pressure = 0
        return None


class _Stream(dict):
    """The dict itself maps a source key to its final value."""

    __slots__ = ("_score", "_post", "_fields", "_readers", "_active",
                 "_k", "_cap", "_src", "_raw", "_projected",
                 "_recent", "_other", "_floor")

    def __init__(self, score, post, initial, k, capacity):
        super().__init__()
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._readers = defaultdict(set)
        self._active = None
        self._k = k
        self._cap = capacity
        self._src = _Admission(capacity)
        self._raw = _Admission(capacity, tail=True)
        self._projected = {}
        self._recent = self._other = self._floor = None

    def _read(self, field):
        self._readers[field].add(self._active)
        return self._fields[field]

    def __missing__(self, key):
        if self._fields is None:
            raw = self._score(key)
        elif len(self) < self._cap:
            self._active = key
            raw = self._score(key, self._read)
        else:
            # No dependency log for a temporary entry.
            raw = self._score(key, self._fields.__getitem__)

        cold = self._raw.cold
        if cold is not None:
            cold.discard(raw)
        final = self._projected.get(raw)
        if final is None:
            final = self._projected[raw] = self._post(raw)
        self[key] = final
        return final

    def _forget(self, stale):
        self._recent = self._other = None
        if len(stale) == len(self):
            self.clear()
            self._readers.clear()
        else:
            for key in stale:
                del self[key]
            for readers in self._readers.values():
                readers.difference_update(stale)
        if self._src.cold is not None:
            self._src.cold.difference_update(stale)

    def _change(self, changes):
        stale = set()
        fields = self._fields
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                stale.update(self._readers.get(name, ()))
        if stale:
            self._forget(stale)

    def _rank(self, values):
        k = self._k
        if k == 1:
            return (values.index(max(values)),)
        get = values.__getitem__
        n = len(values)
        if n <= max(128, 8 * k):
            return tuple(sorted(range(n), key=get, reverse=True)[:k])

        # A past cutoff is a hint. Certify it against this entire frame.
        floor = self._floor
        if floor is not None:
            order = [i for i, v in enumerate(values) if v >= floor]
        if floor is None or len(order) < k:
            order = nlargest(2 * k, range(n), key=get)
        else:
            order.sort(key=get, reverse=True)
        if self._cap:
            self._floor = values[order[min(2 * k, len(order)) - 1]]
        return tuple(order[:k])

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        n = len(items)
        if not n:
            return ()

        recent = self._recent
        other = self._other
        if recent is not None and items == recent[0]:
            answer = recent[1]
        elif other is not None and items == other[0]:
            self._recent, self._other = other, recent
            answer = other[1]
        else:
            before = len(self)
            # One C-level gather. Dict hits need no Python callback.
            values = itemgetter(*items)(self) if n > 1 else (self[items[0]],)
            self._active = None
            answer = values if self._k is None else self._rank(values)
            if not self._cap:
                self.clear()
                self._projected.clear()
                return answer

            raw_traffic = len(self) - before
            if raw_traffic:
                stale = self._raw.finish(self._projected, raw_traffic)
                if stale:
                    for raw in stale:
                        del self._projected[raw]

            if n <= self._cap and len(self) <= self._cap:
                self._other = (recent if recent is not None and
                               len(recent[0]) + n <= self._cap else None)
                self._recent = (items, answer)

        # Ordered replays count as observations during a source sample.
        if len(self) > self._cap or self._src.cold is not None:
            stale = self._src.finish(self, n, items)
            if stale:
                self._forget(stale)
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
