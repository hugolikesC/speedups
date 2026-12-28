"""Bounded online source caching and sampled admission for the second stage."""

from collections import defaultdict
from heapq import nlargest
from itertools import chain, filterfalse, islice, repeat


class _Post(dict):
    """Count misses by growth during a block. Hits use dict lookup directly."""

    def __init__(self, post):
        self.post = post
        self.remaining = 16
        self.misses = 0
        self.block = 16
        self.skip = 0

    def __missing__(self, raw):
        value = self.post(raw)
        self[raw] = value
        return value

    def batch(self, scores, count):
        # When off, send values straight from score to post. No intermediate
        # keys, validation, dict writes or hit counters on this path.
        if count <= self.skip:
            self.skip -= count
            return tuple(map(self.post, scores))
        if not self.skip and count < self.remaining:
            # Short fills can finish without a block transition or a list.
            before = len(self)
            values = tuple(map(self.__getitem__, scores))
            self.misses += len(self) - before
            self.remaining -= count
            return values

        out = []
        while count:
            if self.skip:
                n = min(self.skip, count)
                out.extend(map(self.post, islice(scores, n)))
                self.skip -= n
            else:
                n = min(self.remaining, count)
                before = len(self)
                out.extend(map(self.__getitem__, islice(scores, n)))
                self.misses += len(self) - before
                self.remaining -= n
                if not self.remaining:
                    if 2 * self.misses > self.block:
                        self.skip = 240
                        self.block = 16
                    else:
                        self.block = 128
                    self.remaining = self.block
                    self.misses = 0
            count -= n
        return tuple(out)

    def trim(self, capacity):
        # Release a generation at once with space for new insertions.
        if len(self) > capacity:
            recent = tuple(islice(reversed(self.items()), (capacity + 1) // 2))
            self.clear()
            self.update(reversed(recent))


def _tracked(keys, score, fields, users):
    def read(name):
        users[name].add(key)
        return fields[name]

    for key in keys:
        yield score(key, read)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if 12 * k < len(values):
        return tuple(nlargest(k, range(len(values)), key=values.__getitem__))
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.k = k
        self.capacity = capacity
        self.fields = None if initial is None else initial.copy()
        self.source = {}
        self.users = defaultdict(set)
        self.untracked = 0
        self.poster = _Post(post) if capacity else None
        self.last = self.values = self.reply = None

    def _change(self, changes):
        fields = self.fields
        if not self.capacity:
            fields.update(changes)
            return False
        affected = set()
        changed = False
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                changed = True
                affected.update(self.users.pop(name, ()))
        if not changed:
            return False
        if self.untracked:
            # No value made without read tracing may cross a real change.
            self.source.clear()
            self.untracked -= 1
            return True
        if not affected:
            return False
        if len(affected) == len(self.source):
            self.source.clear()
            self.users.clear()
            # A global invalidation may recur. Try three change intervals
            # with cheap plain reads, then resume exact tracking.
            self.untracked = 3
        else:
            for key in affected:
                del self.source[key]
            for group in self.users.values():
                group.difference_update(affected)
        return True

    def _fill(self, items):
        source = self.source
        unique = dict.fromkeys(items)
        keys = tuple(filterfalse(source.__contains__, unique)) if source else unique
        if keys:
            cap = self.capacity
            # A large miss batch can replace the source cache by itself.
            # Keep its first cap keys. Old hits still serve this frame.
            replace = 0 < cap < len(keys)
            if replace:
                self.users.clear()
            if self.fields is None:
                raw = map(self.score, keys)
            elif not cap or self.untracked or not self.fields:
                raw = map(self.score, keys, repeat(self.fields.__getitem__))
            elif replace:
                it = iter(keys)
                saved = _tracked(islice(it, cap), self.score, self.fields, self.users)
                transient = map(self.score, it, repeat(self.fields.__getitem__))
                raw = chain(saved, transient)
            else:
                raw = _tracked(keys, self.score, self.fields, self.users)
            poster = self.poster if cap else _Post(self.post)
            new = poster.batch(raw, len(keys))
            if cap:
                poster.trim(cap)
                if replace:
                    self.source = dict(zip(islice(keys, cap), new))
            if len(keys) == len(items):
                # Every position was a first occurrence, in insertion order.
                if cap and not replace:
                    source.update(zip(keys, new))
                return new
            source.update(zip(keys, new))
        return tuple(map(source.__getitem__, items))

    def apply(self, items, changes):
        invalid = changes and self._change(changes)
        if not items:
            if invalid:
                self.last = self.values = self.reply = None
            return ()
        if not invalid and items == self.last:
            return self.reply

        if self.source and not invalid:
            try:
                values = tuple(map(self.source.__getitem__, items))
            except KeyError:
                values = self._fill(items)
        else:
            values = self._fill(items)

        cap = self.capacity
        if not cap:
            self.source.clear()
        elif len(self.source) > cap:
            # Keep a suffix of the current request, including the whole
            # request if it fits. Reclaim the evicted keys' dependency edges.
            self.source = dict(zip(items[-cap:], values[-cap:]))
            if self.users:
                kept = set(self.source)
                for group in self.users.values():
                    group.intersection_update(kept)

        if self.k is None:
            answer = values
        elif values == self.values:
            answer = self.reply
        else:
            answer = _rank(values, self.k)

        if len(items) <= cap:
            self.last, self.values, self.reply = items, values, answer
        else:
            self.last = self.values = self.reply = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
