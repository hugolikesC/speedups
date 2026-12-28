"""Two-stage stream evaluation with sampled post sharing and sparse tie ranking."""

from collections import defaultdict
from itertools import islice


def _tie_order(n, k, base, exceptions):
    """Merge the exceptional positions with the ordered complement."""
    if not exceptions:
        return tuple(range(k))
    holes = sorted(exceptions)
    high = [i for i in holes if exceptions[i] > base]
    high.sort(key=exceptions.__getitem__, reverse=True)
    if len(high) >= k:
        return tuple(high[:k])
    cursor = 0
    for end in holes:
        if cursor < end:
            high.extend(range(cursor, min(end, cursor + k - len(high))))
            if len(high) == k:
                return tuple(high)
        cursor = end + 1
    high.extend(range(cursor, min(n, cursor + k - len(high))))
    if len(high) < k:
        low = [i for i in holes if exceptions[i] < base]
        low.sort(key=exceptions.__getitem__, reverse=True)
        high.extend(low[:k - len(high)])
    return tuple(high)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._state = None if initial is None else initial.copy()
        self._k = k
        self._cap = capacity
        self._values = {}
        self._deps = {}
        self._users = defaultdict(set)
        self._posts = {}
        self._items = self._keys = self._reply = None
        self._sparse = None
        self._indexed = False

    def _remember(self, entries, sample=()):
        cap = self._cap
        if not cap:
            return
        if len(self._posts) + len(entries) <= cap:
            self._posts.update(entries)
        elif len(entries) <= cap:
            self._posts = entries
        elif sample:
            common = max(sample, key=sample.count)
            keep = {common: entries[common]}
            for x, y in entries.items():
                if len(keep) == cap:
                    break
                keep[x] = y
            self._posts = keep
        else:
            self._posts = dict(islice(entries.items(), cap))

    def _finish(self, raw):
        # On a mostly unique batch, avoid a hash table of all raw scores.
        # Keep just a pilot for detecting future cross-batch reuse.
        post, previous = self._post, self._posts
        size = len(raw)
        if size == 1:
            x = raw[0]
            value = previous.get(x)
            if value is None:
                value = post(x)
                if self._cap:
                    self._remember({x: value})
            return (value,)
        sample = raw
        if size >= 32:
            stride = (size + 15) // 16
            sample = raw[::stride]
            distinct = set(sample)
            if len(distinct) == 1 and raw.count(raw[0]) == size:
                x = raw[0]
                y = previous.get(x)
                if y is None:
                    y = post(x)
                    self._remember({x: y})
                return (y,) * size
            if len(sample) - len(distinct) + sum(x in previous for x in distinct) < 2:
                result = tuple(map(post, raw))
                if self._cap:
                    self._remember(dict(zip(sample, result[::stride])))
                return result

        mapped = dict.fromkeys(raw)
        for x in mapped:
            y = previous.get(x)
            mapped[x] = post(x) if y is None else y
        self._remember(mapped, sample if len(mapped) < size else ())
        if len(mapped) == size:
            return tuple(mapped.values())
        return tuple(map(mapped.__getitem__, raw))

    def _invalidate(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self._state[name] != value:
                self._state[name] = value
                dirty.update(self._users.get(name, ()))
        old = {}
        for key in dirty:
            old[key] = self._values.pop(key)
            for name in self._deps.pop(key):
                self._users[name].remove(key)
        return old

    def _evaluate(self, missing, keep):
        score, state = self._score, self._state
        if state is None:
            return tuple(map(score, missing))
        direct = state.__getitem__
        if not self._cap:
            return tuple(score(x, direct) for x in missing)

        def read(name):
            seen.add(name)
            return state[name]

        raw = []
        for key in missing:
            if keep is not None and key not in keep:
                raw.append(score(key, direct))
                continue
            seen = set()
            raw.append(score(key, read))
            self._deps[key] = seen
            if keep is None:
                for name in seen:
                    self._users[name].add(key)
        return tuple(raw)

    def _fill(self, keys, missing, ordered):
        # All-new distinct keys already give ordered outputs. On overflow
        # cache only the first capacity distinct keys in the current frame.
        if not missing:
            return self._values, None
        cap = self._cap
        values = self._values if cap else {}
        keep = None
        if cap and len(values) + len(missing) > cap:
            keep = dict.fromkeys(islice(keys, cap))
        result = self._finish(self._evaluate(missing, keep))
        if ordered and keep is not None:
            self._values = values = dict(zip(keep, result))
        elif cap or not ordered:
            values.update(zip(missing, result))
            if keep is not None:
                self._values = {x: values[x] for x in keep}
        if keep is not None and self._state is not None:
            self._deps = {x: self._deps[x] for x in keep}
            self._users = defaultdict(set)
            for x, names in self._deps.items():
                for name in names:
                    self._users[name].add(x)
        return values, result if ordered else None

    def _rank(self, values, retain):
        k, n = self._k, len(values)
        self._sparse = None
        if k == 1:
            return (values.index(max(values)),)
        if n >= 32:
            # The sample proposes a common value. An exact count decides.
            a, b, c = values[n // 4], values[n // 2], values[3 * n // 4]
            base = a if a == b or a == c else b
            if a == b or a == c or b == c:
                count = values.count(base)
                if n - count <= n // 8:
                    rest = {} if count == n else {
                        i: v for i, v in enumerate(values) if v != base}
                    if retain:
                        self._sparse = (base, rest)
                    return _tie_order(n, k, base, rest)
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    def _patch(self, changed, values):
        # Index occurrences only if the same sparse ranking needs editing.
        groups = self._keys
        if not self._indexed:
            for i, key in enumerate(self._items):
                if groups[key] is None:
                    groups[key] = []
                groups[key].append(i)
            self._indexed = True
        base, exceptions = self._sparse
        for key in changed:
            value = values[key]
            if value == base:
                for i in groups[key]:
                    exceptions.pop(i, None)
            else:
                for i in groups[key]:
                    exceptions[i] = value
        n = len(self._items)
        if len(exceptions) <= n // 8:
            return _tie_order(n, self._k, base, exceptions)
        return None

    def apply(self, items, changes):
        old = self._invalidate(changes) if changes else {}
        same = self._items == items
        if same:
            if not old:
                return self._reply
            keys = self._keys
            missing = tuple(x for x in old if x in keys)
            if not missing:
                return self._reply
        else:
            keys = dict.fromkeys(items)
            previous = self._values
            missing = tuple(x for x in keys if x not in previous) if previous else keys
            self._items = self._keys = self._reply = self._sparse = None
            self._indexed = False

        values, ordered = self._fill(keys, missing, not same and len(missing) == len(items))
        if same:
            changed = [x for x in missing if old[x] != values[x]]
            if not changed:
                return self._reply
            if self._sparse is not None and len(changed) <= len(items) // 8:
                updated = self._patch(changed, values)
                if updated is not None:
                    self._reply = updated
                    return updated

        retain = 0 < len(items) <= self._cap
        if ordered is None:
            ordered = tuple(map(values.__getitem__, items))
        reply = ordered if self._k is None else self._rank(ordered, retain)
        if retain:
            self._items, self._keys, self._reply = items, keys, reply
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
