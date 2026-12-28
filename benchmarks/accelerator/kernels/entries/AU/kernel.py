"""Online maps and stable position ranks with demand-driven field tracking."""

from itertools import islice, repeat
from operator import itemgetter


def _gather(items, memo):
    if len(items) > 1:
        return itemgetter(*items)(memo)
    if items:
        return (memo[items[0]],)
    return ()


def _direct(items, score, post, fields):
    if fields is None:
        raw = map(score, items)
    else:
        raw = map(score, items, repeat(fields.__getitem__))
    return tuple(map(post, raw))


def _select(values, count):
    if count == 1:
        return (max(range(len(values)), key=values.__getitem__),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:count])


def _recorder(fields):
    # Repeated reads never extend the trace. One scratch dictionary suffices.
    touched = {}

    def read(field_name):
        touched[field_name] = None
        return fields[field_name]

    return read, touched


class _Table(dict):
    """Only clean final answers live in the dictionary between calls."""

    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self.score = score
        self.post = post
        self.capacity = capacity
        self.fields = None if initial is None else initial.copy()
        self.read, self.touched = _recorder(self.fields)
        self.posts = {}
        self.paths = {}
        self.listeners = {}
        self.budget = 0

    def edits(self, changes):
        fields, listeners = self.fields, self.listeners
        affected = set()
        for field, value in changes.items():
            if fields[field] != value:
                fields[field] = value
                group = listeners.get(field)
                if group:
                    affected.update(group)
        return affected

    def mask(self, keys):
        # A masked key still has a trace but can't return its old score.
        for key in keys:
            self.pop(key, None)

    def _remove(self, keys):
        for key in keys:
            self.pop(key, None)
            for field in self.paths.pop(key, ()):
                self.listeners[field].remove(key)

    def fill(self, keys, compare=False):
        # Reuse reverse edges on path equality, even after a long absence.
        score, post, posts = self.score, self.post, self.posts
        watched = self.fields is not None
        read, touched = self.read, self.touched
        paths, listeners = self.paths, self.listeners
        delta = {}
        for key in keys:
            if watched:
                raw = score(key, read)
                previous = paths.get(key)
                path = tuple(touched)
                if path != previous:
                    if previous:
                        for field in previous:
                            if field not in touched:
                                listeners[field].remove(key)
                    for field in path:
                        group = listeners.get(field)
                        if group is None:
                            group = listeners[field] = set()
                        group.add(key)
                    paths[key] = path
                touched.clear()
            else:
                raw = score(key)

            value = posts.get(raw)
            if value is None:
                value = post(raw)
                if len(posts) >= self.capacity:
                    posts.clear()
                posts[raw] = value
            if compare:
                old = self[key]
                if old != value:
                    delta[key] = old
            self[key] = value
        return delta

    def __missing__(self, key):
        # Hot reorders use a single C-level gather. Limit individual repairs
        # before switching to a batched fill for a cold frame.
        if not self.budget:
            raise KeyError(key)
        resident = self if self.fields is None else self.paths
        if len(resident) >= self.capacity and key not in resident:
            raise KeyError(key)
        self.budget -= 1
        self.fill((key,))
        return self[key]

    def gather(self, items):
        if self:
            self.budget = 8
            try:
                return _gather(items, self)
            except KeyError:
                pass
            finally:
                self.budget = 0

        needed = set(items)
        missing = needed.difference(self)
        resident = self if self.fields is None else self.paths
        if len(resident) + len(missing) > self.capacity:
            fresh = missing.difference(resident)
            if len(resident) + len(fresh) > self.capacity:
                self._remove(resident.keys() - needed)
            if len(needed) > self.capacity:
                # Admit as many new keys as fit. Overflow has no trace.
                room = self.capacity - len(resident)
                if room:
                    fresh.difference_update(tuple(islice(fresh, room)))
                self.fill(missing - fresh)
                scratch = self.copy()
                overflow = tuple(fresh)
                outputs = _direct(overflow, self.score, self.post, self.fields)
                scratch.update(zip(overflow, outputs))
                return _gather(items, scratch)
        self.fill(missing)
        return _gather(items, self)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.memo = _Table(score, post, initial, capacity)
        self.k = k
        self._forget_order()

    def _forget_order(self):
        self.items = self.members = self.reply = None
        self.places = self.buffer = self.front = None
        self.bound = None

    def _keep_front(self, order, score_at):
        self.front = order
        self.bound = score_at(order[-1])
        self.reply = order[:self.k]
        return self.reply

    def _full(self, values):
        if self.k is None:
            self.reply = values
        elif self.memo.fields is not None and self.k * 8 < len(values):
            # Keep runners-up from the same sort. A single winner uses max.
            limit = 1 if self.k == 1 else self.k + max(8, self.k)
            return self._keep_front(_select(values, limit), values.__getitem__)
        else:
            self.reply = _select(values, self.k)
        return self.reply

    def _positions(self):
        if self.places is None:
            places = {}
            for pos, key in enumerate(self.items):
                places.setdefault(key, []).append(pos)
            self.places = places
        return self.places

    def _repair_front(self, delta):
        # Unchanged outsiders remain strictly worse than the old last pair.
        memo, items = self.memo, self.items
        floor = self.bound
        pool = None
        for key, old in delta.items():
            if old >= floor and pool is None:
                pool = set(self.front)
            if memo[key] >= floor:
                if pool is None:
                    pool = set(self.front)
                pool.update(self._positions()[key])
        if pool is None:
            return self.reply
        if len(pool) * 2 > len(items):
            return None

        last = self.front[-1]
        retained = []
        for pos in sorted(pool):
            value = memo[items[pos]]
            if value > floor or (value == floor and pos <= last):
                retained.append(pos)
        if len(retained) < self.k:
            return None

        def score_at(pos):
            return memo[items[pos]]

        retained.sort(key=score_at, reverse=True)
        limit = 1 if self.k == 1 else self.k + max(8, self.k)
        return self._keep_front(tuple(retained[:limit]), score_at)

    def _repeat(self, affected):
        if self.members is None:
            self.members = set(self.items)
        stale = affected.intersection(self.members)
        if len(stale) < len(affected):
            self.memo.mask(affected - stale)
        if not stale:
            return self.reply
        delta = self.memo.fill(stale, compare=True)
        if not delta:
            return self.reply

        items, memo = self.items, self.memo
        if self.front is not None and len(delta) * 4 <= len(self.members):
            repaired = self._repair_front(delta)
            if repaired is not None:
                return repaired
        if self.k is None and len(items) >= 64 and len(delta) * 8 <= len(self.members):
            places = self._positions()
            if self.buffer is None:
                self.buffer = list(self.reply)
            for key in delta:
                value = memo[key]
                for pos in places[key]:
                    self.buffer[pos] = value
            self.reply = tuple(self.buffer)
            return self.reply

        self.buffer = None
        return self._full(_gather(items, memo))

    def apply(self, items, changes):
        memo, k = self.memo, self.k
        if not memo.capacity:
            if memo.fields is not None:
                memo.fields.update(changes)
            values = _direct(items, memo.score, memo.post, memo.fields)
            return values if k is None else _select(values, k)

        affected = memo.edits(changes) if changes else None
        if items == self.items:
            return self._repeat(affected) if affected else self.reply

        self._forget_order()
        if affected:
            memo.mask(affected)
        values = memo.gather(items)
        if len(items) <= memo.capacity:
            self.items = items
            return self._full(values)
        return values if k is None else _select(values, k)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
