"""Online mapping and stable position ranking for pure integer callbacks."""

from bisect import bisect_left, bisect_right
from itertools import islice


class _Values(dict):
    """Source keys map directly to final values, negated for ascending ranking."""

    def __init__(self, score, post, initial, ranked, capacity):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.ranked = ranked
        self.capacity = capacity
        self.posts = {}
        self.deps = {}
        self.users = {name: set() for name in initial} if initial and capacity else {}

    def _read(self, field_name):
        return self.fields[field_name]

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        elif not self.capacity:
            raw = self.score(key, self._read)
        else:
            seen = set()

            def read(field_name):
                seen.add(field_name)
                return fields[field_name]

            raw = self.score(key, read)
            if seen:
                self.deps[key] = seen
                for name in seen:
                    self.users[name].add(key)

        value = self.posts.get(raw)
        if value is None:
            value = self.post(raw)
            if self.ranked:
                value = -value
            self.posts[raw] = value
        self[key] = value
        return value

    def change(self, changes):
        if not self.capacity:
            self.fields.update(changes)
            return ()
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users[name])
        for key in dirty:
            del self[key]
            for name in self.deps.pop(key):
                self.users[name].remove(key)
        return dirty

    def bound(self, items):
        cap = self.capacity
        if not cap:
            self.clear()
            self.posts.clear()
            return
        if len(self.posts) > cap:
            self.posts = dict(islice(self.posts.items(), len(self.posts) - cap, None))
        if len(self) > cap:
            # A retained frame must keep *all* its sources and reverse edges.
            keys = islice(dict.fromkeys(items), cap)
            keep = {x: self[x] for x in keys}
            self.clear()
            self.update(keep)
            if self.deps:
                self.deps = {x: self.deps[x] for x in keep if x in self.deps}
                self.users = {name: set() for name in self.fields}
                for x, names in self.deps.items():
                    for name in names:
                        self.users[name].add(x)


def _slot(levels, order, value, position):
    """Locate a position inside a possibly long equal-value interval."""
    lo = bisect_left(levels, value)
    hi = bisect_right(levels, value, lo)
    return bisect_left(order, position, lo, hi)


class _Prefix:
    """Exact leading positions with a bounded reserve below the visible cutoff."""

    def __init__(self, values, k):
        self.k = k
        n = len(values)
        self.limit = min(n, k + min(64, max(8, k // 8)))
        self.budget = min(64, max(1, n // 32))
        self.fresh(values)

    def fresh(self, values):
        self.values = values
        # Stable selection gives smaller positions priority in every tie.
        order = sorted(range(len(values)), key=values.__getitem__)[:self.limit]
        self.order = order
        self.levels = list(map(values.__getitem__, order))
        self.reply = tuple(order[:self.k])
        return self.reply

    def patch(self, edits):
        if not edits:
            return self.reply
        values, order, levels = self.values, self.order, self.levels
        cutoff, last = levels[-1], order[-1]
        complete = len(order) == len(values)
        changed = False
        for i, new in edits:
            # Each edited position occurs once. Use the pre-batch cutoff for
            # membership even if its original owner has already moved.
            old = values[i]
            was = complete or old < cutoff or (old == cutoff and i <= last)
            enters = complete or new < cutoff or (new == cutoff and i <= last)
            values[i] = new
            if was:
                before = _slot(levels, order, old, i)
            if enters:
                after = _slot(levels, order, new, i)
                if was:
                    # Both searches used the list before removal.
                    if after > before:
                        after -= 1
                    if after == before:
                        levels[before] = new
                        continue
            if was:
                del levels[before]
                del order[before]
                changed |= before < self.k
            if enters:
                levels.insert(after, new)
                order.insert(after, i)
                changed |= after < self.k

        if len(order) < self.k:
            return self.fresh(values)
        if len(order) > self.limit:
            del levels[self.limit:]
            del order[self.limit:]
        if changed:
            self.reply = tuple(order[:self.k])
        return self.reply

    def replace(self, values):
        """Compare final values when positions cannot be inferred from keys."""
        old = self.values
        if old == values:
            return self.reply
        edits = []
        for lo in range(0, len(old), 64):
            hi = lo + 64
            if old[lo:hi] == values[lo:hi]:
                continue
            for i in range(lo, min(hi, len(old))):
                if old[i] != values[i]:
                    edits.append((i, values[i]))
                    if len(edits) > self.budget:
                        return self.fresh(values)
        return self.patch(edits)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.memo = _Values(score, post, initial, k is not None, capacity)
        self.k = k
        self.items = self.reply = self.rank = self.positions = None

    def _affected(self, items, dirty):
        # Build the inverse index only when an unchanged layout needs repairs.
        if self.positions is None:
            positions = {}
            for i, key in enumerate(items):
                positions.setdefault(key, []).append(i)
            self.positions = positions
        edits = []
        for key in dirty:
            group = self.positions.get(key)
            if group is not None:
                new = self.memo[key]
                if new != self.rank.values[group[0]]:
                    if len(edits) + len(group) > self.rank.budget:
                        return None
                    for i in group:
                        edits.append((i, new))
        return edits

    def apply(self, items, changes):
        memo = self.memo
        dirty = memo.change(changes) if changes else ()
        same = self.items == items
        if same and not dirty:
            return self.reply

        keep = 0 < memo.capacity and len(items) <= memo.capacity
        if not same:
            self.positions = None
        if self.k is None:
            answer = tuple(map(memo.__getitem__, items))
        elif not keep:
            values = list(map(memo.__getitem__, items))
            if self.k == 1:
                answer = (values.index(min(values)),)
            else:
                answer = tuple(sorted(range(len(values)), key=values.__getitem__)[:self.k])
        elif self.rank is None or len(self.rank.values) != len(items):
            self.rank = _Prefix(list(map(memo.__getitem__, items)), self.k)
            answer = self.rank.reply
        elif same and len(dirty) <= self.rank.budget:
            edits = self._affected(items, dirty)
            if edits is None:
                answer = self.rank.fresh(list(map(memo.__getitem__, items)))
            else:
                answer = self.rank.patch(edits)
        else:
            answer = self.rank.replace(list(map(memo.__getitem__, items)))

        memo.bound(items)
        if keep:
            self.items, self.reply = items, answer
        else:
            self.items = self.reply = self.rank = self.positions = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
