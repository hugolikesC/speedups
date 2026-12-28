"""Online map and rank with deferred indexing and bulk dictionary gathers."""

from heapq import nlargest
from itertools import repeat
from operator import itemgetter


class _Reads(dict):
    """One snapshot of the fields actually read by the current cache."""

    __slots__ = ("fields",)

    def __missing__(self, name):
        value = self.fields[name]
        self[name] = value
        return value


class _Results(dict):
    """A hit returns the final value. Only a missing key invokes Python code."""

    __slots__ = ("score", "post", "read")

    def __missing__(self, key):
        read = self.read
        raw = self.score(key) if read is None else self.score(key, read)
        answer = self.post(raw)
        self[key] = answer
        return answer


def _pipeline(keys, score, post, read):
    raw = map(score, keys) if read is None else map(score, keys, repeat(read))
    return map(post, raw)


def _gather(items, table):
    if len(items) == 1:
        return (table[items[0]],)
    return itemgetter(*items)(table)


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n > 16 * k:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def _overlap(items, previous):
    # Hints affect only whether to build/use an index. No answer is inferred.
    n = len(items)
    if n < 8:
        return items[0] in previous or items[-1] in previous
    a = items[n // 4] in previous
    b = items[n // 2] in previous
    return a if a == b else items[3 * n // 4] in previous


def _repeated(items):
    return len(items) >= 48 and len(set(items[:32])) <= 20


def _invalid(seen, changes):
    # The private fields already contain all replacements. Check whichever
    # side is smaller. get() never records an unobserved field as a read.
    if len(changes) >= len(seen):
        return not seen.items() <= seen.fields.items()
    for name, value in changes.items():
        if seen.get(name, value) != value:
            return True
    return False


class _Direct:
    """No retained keys or field logs when the capacity is zero."""

    __slots__ = ("score", "post", "k", "fields", "read")

    def __init__(self, score, post, initial, k):
        self.score, self.post, self.k = score, post, k
        self.fields = None if initial is None else initial.copy()
        self.read = None if initial is None else self.fields.__getitem__

    def apply(self, items, changes):
        if changes:
            self.fields.update(changes)
        if _repeated(items):
            keys = dict.fromkeys(items)
            table = dict(zip(keys, _pipeline(keys, self.score, self.post, self.read)))
            values = _gather(items, table)
        else:
            values = tuple(_pipeline(items, self.score, self.post, self.read))
        return _reply(values, self.k)


class _Stream:
    __slots__ = ("capacity", "k", "table", "seen", "items", "values", "answer")

    def __init__(self, score, post, initial, k, capacity):
        self.capacity, self.k = capacity, k
        self.items = self.values = self.answer = None
        self.table = table = _Results()
        table.score, table.post = score, post
        if initial is None:
            self.seen = table.read = None
        else:
            self.seen = _Reads()
            self.seen.fields = initial.copy()
            table.read = self.seen.__getitem__

    def apply(self, items, changes):
        table = self.table
        seen = self.seen
        if changes:
            seen.fields.update(changes)
            if seen and _invalid(seen, changes):
                seen.clear()
                table.clear()
                self.items = None
                # The old ranking can still be compared by final values.
                if self.k is None:
                    self.values = self.answer = None

        if not items:
            return ()
        if items == self.items:
            return self.answer

        # A cold ordered frame needs no index until a later frame can use it.
        previous = table or self.items
        if previous and _overlap(items, previous):
            if not table:
                table.update(zip(self.items, self.values))
            values = _gather(items, table)
        else:
            table.clear()
            if seen:
                seen.clear()
            if _repeated(items):
                keys = dict.fromkeys(items)
                table.update(zip(keys, _pipeline(keys, table.score, table.post, table.read)))
                values = _gather(items, table)
            else:
                values = tuple(_pipeline(items, table.score, table.post, table.read))

        if self.k is not None and values == self.values:
            reply = self.answer
        else:
            reply = _reply(values, self.k)

        if len(table) > self.capacity:
            table.clear()
        if len(items) <= self.capacity:
            self.items, self.values, self.answer = items, values, reply
        else:
            self.items = self.values = self.answer = None
            if not table and seen:
                seen.clear()
        return reply


def make(score, post, initial, k, capacity):
    if capacity == 0:
        return _Direct(score, post, initial, k)
    return _Stream(score, post, initial, k, capacity)
