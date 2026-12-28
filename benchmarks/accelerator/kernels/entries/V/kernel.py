"""Online composition with grouped read dependencies and ranked prefix repair."""

from collections import defaultdict


def _order(values, k, hint=None):
    if k == 1:
        return [values.index(max(values))]
    # After an insertion or reorder only the old score is a useful hint.
    # For this new layout, keep all higher scores and the first 2k ties.
    if hint is not None and 4 * k < len(values):
        pool = []
        ties = 2 * k
        for i, value in enumerate(values):
            if value > hint:
                pool.append(i)
            elif ties and value == hint:
                pool.append(i)
                ties -= 1
        if len(pool) >= k:
            pool.sort(key=values.__getitem__, reverse=True)
            return pool
    return sorted(range(len(values)), key=values.__getitem__, reverse=True)


def _positions(items, limit):
    # A later occurrence after 'limit' copies cannot enter that prefix.
    places = {}
    for i, key in enumerate(items):
        old = places.get(key)
        if old is None:
            places[key] = i
        elif type(old) is int:
            places[key] = [old, i]
        elif len(old) < limit:
            old.append(i)
    return places


class _Direct:
    __slots__ = ("score", "post", "fields", "k")

    def __init__(self, score, post, initial, k):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k

    def apply(self, items, changes):
        score, post = self.score, self.post
        if self.fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            self.fields.update(changes)
            read = self.fields.__getitem__
            values = tuple(post(score(x, read)) for x in items)
        return values if self.k is None else tuple(_order(values, self.k)[:self.k])


class _Stream(dict):
    """The dictionary maps source keys directly to their final values."""

    __slots__ = ("score", "post", "fields", "k", "capacity", "memo", "paths",
                 "mask", "items_seen", "places", "reply", "prefix", "projected")

    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else {
            name: (value, i) for i, (name, value) in enumerate(initial.items())
        }
        self.k = k
        self.capacity = capacity
        self.memo = {}
        self.paths = defaultdict(list)
        self.items_seen = self.places = self.reply = self.prefix = self.projected = None

    def _read(self, name):
        value, i = self.fields[name]
        self.mask |= 1 << i
        return value

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        else:
            self.mask = 0
            raw = self.score(key, self._read)
            if self.mask:
                self.paths[self.mask].append(key)
        memo = self.memo
        value = memo.get(raw)
        if value is None:
            if len(memo) == self.capacity:
                memo.clear()
            value = memo[raw] = self.post(raw)
        self[key] = value
        return value

    def _detach(self, changes):
        changed = 0
        for name, value in changes.items():
            old, i = self.fields[name]
            if old != value:
                self.fields[name] = (value, i)
                changed |= 1 << i
        if not changed:
            return ()
        # Detach every invalid group before any callback registers new reads.
        paths = self.paths
        return [paths.pop(m) for m in tuple(paths) if m & changed]

    def _repair(self, items, groups):
        # Only reached for an unchanged ordered frame that still fits.
        k = self.k
        ranked = self.prefix is not None
        if self.places is None:
            self.places = _positions(items, 2 * k) if ranked else set(items)
        places = self.places
        if ranked:
            edge = self.prefix[-1]
            floor = self[items[edge]]
        candidates = None
        rebuild = False
        for group in groups:
            for key in group:
                old = self.pop(key)
                if key not in places:  # A dormant key from an older frame
                    continue
                new = self.__missing__(key)
                if new == old:
                    continue
                self.projected = None
                if not ranked:
                    rebuild = True
                    continue
                if old < floor and new < floor:
                    continue
                indices = places[key]
                single = type(indices) is int
                first = indices if single else indices[0]
                if old <= floor and new <= floor and first > edge:
                    continue
                if candidates is None:
                    candidates = set(self.prefix)
                if new >= floor:
                    if single:
                        candidates.add(indices)
                    else:
                        candidates.update(indices)

        if rebuild:
            return None
        if candidates is None:
            return self.reply

        # Untouched outsiders still lose to the previous (score, position)
        # boundary. Keep only a prefix that beats or equals that boundary.
        order = sorted(candidates)
        order.sort(key=lambda i: self[items[i]], reverse=True)
        del order[2 * k:]
        while len(order) >= k:
            i = order[-1]
            value = self[items[i]]
            if value > floor or (value == floor and i <= edge):
                self.prefix = order
                return tuple(order[:k])
            order.pop()
        return None

    def _compact(self, items):
        # Prefer the last distinct requests of this frame on overflow.
        keep = {}
        for x in reversed(items):
            keep[x] = self[x]
            if len(keep) == self.capacity:
                break
        self.clear()
        self.update(keep)
        if self.paths:
            retained = defaultdict(list)
            for mask, group in self.paths.items():
                keys = list(filter(keep.__contains__, group))
                if keys:
                    retained[mask] = keys
            self.paths = retained

    def apply(self, items, changes):
        groups = self._detach(changes) if changes else ()
        hint = None
        if items is self.items_seen or items == self.items_seen:
            if not groups:
                return self.reply
            answer = self._repair(items, groups)
            if answer is not None:
                self.reply = answer
                return answer
        else:
            if self.prefix is not None:
                hint = self[self.items_seen[self.prefix[-1]]]
            self.places = None
            for group in groups:
                for key in group:
                    del self[key]

        values = tuple(map(self.__getitem__, items))
        if len(self) > self.capacity:
            self._compact(items)
        fits = len(items) <= self.capacity
        k = self.k
        if k is None:
            answer = values
        elif values == self.projected:
            answer = self.reply
        else:
            order = _order(values, k, hint)
            answer = tuple(order[:k])
            self.prefix = order[:2 * k] if fits and 2 * k < len(items) else None
        if fits:
            self.items_seen, self.reply = items, answer
            self.projected = values if k is not None else None
        else:
            self.items_seen = self.reply = self.projected = self.prefix = None
        return answer


def make(score, post, initial, k, capacity):
    if not capacity:
        return _Direct(score, post, initial, k)
    return _Stream(score, post, initial, k, capacity)
