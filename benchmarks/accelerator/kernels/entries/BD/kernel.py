"""Adaptive mapping with bounded cross-frame admission and exact watched reads."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice, repeat


def _trim(table, limit):
    """Discard this frame's overflow, preserving the original insertion order."""
    extra = len(table) - limit
    if extra <= 0:
        return
    if extra > limit:
        # Drop the oversized backing table too.
        keep = dict(islice(table.items(), limit))
        table.clear()
        table.update(keep)
    else:
        for _ in range(extra):
            table.popitem()


class _Post(dict):
    __slots__ = ("compute",)

    def __init__(self, post):
        self.compute = post

    def __missing__(self, raw):
        result = self.compute(raw)
        self[raw] = result
        return result


class _Answers(dict):
    __slots__ = ("score", "posts", "limit", "fields", "uses", "users")

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.posts = _Post(post)
        self.limit = capacity
        self.fields = None if initial is None else initial.copy()
        self.uses = {}
        self.users = defaultdict(set)

    def __missing__(self, key):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        elif len(self) >= self.limit:
            # Insertions beyond the first limit keys live only in this frame.
            raw = self.score(key, fields.__getitem__)
        else:
            used = set()

            def read(name):
                used.add(name)
                return fields[name]

            raw = self.score(key, read)
            if used:
                self.uses[key] = used
                for name in used:
                    self.users[name].add(key)
        value = self.posts[raw]
        self[key] = value
        return value

    def replace(self, changes):
        fields = self.fields
        for name, value in changes.items():
            if fields[name] == value:
                continue
            fields[name] = value
            for key in self.users.pop(name, ()):
                del self[key]
                for other in self.uses.pop(key):
                    if other != name:
                        self.users[other].remove(key)

    def restart(self):
        self.clear()
        self.users.clear()
        self.uses.clear()
        self.posts.clear()


def _sample(items, table):
    # Three short consecutive spans avoid sampling only one phase of a stride.
    n = len(items)
    if n > 24:
        m = n // 2
        sample = items[:8] + items[m - 4:m + 4] + items[-8:]
    else:
        sample = items
    keys = set(sample)
    repeated = 4 * len(keys) <= 3 * len(sample)
    overlap = bool(table) and 4 * len(table.keys() & keys) >= len(keys)
    return repeated, overlap


def _direct(table, items, repeated, reuse_post, admit=False):
    keys = dict.fromkeys(items) if repeated else items
    if table.fields is None:
        raw = map(table.score, keys)
    else:
        raw = map(table.score, keys, repeat(table.fields.__getitem__))
    posts = table.posts
    if admit and not reuse_post:
        # On a plain cold scan, many different keys may still yield the same
        # post input. Inspect scores already computed, never call twice to sample.
        raw = tuple(raw)
        similar, known = _sample(raw, posts)
        reuse_post = similar or known
    if reuse_post:
        before = len(posts)
        final = tuple(map(posts.__getitem__, raw))
        hits = len(keys) - (len(posts) - before)
        reuse_post = 2 * hits >= len(keys)
        _trim(posts, table.limit)
    else:
        final = tuple(map(posts.compute, raw))
    if admit:
        # Plain streams need no dependency traces. Bulk-fill vacant slots
        # without crossing the retention limit, even for a huge source frame.
        count = min(len(keys), table.limit - len(table))
        table.update(zip(islice(keys, count), final))
    if repeated:
        by_key = dict(zip(keys, final))
        final = tuple(map(by_key.__getitem__, items))
    return final, reuse_post


class _Stream:
    __slots__ = ("_answers", "_k", "_hot", "_cold", "_debt", "_share_post", "_recent")

    def __init__(self, score, post, initial, k, capacity):
        self._answers = _Answers(score, post, initial, capacity)
        self._k = k
        self._hot = self._cold = self._debt = 0
        self._share_post = False
        self._recent = None

    def _values(self, items):
        table = self._answers
        cap = table.limit
        if not cap:
            repeated, _ = _sample(items, table)
            return _direct(table, items, repeated, False)[0], False

        if self._hot >= 2 and table:
            repeated, overlap = False, True
        else:
            repeated, overlap = _sample(items, table)

        # Protect admitted keys across a scan, even if a second, disjoint
        # scan intervenes. Never restart just because one frame overflows.
        budget = 3 * cap
        if not overlap and self._cold >= 3 and self._debt >= budget:
            self._recent = None
            table.restart()
            self._cold = self._debt = 0
            self._share_post = False

        before = len(table)
        learn = before < cap and self._debt < cap
        if overlap or (learn and (table.fields is not None or repeated)):
            # On a large, apparently novel watched frame, admit a prefix and
            # evaluate the remainder without building a temporary source map.
            span = len(items)
            if not (overlap or repeated) and span > 4 * (cap - before):
                span = cap - before
            old_posts = len(table.posts)
            values = tuple(map(table.__getitem__, items[:span]))
            misses = len(table) - before
            hits = span - misses
            fits = len(table) <= cap
            if misses:
                post_hits = misses - (len(table.posts) - old_posts)
                self._share_post = 2 * post_hits >= misses
                _trim(table.posts, cap)
                _trim(table, cap)
            if overlap and 4 * hits >= span:
                self._hot = 1 if misses else min(2, self._hot + 1)
                self._cold = self._debt = 0
                return values, fits
            charge = misses
            if span < len(items):
                tail, self._share_post = _direct(table, items[span:], False, self._share_post)
                values += tail
                charge += len(tail)
                fits = False
        else:
            values, self._share_post = _direct(table, items, repeated, self._share_post, learn)
            fits = learn and before + len(items) <= cap
            charge = len(items)

        self._hot = 0
        self._cold = min(3, self._cold + 1)
        self._debt = min(budget, self._debt + charge)
        return values, fits

    def apply(self, items, changes):
        if changes:
            before = len(self._answers)
            self._answers.replace(changes)
            if len(self._answers) != before:
                self._recent = None
        if not items:
            return ()
        if self._recent is not None and self._recent[0] == items:
            self._cold = self._debt = 0
            self._hot = 1
            return self._recent[1]

        values, fits = self._values(items)
        k = self._k
        n = len(items)
        if k is None:
            result = values
        elif k == 1:
            result = (values.index(max(values)),)
        elif 24 * k <= n:
            result = tuple(nlargest(k, range(n), key=values.__getitem__))
        else:
            result = tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])
        # A bypassed scan cannot evict a fully represented ordered reply.
        if fits and n <= self._answers.limit:
            self._recent = items, result
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
