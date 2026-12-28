"""Share exact field checks across source keys in an online batch map."""

from collections import Counter, OrderedDict, defaultdict
from heapq import nlargest
from itertools import chain, islice, repeat


def _sample(values):
    mid = len(values) // 2
    return set(values[:16] + values[mid - 8:mid + 8] + values[-16:])


class _Posts(dict):
    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        self[raw] = value = self.post(raw)
        return value


class _Group:
    __slots__ = "signature", "reads", "answers", "peak", "epoch", "valid"

    def __init__(self, signature, log):
        self.signature = signature
        self.reads = log.copy()
        self.answers = {}
        self.peak = 0


class _Stream(dict):
    """The dict itself is a fast view of answers for one field epoch."""

    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.posts = _Posts(post)
        self.k = k
        self.capacity = capacity
        self.fields = fields = None if initial is None else initial.copy()
        self.direct = None if fields is None else fields.__getitem__
        self.log = log = {}

        def read(name):
            log[name] = value = fields[name]
            return value

        self.read = read
        self.by_name = defaultdict(set)
        self.probe = None
        self.epoch = object()
        self.stale = False
        self.budget = 0
        self.groups = {}
        self.last = None
        self.owner = OrderedDict()
        self.victims = []
        self.frequency = self.preferred = None

    def _unlink(self, group, x):
        del group.answers[x]
        size = len(group.answers)
        if not size:
            del self.groups[group.signature]
            for name in group.reads:
                affected = self.by_name[name]
                affected.remove(group)
                if not affected:
                    del self.by_name[name]
            if self.last is group:
                self.last = None
        elif group.peak >= 32 and 4 * size < group.peak:
            # A once large group can shrink to a handful of long-lived keys.
            group.answers = {k: v for k, v in group.answers.items()}
            group.peak = size

    def _store(self, x, old, value):
        group = self.last
        if group is None or group.reads != self.log:
            signature = frozenset(self.log.items())
            group = self.groups.get(signature)
            if group is None:
                group = self.groups[signature] = _Group(signature, self.log)
                for name in self.log:
                    self.by_name[name].add(group)
            self.last = group
        self.log.clear()
        group.epoch, group.valid = self.epoch, True
        group.answers[x] = value
        if len(group.answers) > group.peak:
            group.peak = len(group.answers)
        if old is not None and old is not group:
            self._unlink(old, x)
        self.owner[x] = group
        if len(self.owner) > self.capacity:
            victim, previous = self.owner.popitem(last=False)
            self._unlink(previous, victim)
            # Its fast view entry can still serve duplicates in this frame.
            self.victims.append(victim)

    def __missing__(self, x):
        old = self.owner.get(x)
        if old is not None:
            if old.epoch is not self.epoch:
                old.valid = all(self.fields[f] == v for f, v in old.signature)
                old.epoch = self.epoch
            if old.valid:
                value = old.answers[x]
                size = len(old.answers)
                if 1 < size <= self.budget:
                    self.update(old.answers)
                    self.budget -= size
                elif not self.stale:
                    self[x] = value
                return value

        keep = self.capacity and (self.preferred is None or x in self.preferred)
        if self.fields is None:
            raw = self.score(x)
        else:
            raw = self.score(x, self.read if keep else self.direct)
        value = self.posts[raw]
        if keep:
            self._store(x, old, value)
        if not self.stale:
            if keep or not self.capacity:
                self[x] = value
            elif self.frequency[x] > 1:
                # Share within this frame without displacing a better candidate.
                self[x] = value
                self.victims.append(x)
        return value

    def _scan(self, items):
        # Many different sources can still share a few post inputs.
        if self.fields is None:
            raw = map(self.score, items)
        else:
            raw = map(self.score, items, repeat(self.direct))
        head = tuple(islice(raw, 48))
        if len(set(head)) >= 42 and self.posts.keys().isdisjoint(head):
            transform = self.posts.post
        else:
            transform = self.posts.__getitem__
        return tuple(map(transform, chain(head, raw)))

    def _plan(self, counts):
        # Sort distinct frequencies, preferring residents on a tie. Moving
        # winners to the end protects them from FIFO eviction on new inserts.
        bins = defaultdict(list)
        for x, count in counts.items():
            if count > 1:
                bins[count, x in self.owner].append(x)
        preferred = set()
        for rank in sorted(bins, reverse=True):
            room = self.capacity - len(preferred)
            if not room:
                break
            winners = bins[rank][:room]
            preferred.update(winners)
            if rank[1]:
                for x in winners:
                    self.owner.move_to_end(x)
        self.frequency = counts
        self.preferred = preferred

    def _map(self, items):
        n = len(items)
        if n >= 64 and (n > self.capacity or items[0] not in self.owner):
            sample = _sample(items)
            if len(sample) >= 42 and self.owner.keys().isdisjoint(sample):
                if n > self.capacity:
                    return self._scan(items)
                # Give a scan that fits one slot to signal future reuse,
                # even if the next request permutes the keys.
                if self.probe is None or self.probe not in items:
                    if len(self.owner) == self.capacity:
                        x, group = self.owner.popitem(last=False)
                        self._unlink(group, x)
                        self.pop(x, None)
                    self.probe = items[n // 2]
                    return self._scan(items)
                self.probe = None
            if 0 < self.capacity < n and not all(x in self.owner for x in sample):
                counts = Counter(items)
                if len(counts) > self.capacity:
                    self._plan(counts)

        if self.stale and n * 8 < len(self):
            # Avoid sweeping a large, invalid view for a tiny request.
            self.budget = 0
            values = tuple(map(self.__missing__, items))
        else:
            if self.stale:
                self.clear()
                self.stale = False
            self.budget = n
            values = tuple(map(self.__getitem__, items))
        self.budget = 0
        self.frequency = self.preferred = None
        if not self.capacity or len(self.victims) * 4 > len(self):
            self.clear()
            self.stale = False
        else:
            for x in self.victims:
                self.pop(x, None)
        self.victims.clear()
        if len(self.owner) == self.capacity:
            self.probe = None
        return values

    def _replace(self, changes, n):
        # Remove just the affected entries if that is cheap. Otherwise
        # invalidate all group checks in O(1) and defer rebuilding the view.
        budget = min(n, len(self)) // 8
        sweep = False
        for name, value in changes.items():
            if self.fields[name] == value:
                continue
            self.fields[name] = value
            if sweep:
                continue
            affected = self.by_name.get(name)
            if not affected:
                continue
            if self.stale or len(affected) > budget:
                sweep = True
                continue
            for group in affected:
                budget -= len(group.answers)
                if budget < 0:
                    sweep = True
                    break
                group.epoch = None
                for x in group.answers:
                    self.pop(x, None)
        if sweep:
            self.epoch = object()
            self.stale = True

    def apply(self, items, changes):
        n = len(items)
        if changes:
            self._replace(changes, n)
        if not n:
            return ()

        k = self.k
        uniform = n == 1 or (
            n >= 64 and items[0] == items[-1] == items[n // 2]
            and items.count(items[0]) == n
        )
        if uniform:
            if k is not None:
                return tuple(range(k))
            ready = None if self.stale else self.get(items[0])
            if ready is not None:
                return (ready,) * n
            items = items[:1]

        values = self._map(items)
        if len(self.posts) > self.capacity:
            self.posts.clear()
        if k is None:
            return values * n if uniform else values
        if k == 1:
            return (values.index(max(values)),)
        positions = range(n)
        if 32 * k < n:
            return tuple(nlargest(k, positions, key=values.__getitem__))
        return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
