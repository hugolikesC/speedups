"""Online map and ranking with per-key fan-out and selective invalidation."""

from bisect import bisect_left, bisect_right, insort
from collections import Counter, defaultdict
from heapq import merge
from itertools import islice


class _Memo:
    """Protect recently reused entries from one-off sweeps."""
    def __init__(self):
        self.data = {}
        self.hits = {}

    def touch(self, key):
        self.hits.pop(key, None)
        self.hits[key] = None

    def trim(self, limit, pin=None):
        if len(self.data) <= limit:
            return False
        # Rebuild in batches, leaving admission space when possible.
        protected = list(islice(reversed(self.hits), limit // 2))
        keep = dict.fromkeys(protected)
        if pin is not None and len(pin) + sum(x not in pin for x in protected) <= limit:
            keep.update(dict.fromkeys(pin))
        target = limit - limit // 4
        for x in reversed(self.data):
            if len(keep) >= target:
                break
            keep[x] = None
        self.data = {x: self.data[x] for x in reversed(keep)}
        self.hits = dict.fromkeys(reversed(protected))
        return True


def _differences(old, new):
    """Return sparse index edits or ask the caller for a fresh layout."""
    if old is None or len(old) != len(new):
        return None
    if old is new or old == new:
        return ()
    n = len(new)
    limit = max(2, n // 32)
    moves = []
    for start in range(0, n, 64):
        stop = min(start + 64, n)
        if old[start:stop] == new[start:stop]:
            continue
        for i in range(start, stop):
            if old[i] != new[i]:
                moves.append((i, old[i], new[i]))
                if len(moves) > limit:
                    return None
    return moves


def _direct_result(items, values, k):
    ordered = tuple(map(values.__getitem__, items))
    if k is None:
        return ordered
    if k == 1:
        return (max(range(len(items)), key=ordered.__getitem__),)
    return tuple(sorted(range(len(items)), key=ordered.__getitem__, reverse=True)[:k])


def _winners(items, groups, heads, k):
    """Only the first k group heads can contribute to the answer."""
    if k == 1:
        return (heads[0][1],)
    if len(items) == len(heads):
        return tuple(i for _, i in heads[:k])
    n = len(items)
    result = []
    i = 0
    while len(result) < k:
        remaining = k - len(result)
        score, first = heads[i]
        stop = min(i + remaining, len(heads))
        end = bisect_right(heads, (score, n), i + 1, stop)
        if end == i + 1:
            result.extend(groups[items[first]][:remaining])
        else:
            tied = (groups[items[j]] for _, j in heads[i:end])
            result.extend(islice(merge(*tied), remaining))
        i = end
    return tuple(result)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.source = _Memo()
        self.posts = _Memo()
        self.reads = {}
        self.users = defaultdict(set)
        self._forget_layout()

    def _forget_layout(self):
        self.items = self.groups = self.reply = None
        self.vector = self.heads = self.cutoff = None
        self.repeated = False

    def _one_shot(self, items, changes):
        fields = self.fields
        if fields is not None:
            fields.update(changes)
        values = dict.fromkeys(items)
        posts = {}
        for x in values:
            raw = self.score(x) if fields is None else self.score(x, fields.__getitem__)
            if raw not in posts:
                posts[raw] = self.post(raw)
            values[x] = posts[raw]
        return _direct_result(items, values, self.k)

    def _compute(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        else:
            deps = set()

            def read(name):
                deps.add(name)
                return fields[name]

            raw = self.score(key, read)
            self.reads[key] = deps
            for name in deps:
                self.users[name].add(key)

        value = self.posts.data.get(raw)
        if value is None:
            value = self.posts.data[raw] = self.post(raw)
        else:
            self.posts.touch(raw)
        self.source.data[key] = value

    def _drop(self, key):
        if self.fields is not None:
            for field in self.reads.pop(key):
                self.users[field].remove(key)
        self.source.hits.pop(key, None)
        return self.source.data.pop(key)

    def _invalidate(self, changes):
        old = {}
        if changes:
            affected = set()
            for name, value in changes.items():
                if value != self.fields[name]:
                    self.fields[name] = value
                    affected.update(self.users.get(name, ()))
            for key in affected:
                old[key] = self._drop(key)
        return old

    def _set_winners(self):
        self.reply = _winners(self.items, self.groups, self.heads, self.k)
        last = self.reply[-1]
        self.cutoff = (-self.source.data[self.items[last]], last)

    def _build(self, items):
        # Identical frames bypass lookup. Record their reuse once on departure
        # when all the old groups could fit in the protected part of the memo.
        if self.repeated and len(self.groups) <= self.capacity // 2:
            for x in self.groups:
                if x in self.source.data:
                    self.source.touch(x)
        self._forget_layout()
        retain = len(items) <= self.capacity
        if retain:
            groups = defaultdict(list)
            for i, x in enumerate(items):
                groups[x].append(i)
        else:
            groups = Counter(items)

        memo = self.source
        for x, places in groups.items():
            if x in memo.data:
                memo.touch(x)
            else:
                self._compute(x)
                if (len(places) if retain else places) > 1:
                    memo.touch(x)
        if not retain:
            return _direct_result(items, memo.data, self.k)

        self.groups, self.items = groups, items
        if self.k is None:
            self.vector = list(map(memo.data.__getitem__, items))
            self.reply = tuple(self.vector)
        else:
            self.heads = sorted((-memo.data[x], loc[0]) for x, loc in groups.items())
            self._set_winners()
        return self.reply

    def _patch(self, items, moves, old):
        groups, values = self.groups, self.source.data
        if self.k is not None:
            touched = set()
            for _, x, y in moves:
                touched.add(x)
                touched.add(y)
            previous = {x: (-(old[x] if x in old else values[x]), groups[x][0])
                        for x in touched if x in groups}

        for i, x, y in moves:
            places = groups[x]
            del places[bisect_left(places, i)]
            if not places:
                del groups[x]
            insort(groups[y], i)
        self.items = items

        # A dirty key may have just lost its final position. Only reevaluate
        # keys still required by the new frame, with fresh dependency edges.
        changed = set()
        for x, before in old.items():
            if x in groups:
                self._compute(x)
                if values[x] != before:
                    changed.add(x)
                    if self.k is not None and x not in touched:
                        previous[x] = (-before, groups[x][0])
                        touched.add(x)
        if not changed and not moves:
            return self.reply

        if moves:
            self.repeated = False
            # Reclaim obsolete entries before admitting a replacement into
            # a full cache. Keys that just moved to another site stay live.
            missing = {y for _, _, y in moves if y not in values}
            for _, x, _ in moves:
                if len(values) + len(missing) <= self.capacity:
                    break
                if x not in groups and x in values:
                    self._drop(x)
            for x in missing:
                self._compute(x)

        if self.k is None:
            vector = self.vector
            for i, _, y in moves:
                vector[i] = values[y]
            for x in changed:
                loc = groups[x]
                value = values[x]
                if loc[-1] - loc[0] + 1 == len(loc):
                    vector[loc[0]:loc[-1] + 1] = [value] * len(loc)
                else:
                    for i in loc:
                        vector[i] = value
            self.reply = tuple(vector)
        else:
            current = {x: (-values[x], groups[x][0]) for x in touched if x in groups}
            if len(touched) ** 2 > len(groups):
                self.heads = sorted((-values[x], loc[0]) for x, loc in groups.items())
            else:
                for head in previous.values():
                    del self.heads[bisect_left(self.heads, head)]
                for head in current.values():
                    insort(self.heads, head)
            if (any(h <= self.cutoff for h in previous.values()) or
                    any(h <= self.cutoff for h in current.values())):
                self._set_winners()
        return self.reply

    def apply(self, items, changes):
        if not self.capacity:
            return self._one_shot(items, changes)
        old = self._invalidate(changes)
        moves = _differences(self.items, items)
        if moves is None:
            reply = self._build(items)
        else:
            if not moves:
                self.repeated = True
                if not old:
                    return self.reply
            reply = self._patch(items, moves, old)

        if self.source.trim(self.capacity, self.groups):
            kept = self.source.data
            if self.groups is not None and not self.groups.keys() <= kept.keys():
                self._forget_layout()
            if self.fields is not None:
                self.reads = {x: self.reads[x] for x in kept}
                self.users.clear()
                for key, deps in self.reads.items():
                    for name in deps:
                        self.users[name].add(key)
        self.posts.trim(self.capacity)
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
