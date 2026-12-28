"""Online evaluation with lazy position and score indexes."""

from bisect import bisect_left, insort
from collections import defaultdict
from itertools import islice


class _Post(dict):
    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, raw):
        self[raw] = result = self.fn(raw)
        return result


class _Values(dict):
    """Final scores by source. Only the post cache retains raw scores."""

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.post = _Post(post)
        self.fields = None if initial is None else initial.copy()
        self.capacity = capacity
        self.users = defaultdict(set)
        self.known = set()
        self.current = None

    def _read(self, name):
        self.users[name].add(self.current)
        return self.fields[name]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif not self.capacity:
            raw = self.score(key, self.fields.__getitem__)
        else:
            self.known.add(key)
            self.current = key
            raw = self.score(key, self._read)
            self.current = None
        self[key] = result = self.post[raw]
        return result

    def replace(self, changes):
        """A field edit consumes all its edges. Other edges may overpredict."""
        dirty = None
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                bucket = self.users.pop(name, None)
                if dirty is None:
                    dirty = bucket
                elif bucket:
                    dirty.update(bucket)
        return dirty

    def trim(self, items):
        cap = self.capacity
        if not cap:
            self.clear()
            self.post.clear()
            return
        if len(self) > cap or len(self.known) > cap:
            # Stale edges still count towards capacity. Keep only current keys.
            keep = set(items[:cap])
            held = {x: self[x] for x in keep}
            self.clear()
            self.update(held)
            if self.fields is not None:
                self.known = keep
                self.users = defaultdict(set, {
                    name: live for name, keys in self.users.items()
                    if (live := keys & keep)
                })
        if len(self.post) > cap:
            # Leave room for future misses instead of pruning on every miss.
            tail = list(islice(reversed(self.post.items()), (cap + 1) // 2))
            self.post.clear()
            self.post.update(reversed(tail))


class _Rank:
    """Sorted positions per final value, reconciled only when needed."""

    def __init__(self, items, values):
        self.groups = defaultdict(list)
        for i, key in enumerate(items):
            self.groups[values[key]].append(i)
        self.levels = sorted(self.groups)
        self.pending = {}

    def note(self, edits):
        for key, (old, new) in edits.items():
            if self.pending.setdefault(key, old) == new:
                del self.pending[key]

    def repair(self, positions, values):
        for key, old in self.pending.items():
            new = values[key]
            source = self.groups[old]
            if new not in self.groups:
                insort(self.levels, new)
            target = self.groups[new]
            for i in positions[key]:
                source.pop(bisect_left(source, i))
                insort(target, i)
            if not source:
                del self.groups[old]
                self.levels.pop(bisect_left(self.levels, old))
        self.pending.clear()

    def top(self, k):
        result = []
        for level in reversed(self.levels):
            group = self.groups[level]
            left = k - len(result)
            if left <= len(group):
                result.extend(group[:left])
                return tuple(result), level
            result.extend(group)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial, capacity)
        self.k = k
        self.items = self.members = self.reply = self.cut = None
        self._retire()

    def _retire(self):
        self.positions = self.rank = None
        self.earned = self.grace = False

    def _direct(self, items):
        results = tuple(map(self.values.__getitem__, items))
        if self.k is None:
            return results, None
        if self.k == 1:
            best = max(results)
            return (results.index(best),), best
        order = sorted(range(len(items)), key=results.__getitem__, reverse=True)
        return tuple(order[:self.k]), results[order[self.k - 1]]

    def apply(self, items, changes):
        values = self.values
        dirty = values.replace(changes) if changes else None
        if items != self.items:
            if dirty:
                for key in dirty:
                    values.pop(key, None)
            self._retire()
            self.items = self.members = self.reply = self.cut = None
            # With no old entries every subsequent cache hit is in this layout.
            old_entries = bool(values)
            reply, cut = self._direct(items)
            values.trim(items)
            if values.capacity and len(items) <= values.capacity:
                self.items, self.reply, self.cut = items, reply, cut
                self.members = items if old_entries else None
                self.limit = max(4, len(items).bit_length() * 2
                                 if self.k else len(items) // 12)
            return reply
        if not dirty:
            return self.reply

        members = self.positions
        if members is None:
            if self.members is self.items:
                self.members = set(items)
            members = self.members
        edits = {}
        for key in dirty:
            old = values.pop(key, None)
            if old is not None and (members is None or key in members):
                # Refresh dependencies even when post hides the change.
                new = values[key]
                if old != new:
                    edits[key] = old, new
        values.trim(items)
        if edits:
            self._update(edits)
        return self.reply

    def _below_cut(self, edits):
        for key, (old, new) in edits.items():
            peak = max(old, new)
            if peak > self.cut:
                return False
            if peak == self.cut:
                if self.positions is None or self.positions[key][0] <= self.reply[-1]:
                    return False
        return True

    def _update(self, edits):
        if self.rank is not None:
            self.rank.note(edits)
        if self.k is not None and self._below_cut(edits):
            return

        if self.positions is None:
            sparse = len(edits) <= self.limit
            if not sparse or not self.earned:
                self.earned = sparse
                self.reply, self.cut = self._direct(self.items)
                return
            self.positions = defaultdict(list)
            for i, key in enumerate(self.items):
                self.positions[key].append(i)
            if self.members is not None:
                self.members = self.items

        positions = self.positions
        if (len(edits) > self.limit or
                sum(len(positions[x]) for x in edits) > self.limit):
            # A single burst can be followed by an undo. Freeze the index.
            if self.grace:
                self._retire()
            else:
                self.grace = True
            self.reply, self.cut = self._direct(self.items)
            return
        self.grace = False
        if self.k is None:
            result = list(self.reply)
            for key, (_, new) in edits.items():
                for i in positions[key]:
                    result[i] = new
            self.reply = tuple(result)
            return

        rank = self.rank
        if (rank is None or len(rank.pending) > self.limit or
                sum(len(positions[x]) for x in rank.pending) > self.limit):
            self.rank = rank = _Rank(self.items, self.values)
        else:
            rank.repair(positions, self.values)
        self.reply, self.cut = rank.top(self.k)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
