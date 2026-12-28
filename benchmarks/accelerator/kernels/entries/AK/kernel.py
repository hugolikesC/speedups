"""Online pure mapping and stable ranking over changing integer inputs."""

from bisect import bisect_left
from heapq import nlargest
from itertools import chain, compress, filterfalse, islice
from math import isqrt
from operator import ne


class _Post(dict):
    def __init__(self, transform):
        self.transform = transform

    def __missing__(self, value):
        result = self[value] = self.transform(value)
        return result


class _Sources(dict):
    """Cache final values and index equal read sets as a single group."""

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.post = _Post(post)
        self.groups = {}
        self.users = {}
        self.read = None
        self.touched = None
        self.fields = None if initial is None else initial.copy()
        if self.fields is not None:
            fields = self.fields
            if capacity and fields:
                touched = self.touched = set()

                def read(name):
                    touched.add(name)
                    return fields[name]

                self.read = read
            else:
                self.read = fields.__getitem__

    def _register(self, deps, members):
        self.groups[deps] = members
        for name in deps:
            self.users.setdefault(name, set()).add(deps)

    def __missing__(self, item):
        if self.read is None:
            raw = self.score(item)
        else:
            raw = self.score(item, self.read)
            if self.touched:
                deps = frozenset(self.touched)
                self.touched.clear()
                group = self.groups.get(deps)
                if group is None:
                    self._register(deps, {item})
                else:
                    group.add(item)
        result = self[item] = self.post[raw]
        return result

    def commit(self, changes):
        """Detach affected groups. The caller handles their old values."""
        if not changes:
            return ()
        affected = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                if name in self.users:
                    affected.update(self.users[name])
        detached = []
        for deps in affected:
            detached.append(self.groups.pop(deps))
            for name in deps:
                routes = self.users[name]
                routes.remove(deps)
                if not routes:
                    del self.users[name]
        return detached

    def trim(self, items, capacity):
        if len(self.post) > capacity:
            self.post.clear()
        if len(self) <= capacity:
            return
        # Retain the current frame if it fits, or its most recent tail.
        keep = set(items[-capacity:]) if capacity else ()
        retained = {x: self[x] for x in keep}
        self.clear()
        self.update(retained)
        if self.groups:
            previous = self.groups
            self.groups = {}
            self.users = {}
            for deps, group in previous.items():
                members = group.intersection(keep)
                if members:
                    self._register(deps, members)


class _Front:
    """Exact ordered prefix with a fixed admission boundary and a reserve."""

    def __init__(self, values, k, order):
        n = self.n = len(values)
        self.k = k
        self.keep = len(order)
        self.limit = max(2, n // self.keep)
        # A smaller integer wins. A difference of one point outweighs
        # every possible difference of two positions.
        self.keys = [i - n * values[i] for i in order]
        self.cut = self.keys[-1] if self.keep < n else None
        self.reply = tuple(order[:k])

    def repair(self, moves):
        """Return None to request fresh selection after a dense change."""
        keys, n, k = self.keys, self.n, self.k
        cut = self.cut
        left = self.limit
        changed = False
        for old, new, positions in moves:
            if old == new:
                continue
            a, b = -n * old, -n * new
            best = min(a, b)
            for i in positions:
                # Occurrences arrive in ascending order. Once both ranks
                # miss the boundary, the entire suffix of duplicates misses.
                if cut is not None and best + i > cut:
                    break
                if not left:
                    return None
                left -= 1
                before = after = n
                if cut is None or a + i <= cut:
                    before = bisect_left(keys, a + i)
                    keys.pop(before)
                if cut is None or b + i <= cut:
                    after = bisect_left(keys, b + i)
                    keys.insert(after, b + i)
                if before != after and (before < k or after < k):
                    changed = True
        if len(keys) < k:
            return None
        if len(keys) > self.keep:
            del keys[self.keep:]
            self.cut = keys[-1]
        if changed:
            self.reply = tuple(key % n for key in keys[:k])
        return self.reply


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.sources = _Sources(score, post, initial, capacity)
        self.k = k
        self.capacity = capacity
        self.items = self.places = self.front = self.reply = None

    def _select(self, items, keep):
        values = tuple(map(self.sources.__getitem__, items))
        if self.k is None:
            return values
        if not keep and self.k == 1:
            return (values.index(max(values)),)
        n = len(values)
        width = min(n, self.k + isqrt(n)) if keep else self.k
        if 8 * width <= n:
            order = nlargest(width, range(n), key=values.__getitem__)
        else:
            order = sorted(range(n), key=values.__getitem__, reverse=True)[:width]
        if not keep:
            return tuple(order)
        self.front = _Front(values, self.k, order)
        return self.front.reply

    def _differences(self, items):
        """Snapshot old values before any simultaneous field invalidation."""
        positions = compress(range(len(items)), map(ne, self.items, items))
        diff = list(islice(positions, self.front.limit + 1))
        if len(diff) > self.front.limit:
            return None
        return {i: self.sources[self.items[i]] for i in diff}

    def _patch(self, items, stale, replaced):
        """Each position belongs to at most one move, even on a mixed edit."""
        source = self.sources
        moves = []
        if stale:
            if self.places is None:
                places = self.places = {}
                for i, x in enumerate(items):
                    places.setdefault(x, []).append(i)
            for x in chain.from_iterable(stale):
                old = source.pop(x)
                positions = self.places.get(x)
                if positions is not None:
                    new = source[x]
                    if new != old:
                        if replaced:
                            positions = filterfalse(replaced.__contains__, positions)
                        moves.append((old, new, positions))
        for i, old in replaced.items():
            moves.append((old, source[items[i]], (i,)))
        return self.front.repair(moves)

    def apply(self, items, changes):
        source = self.sources
        stale = source.commit(changes)
        same = self.items == items
        if same and not stale:
            return self.reply

        keep = self.capacity > 0 and len(items) <= self.capacity
        if not same:
            self.places = None
        count = sum(map(len, stale)) if stale else 0
        replaced = reply = None
        if self.front is not None and self.front.n == len(items) and 3 * count <= len(items):
            replaced = {} if same else self._differences(items)
        if replaced is not None:
            reply = self._patch(items, stale, replaced)
        elif stale:
            if count == len(source):
                source.clear()
            else:
                for x in chain.from_iterable(stale):
                    del source[x]

        if reply is None:
            self.front = None
            reply = self._select(items, keep)
        source.trim(items, self.capacity)
        self.items = items if keep else None
        self.reply = reply if keep else None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
