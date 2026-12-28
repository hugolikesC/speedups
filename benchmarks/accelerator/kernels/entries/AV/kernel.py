"""Online maps and positional rankings with a bounded, certified prefix."""

from bisect import bisect_left, bisect_right, insort
from heapq import nlargest


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.memo = {}
        self.posts = {}
        self.deps = {}
        self.users = {}
        self._forget_frame()

    def _forget_frame(self):
        self.items = self.values = self.where = self.reply = None
        self.front = self.fence = None

    def _change(self, changes):
        fields, users = self.fields, self.users
        if not users:
            fields.update(changes)
            return None
        dirty = set()
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                if name in users:
                    dirty.update(users[name])
        if not dirty:
            return None
        # Keep the previous output once per source, not per occurrence.
        if len(dirty) == len(self.memo):
            old, self.memo = self.memo, {}
            self.deps.clear()
            users.clear()
            return old
        old = {}
        for key in dirty:
            old[key] = self.memo.pop(key)
            for name in self.deps.pop(key):
                users[name].remove(key)
                if not users[name]:
                    del users[name]
        return old

    def _fill(self, keys, retain):
        """Compute missing finals once. Oversize distinct sets use local storage."""
        score, post = self.score, self.post
        memo, posts = self.memo, self.posts
        fields, users, deps = self.fields, self.users, self.deps
        target = memo if retain else {}
        if fields is not None:
            if retain:
                def read(name):
                    observed.add(name)
                    return fields[name]
            else:
                read = fields.__getitem__

        for key in keys:
            if key in memo:
                if not retain:
                    target[key] = memo[key]
                continue
            if fields is None:
                raw = score(key)
            elif retain:
                observed = set()
                raw = score(key, read)
                deps[key] = observed
                for name in observed:
                    if name not in users:
                        users[name] = set()
                    users[name].add(key)
            else:
                raw = score(key, read)
            value = posts.get(raw)
            if value is None:
                value = posts[raw] = post(raw)
            target[key] = value

        if len(posts) > self.capacity:
            self.posts = {}
        if retain and len(memo) > self.capacity:
            # Keep the complete current set. Future sparse invalidation
            # relies on every retained position having a valid source entry.
            self.memo = target = {key: memo[key] for key in keys}
            if fields is not None:
                self.deps = {key: deps[key] for key in target}
                active = set(target)
                self.users = {name: group & active for name, group in users.items()
                              if not group.isdisjoint(active)}
        return target

    def _select(self, values, retain):
        if values is None:
            # A sparse rank update did not expand repeated keys. A fresh
            # selection is the only reason to materialize them now.
            self.values = values = list(map(self.memo.__getitem__, self.items))
        k = self.k
        if k is None:
            return tuple(values)
        n = len(values)
        size = min(n, k + min(k, 16)) if retain else k
        if size * 8 < n:
            order = nlargest(size, range(n), key=values.__getitem__)
        else:
            order = sorted(range(n), key=values.__getitem__, reverse=True)[:size]
        if retain:
            self.size = size
            self.front = [(-values[i], i) for i in order]
            self.fence = self.front[-1]
            # Bound list movement, including temporary growth before trimming.
            self.limit = max(1, min(n // 8, n // size, 32))
        return tuple(order[:k])

    def _repair(self, values, edits):
        """Maintain all positions at or above the fixed inclusive cutoff."""
        front, fence = self.front, self.fence
        old_last = front[self.k - 1]
        floor = -fence[0]
        affected = False
        for i, old, new in edits:
            if old < floor and new < floor:
                continue
            prior, current = (-old, i), (-new, i)
            if prior <= fence:
                front.pop(bisect_left(front, prior))
            if current <= fence:
                insort(front, current)
            if prior <= old_last or current <= old_last:
                affected = True
        if len(front) < self.k:
            return self._select(values, True)
        if len(front) > self.size:
            del front[self.size:]
            self.fence = front[-1]
        if not affected:
            return self.reply
        return tuple(i for _, i in front[:self.k])

    def _sparse(self, dirty):
        # Delay the reverse position map until the order actually recurs.
        if self.where is None:
            where = self.where = {}
            cap = len(self.items) if self.k is None else self.limit + 1
            for i, key in enumerate(self.items):
                positions = where.setdefault(key, [])
                if len(positions) < cap:
                    positions.append(i)
        where = self.where
        needed = [key for key in dirty if key in where]
        if not needed:
            return self.reply
        memo = self._fill(needed, True)
        changed = False
        relevant = 0
        edits = []
        if self.k is not None:
            floor, last = -self.fence[0], self.fence[1]
        for key in needed:
            positions = where[key]
            old, new = dirty[key], memo[key]
            if old == new:
                continue
            changed = True
            if self.k is None:
                for i in positions:
                    self.values[i] = new
            elif relevant <= self.limit:
                # A tied source can have thousands of copies, but only
                # occurrences at or before the fence can enter the prefix.
                best = old if old > new else new
                if best >= floor:
                    count = (len(positions) if best > floor
                             else bisect_right(positions, last))
                    relevant += count
                    if relevant <= self.limit:
                        for j in range(count):
                            edits.append((positions[j], old, new))
        if not changed:
            return self.reply
        if self.k is None:
            return tuple(self.values)
        self.values = None
        if relevant <= self.limit:
            return self._repair(None, edits) if edits else self.reply
        return self._select(None, True)

    def apply(self, items, changes):
        dirty = self._change(changes) if changes else None
        n = len(items)
        same = self.items == items
        if same:
            if not dirty:
                return self.reply
            if len(dirty) <= max(1, n // 4):
                self.reply = self._sparse(dirty)
                return self.reply

        retain = 0 < n <= self.capacity
        if retain:
            memo = self._fill(items, True)
        else:
            unique = dict.fromkeys(items)
            memo = self._fill(unique, 0 < len(unique) <= self.capacity)
        if not retain:
            self._forget_frame()
            if self.k is None:
                return tuple(map(memo.__getitem__, items))
            values = list(map(memo.__getitem__, items))
            return self._select(values, False)

        values = list(map(memo.__getitem__, items))
        if not same:
            self.where = None
        old = self.values
        if old is not None and old == values:
            reply = self.reply
        elif self.k is not None and old is not None and len(old) == n:
            # Edits to an item's identity matter only if the final value
            # changes at that position. Abandon the diff on dense input.
            edits = []
            for i, new in enumerate(values):
                if old[i] != new:
                    edits.append((i, old[i], new))
                    if len(edits) > self.limit:
                        break
            if len(edits) <= self.limit:
                reply = self._repair(values, edits)
            else:
                reply = self._select(values, True)
        else:
            reply = self._select(values, True)
        self.items, self.values, self.reply = items, values, reply
        return reply
