"""Online mapping and optional stable ranking with demand-driven post reuse."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice, repeat
from operator import itemgetter


def _gather(keys, mapping):
    if len(keys) == 1:
        return (mapping[keys[0]],)
    return itemgetter(*keys)(mapping)


def _answer(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    # Both selections are stable on increasing positions, even for equal values.
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Post:
    """Keep a vector on low reuse and materialize the dictionary on evidence."""

    def __init__(self, function, capacity):
        self.function = function
        self.capacity = capacity
        self.table = {}
        self.vector = None

    def apply(self, raw):
        post = self.function
        n = len(raw)
        cap = self.capacity
        table = self.table
        if self.vector is not None:
            old, result = self.vector
            if raw == old:
                return result
            self.vector = None
            # At a dense-to-sparse transition avoid charging the first small
            # edit for a full scan or a dictionary over the previous batch.
            if len(old) > 4 * n:
                table = dict(zip(old[-24:], result[-24:]))
            elif raw[0] in old and (n <= 24 or raw[n // 2] in old):
                table = dict(zip(old, result))

        if n <= 24:
            results = []
            for x in raw:
                value = table.get(x)
                if value is None:
                    value = table[x] = post(x)
                results.append(value)
            out = tuple(results)
        else:
            # Adjacent pairs at regular intervals sample both local duplicates
            # and dispersed reuse. The decision affects work only.
            stride = n // 12
            sample = raw[::stride] + raw[1::stride]
            new = len(set(sample).difference(table))
            if 8 * new > 7 * len(sample):
                out = tuple(map(post, raw))
                if n <= cap:
                    self.vector = raw, out
                    self.table = {}
                elif cap:
                    self.table = dict(islice(zip(sample, out[::stride] + out[1::stride]), cap))
                return out

            missing = tuple(set(raw).difference(table))
            table.update(zip(missing, map(post, missing)))
            out = _gather(raw, table)

        if not cap:
            self.table = {}
        elif len(table) > cap:
            self.table = dict(islice(reversed(table.items()), cap))
        else:
            self.table = table
        return out


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = _Post(post, capacity)
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.memo = {}
        self.readers = None
        self.previous = None
        self.reply = None

    def _evaluate(self, keys):
        score = self.score
        values = self.fields
        listeners = self.readers
        if values is None:
            raw = tuple(map(score, keys))
        elif listeners is None:
            raw = tuple(map(score, keys, repeat(values.__getitem__)))
        else:
            def read(field):
                listeners[field].add(key)
                return values[field]

            measured = []
            for key in keys:
                measured.append(score(key, read))
            raw = tuple(measured)
        return self.post.apply(raw)

    def _replace(self, items, distinct, track):
        """A new working set. Avoid a gather on an all-distinct rewrite."""
        self.readers = defaultdict(set) if track else None
        aligned = len(distinct) == len(items)
        keys = items if aligned else tuple(distinct)
        outputs = self._evaluate(keys)
        if aligned:
            pairs = zip(keys, outputs)
            self.memo = (dict(pairs) if len(keys) <= self.capacity
                         else dict(islice(pairs, self.capacity)))
            return outputs
        memo = dict(zip(keys, outputs))
        result = _gather(items, memo)
        if len(memo) > self.capacity:
            memo = dict(islice(memo.items(), self.capacity))
        self.memo = memo
        return result

    def _detach(self, retired):
        if retired and self.readers:
            for users in self.readers.values():
                users.difference_update(retired)

    def _refresh(self, items, dirty):
        """Same ordered input with a nonempty set of invalidated readers."""
        self._detach(dirty)
        keys = tuple(dirty)
        after = self._evaluate(keys)
        memo = self.memo
        before = _gather(keys, memo)
        if before == after:
            return self.reply
        if self.k:
            cutoff = memo[items[self.reply[-1]]]
            if max(before) < cutoff and max(after) < cutoff:
                memo.update(zip(keys, after))
                return self.reply
        memo.update(zip(keys, after))
        return _answer(_gather(items, memo), self.k)

    def apply(self, items, changes):
        same = items == self.previous
        if same and not changes:
            return self.reply
        changed = False
        dirty = None
        for field, value in changes.items():
            if value != self.fields[field]:
                self.fields[field] = value
                changed = True
                if self.readers is not None:
                    if dirty is None:
                        dirty = set()
                    dirty.update(self.readers.get(field, ()))

        if not items:
            self.memo = {}
            self.readers = self.previous = self.reply = None
            return ()

        if same:
            if not changed:
                return self.reply
            if self.readers is not None:
                if dirty:
                    self.reply = self._refresh(items, dirty)
                return self.reply

        live = set(items)
        memo = self.memo
        fresh = live.difference(memo) if memo else live
        overlap = len(live) - len(fresh)
        capacity = self.capacity

        # While traffic turns over, a field edit invalidates all untraced
        # sources. Promote to exact read tracking when enough keys recur.
        untracked_edit = changed and self.readers is None
        if untracked_edit or overlap * 8 < len(live):
            track = (untracked_edit and 2 * overlap >= len(live)
                     and len(live) <= capacity)
            outputs = self._replace(items, live, track)
        else:
            removed = set(memo).difference(live) if len(memo) > overlap else set()
            for key in removed:
                del memo[key]
            if dirty:
                fresh.update(dirty.intersection(live))
                removed.update(dirty)
            if len(live) > capacity:
                self.readers = None
            self._detach(removed)
            if fresh:
                keys = tuple(fresh)
                memo.update(zip(keys, self._evaluate(keys)))
            outputs = _gather(items, memo)
            if len(memo) > capacity:
                self.memo = dict(islice(memo.items(), capacity))

        answer = _answer(outputs, self.k)
        if len(items) <= capacity:
            self.previous = items
            self.reply = answer
        else:
            self.previous = self.reply = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
