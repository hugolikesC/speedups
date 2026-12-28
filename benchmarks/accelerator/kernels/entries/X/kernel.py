"""Online projection with dependency guards and ordered result reuse."""

from collections import defaultdict
from itertools import islice, repeat
from operator import itemgetter


def _gather(mapping, keys):
    # itemgetter makes the ordered tuple directly for two or more keys.
    if len(keys) > 1:
        return itemgetter(*keys)(mapping)
    return (mapping[keys[0]],) if keys else ()


def _rank(values, k):
    if k is None:
        return values
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 8 * k <= n:
        # For a coarse projection one level can fill an entire small page.
        high = max(values)
        if values.count(high) >= k:
            top = []
            pos = -1
            for _ in range(k):
                pos = values.index(high, pos + 1)
                top.append(pos)
            return tuple(top)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def _bulk(items, keys, score, post, fields):
    """Frame-local sharing when the distinct inputs exceed the cache."""
    if fields is None:
        raw = tuple(map(score, keys))
    else:
        raw = tuple(map(score, keys, repeat(fields.__getitem__)))
    unique = dict.fromkeys(raw)
    if len(raw) == len(unique):
        values = tuple(map(post, raw))
    else:
        values = _gather(dict(zip(unique, map(post, unique))), raw)
    if len(keys) == len(items):
        return values
    return _gather(dict(zip(keys, values)), items)


class _Memo(dict):
    def __init__(self, compute, posts=None):
        super().__init__()
        self.compute = compute
        self.posts = posts

    def __missing__(self, key):
        value = self.compute(key)
        if self.posts is not None:
            value = self.posts[value]
        self[key] = value
        return value


class _Watched(dict):
    def __init__(self, score, posts, fields):
        super().__init__()
        self.score = score
        self.posts = posts
        self.fields = fields
        self.users = defaultdict(set)
        self.traces = {}
        seen = self.seen = set()

        def read(name):
            seen.add(name)
            return fields[name]

        self.read = read

    def affected(self, changes):
        dirty = set()
        for name, value in changes.items():
            if value != self.fields[name]:
                self.fields[name] = value
                dirty.update(self.users.get(name, ()))
        return dirty

    def _unlink(self, key):
        for name in self.traces.pop(key, ()):
            self.users[name].remove(key)

    def discard(self, key):
        self._unlink(key)
        del self[key]

    def refresh(self, key):
        raw = self.score(key, self.read)
        seen = self.seen
        old = self.traces.get(key)
        if (seen or old) and seen != old:
            if old:
                self._unlink(key)
            if seen:
                self.traces[key] = seen.copy()
                for name in seen:
                    self.users[name].add(key)
        seen.clear()
        value = self[key] = self.posts[raw]
        return value

    __missing__ = refresh


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post = score, post
        self.k, self.capacity = k, capacity
        self.fields = None if initial is None else initial.copy()
        if not capacity:
            return
        posts = self.posts = _Memo(post)
        if initial is None:
            self.memo = _Memo(score, posts)
        else:
            self.memo = _Watched(score, posts, self.fields)
        self.order = self.first = self.vector = self.reply = None

    def _trim_posts(self):
        posts = self.posts
        if len(posts) > self.capacity:
            # Drop a block at once to amortize replacement on gradual drift.
            keep = (self.capacity + 1) // 2
            recent = dict(islice(posts.items(), len(posts) - keep, None))
            posts.clear()
            posts.update(recent)

    def _repair(self, dirty):
        """Refresh all affected traces, even when the projected page survives."""
        memo = self.memo
        if self.first is None:
            if self.k is None:
                self.first = dict.fromkeys(self.order, 0)
            else:
                self.first = dict(zip(reversed(self.order), reversed(range(len(self.order)))))
        if self.k is not None:
            last = self.reply[-1]
            cutoff = memo[self.order[last]]
        changed = False
        for key in dirty:
            first = self.first.get(key)
            if first is None:
                memo.discard(key)
                continue
            before = memo[key]
            after = memo.refresh(key)
            if before != after and not changed:
                if self.k is None:
                    changed = True
                else:
                    best = max(before, after)
                    changed = best > cutoff or (best == cutoff and first <= last)
        self._trim_posts()
        return changed

    def apply(self, items, changes):
        cap = self.capacity
        if not cap:
            if changes:
                self.fields.update(changes)
            values = _bulk(items, dict.fromkeys(items), self.score, self.post, self.fields)
            return _rank(values, self.k)
        memo = self.memo
        dirty = memo.affected(changes) if changes else ()
        same = self.order == items
        if same:
            if not dirty or not self._repair(dirty):
                return self.reply
            dirty = ()
        else:
            self.first = None
            self.order = None

        retained = items
        if len(items) > cap:
            # Keep partial hits near the capacity limit. If fewer than half
            # the distinct keys can fit, avoid logging temporary reads.
            self.reply = self.vector = None
            keys = dict.fromkeys(items)
            if len(keys) > 2 * cap:
                for key in dirty:
                    memo.discard(key)
                values = _bulk(items, keys, self.score, self.post, self.fields)
                return _rank(values, self.k)
            retained = tuple(islice(keys, cap))

        # Preserve old dependency sets through a reorder. A demanded miss
        # often reads the same fields again and needs no index maintenance.
        for key in dirty:
            del memo[key]
        values = _gather(memo, items)
        for key in dirty:
            if key not in memo:
                memo._unlink(key)
        if len(memo) > cap:
            for key in memo.keys() - retained:
                if self.fields is None:
                    del memo[key]
                else:
                    memo.discard(key)
        self._trim_posts()
        # A saved vector witnesses the reply. Below-cutoff repairs may have
        # changed discarded scores, but that vector still ranks to this reply.
        result = self.reply if self.vector == values else _rank(values, self.k)
        if cap and len(items) <= cap:
            self.order, self.vector, self.reply = items, values, result
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
