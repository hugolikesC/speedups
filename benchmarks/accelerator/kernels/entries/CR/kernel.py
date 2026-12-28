"""Online mapping and positional top-k with sparse repairs and bounded reuse."""

from bisect import bisect_left, insort
from itertools import compress, count, islice
from operator import ne


def _diff(old, new):
    """Small exact edit list, or None to gather afresh. Include tail edits."""
    n = min(len(old), len(new))
    budget = min(48, max(4, n // 16))
    extra = abs(len(old) - len(new))
    if extra > budget:
        return None
    edits = list(range(n, n + extra))
    for start in range(0, n, 128):
        end = min(start + 128, n)
        a, b = old[start:end], new[start:end]
        if a != b:
            different = compress(count(start), map(ne, a, b))
            edits.extend(islice(different, budget + 1 - len(edits)))
            if len(edits) > budget:
                return None
    return edits


class _Values(dict):
    """Final value per source key, with the exact reads of its last evaluation."""

    def __init__(self, score, post, initial):
        super().__init__()
        self.score, self.post = score, post
        self.fields = None if initial is None else initial.copy()
        self.deps = {}
        self.users = {}
        self.posts = {}

    def _link(self, key, names):
        self.deps[key] = names
        for name in names:
            group = self.users.get(name)
            if group is None:
                self.users[name] = {key}
            else:
                group.add(key)

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        else:
            names = set()

            def read(name):
                names.add(name)
                return fields[name]

            raw = self.score(key, read)
            if names:
                self._link(key, tuple(names))
        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        self[key] = value
        return value

    def _remove(self, key):
        for name in self.deps.pop(key, ()):
            group = self.users[name]
            group.remove(key)
            if not group:
                del self.users[name]
        return self.pop(key)

    def change(self, changes):
        if not changes:
            return {}
        stale = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                stale.update(self.users.get(name, ()))
        return {key: self._remove(key) for key in stale}

    def trim(self, cap, items, old, edits):
        if len(self.posts) > cap:
            # Leave room to absorb small edits without copying the memo again.
            posts = self.posts
            tail = list(posts)[-((cap + 1) // 2):]
            self.posts = {x: posts[x] for x in tail}
        if len(self) <= cap:
            return
        if edits is not None and len(edits) <= 4:
            # A displaced singleton often pays for its replacement.
            for i in edits:
                if i < len(old):
                    key = old[i]
                    if key in self and key not in items:
                        self._remove(key)
                        if len(self) <= cap:
                            return
        # Compact after a large rewrite. A fitting frame keeps every live key.
        keep = dict.fromkeys(items[-cap:])
        for key in keep:
            keep[key] = self[key]
        self.clear()
        self.update(keep)
        if self.fields is not None:
            deps = self.deps
            self.deps, self.users = {}, {}
            for key in keep:
                if key in deps:
                    self._link(key, deps[key])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial)
        self.k = k
        self.width = None if k is None else k + max(8, k // 2)
        self.cap = capacity
        self._release()

    def _release(self):
        self.items = self.reply = self.vector = None
        self.head = self.cut = None
        self.positions = {}
        self.complete = False

    def _ephemeral(self, items, changes):
        cache = self.values
        if cache.fields is not None:
            cache.fields.update(changes)
            read = cache.fields.__getitem__
        by_key = dict.fromkeys(items)
        by_raw = {}
        for key in by_key:
            raw = cache.score(key) if cache.fields is None else cache.score(key, read)
            if raw not in by_raw:
                by_raw[raw] = cache.post(raw)
            by_key[key] = by_raw[raw]
        if self.k is None:
            return tuple(map(by_key.__getitem__, items))
        vector = list(map(by_key.__getitem__, items))
        return tuple(sorted(range(len(items)), key=vector.__getitem__, reverse=True)[:self.k])

    def _rank_all(self, items):
        vector = list(map(self.values.__getitem__, items))
        order = sorted(range(len(items)), key=vector.__getitem__, reverse=True)
        if len(items) <= self.cap:
            prefix = order[:self.width]
            self.head = set(prefix)
            last = prefix[-1]
            self.cut = (-vector[last], last)
        return tuple(order[:self.k])

    def _gather(self, items):
        self.positions = {}
        self.complete = False
        if self.k is not None:
            return self._rank_all(items)
        if len(items) > self.cap:
            return tuple(map(self.values.__getitem__, items))
        self.vector = list(map(self.values.__getitem__, items))
        return tuple(self.vector)

    def _move(self, items, edits, stale):
        # Delay index construction through runs of large rewrites. A few
        # isolated invalidations need only postings for the requested keys.
        where = self.positions
        if not self.complete:
            if len(stale) > 8 or (len(where) + len(stale) > 8 and
                                  len(where.keys() | stale.keys()) > 8):
                where = self.positions = {}
                for i, key in enumerate(items):
                    where.setdefault(key, []).append(i)
                self.complete = True
            elif where:
                # Sparse postings may be truncated. Forget touched lists and
                # locate their exact new prefix only if a dependency changes.
                for i in edits:
                    if i < len(self.items):
                        where.pop(self.items[i], None)
                    if i < len(items):
                        where.pop(items[i], None)
            return
        for i in edits:
            if i < len(self.items):
                key = self.items[i]
                group = where[key]
                group.pop(bisect_left(group, i))
                if not group:
                    del where[key]
            if i < len(items):
                insort(where.setdefault(items[i], []), i)

    def _changed_values(self, items, stale):
        # Retrace the reads even when the final value stays in the same bin.
        # Delay locating duplicates until a changed result actually needs them.
        for key, old in stale.items():
            if key not in self.positions and (self.complete or key not in items):
                continue
            value = self.values[key]
            if value != old:
                yield key, old, value

    def _locate(self, items, key):
        sites = self.positions.get(key)
        if sites is not None:
            return sites
        size = items.count(key)
        if self.width is not None:
            size = min(size, self.width)
        sites = []
        start = 0
        for _ in range(size):
            i = items.index(key, start)
            sites.append(i)
            start = i + 1
        self.positions[key] = sites
        return sites

    def _patch_map(self, items, edits, stale):
        vector = self.vector
        n = len(items)
        changed = n != len(vector)
        if n < len(vector):
            del vector[n:]
        elif changed:
            vector.extend([None] * (n - len(vector)))
        for i in edits:
            if i < n:
                value = self.values[items[i]]
                if vector[i] != value:
                    vector[i] = value
                    changed = True
        for key, _, value in self._changed_values(items, stale):
            for i in self._locate(items, key):
                vector[i] = value
            changed = True
        return tuple(vector) if changed else self.reply

    def _patch_rank(self, items, edits, stale):
        # The saved prefix is exact through the old cutoff. Only an edited
        # position or a changed key can bring another site above that cutoff.
        extra = set()
        affected = False
        n = len(items)
        for i in edits:
            if i in self.head:
                affected = True
            if i < n and (-self.values[items[i]], i) <= self.cut:
                extra.add(i)
        for key, old_value, value in self._changed_values(items, stale):
            if -old_value <= self.cut[0]:
                affected = True
            if -value <= self.cut[0]:
                # Every later duplicate is beaten by the first width copies.
                sites = self._locate(items, key)
                extra.update(sites[:self.width])
        if not affected and not extra:
            return self.reply

        candidates = []
        for i in self.head | extra:
            if i < n:
                pair = (-self.values[items[i]], i)
                if pair <= self.cut:
                    candidates.append(pair)
        if len(candidates) < self.k:
            return self._rank_all(items)
        candidates.sort()
        prefix = candidates[:self.width]
        self.cut = prefix[-1]
        self.head = {i for _, i in prefix}
        return tuple(i for _, i in prefix[:self.k])

    def apply(self, items, changes):
        if not self.cap:
            return self._ephemeral(items, changes)
        stale = self.values.change(changes)
        old = self.items
        if old == items:
            if not stale:
                self.items = items
                return self.reply
            edits = []
        elif old is None or len(items) > self.cap:
            edits = None
        else:
            edits = _diff(old, items)

        if edits is None or (not self.complete and len(stale) > max(8, len(items) // 4)):
            answer = self._gather(items)
        else:
            self._move(items, edits, stale)
            if self.k is None:
                answer = self._patch_map(items, edits, stale)
            else:
                answer = self._patch_rank(items, edits, stale)
        self.values.trim(self.cap, items, old, edits)
        if len(items) <= self.cap:
            self.items, self.reply = items, answer
        else:
            self._release()
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
