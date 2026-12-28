"""A portable checked stream that delays building its key and read indexes.

Private backend of IntegerProgram. Construction receives already checked
callbacks, a closed private field snapshot, k and capacity. The outer program
owns reset, verification and the reentry guard.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import islice

from ._integers import IntegerStats, _direct, _integer, _order, _validate, _watched


def _rank(values, k):
    if k is None:
        return values
    if 1 < k and 12*k < len(values):
        # nlargest preserves input order on ties.
        from heapq import nlargest
        return tuple(nlargest(k, range(len(values)), key=values.__getitem__))
    return _order(values, k)


def _intersects(saved, items):
    if 4*len(saved) < len(items):
        return False
    if len(saved) > len(items):
        saved, items = items, saved
    sample = set(saved[:8])
    return 2*len(sample.intersection(items)) >= len(sample)


def _unlikely(bank, items):
    sample = items[::max(1, len(items)//16)]
    return 3*sum(map(bank.__contains__, sample)) < len(sample)


class _Posts(dict):
    """Independent raw-score cache. Its answers never depend on fields."""

    def __init__(self, post, capacity):
        self.post, self.capacity = post, capacity
        self.calls = 0

    def __missing__(self, raw):
        value = _integer(self.post(raw))
        if len(self) == self.capacity:
            self.clear()
        self[raw] = value
        self.calls += 1
        return value


class _Bank(dict):
    """Final answers, optionally subscribed to fields since the last refresh."""

    def __init__(self, score, post, fields, capacity, track):
        self.score, self.fields = score, fields
        self.posts = _Posts(post, capacity)
        self.users = defaultdict(set) if track else None
        self.seen = set() if track else None

    def __missing__(self, item):
        if self.fields is None:
            raw = _integer(self.score(item))
        else:
            if self.seen is not None:
                self.seen.add(item)
            raw = _watched(self.score, item, self.fields, self.users)
        final = self[item] = self.posts[raw]
        return final

    def invalidate(self, changed):
        if self.users is None:
            # Saved prefixes and all later untracked fills have no read proof.
            # None can cross the first effective edit, even on the same keys.
            self.clear()
            self.users = defaultdict(set)
            self.seen = set()
            return True
        before = len(self)
        for name in changed:
            for key in self.users.pop(name, ()):
                self.pop(key, None)
        return len(self) != before

    def compact(self, items, capacity):
        # Include old reverse links in the budget. Retain every key of a
        # complete saved frame. On a wider frame prefer distinct current keys.
        if len(self if self.seen is None else self.seen) <= capacity:
            return
        if len(self) <= capacity:
            kept = set(self)  # only stale subscriptions caused the overflow
        else:
            kept = set(items[:capacity])
            if len(items) > capacity and len(kept) < capacity:
                kept = set(islice(dict.fromkeys(items), capacity))
            active = {x: self[x] for x in kept}
            self.clear()
            self.update(active)
        if self.users is not None:
            self.seen = kept
            live = defaultdict(set)
            for field, group in self.users.items():
                if surviving := group & kept:
                    live[field] = surviving
            self.users = live


class Deferred:
    """Delayed source admission, then optional selective invalidation."""

    __slots__ = ("score", "post", "fields", "k", "cap", "adaptive", "stats",
                 "_keys", "_values", "_reply", "_bank", "_pending", "_cold")

    def __init__(self, score, post, initial, k, capacity, adaptive=True):
        self.score, self.post, self.fields = score, post, initial
        self.k, self.cap, self.adaptive = k, capacity, adaptive
        self.clear()

    def clear(self):
        """Forget all derived data and counters. Keep the committed fields."""
        self._keys = self._values = self._reply = self._bank = None
        self._pending = None if self.fields is None or not self.cap else {}
        self._cold = 0
        self.stats = IntegerStats()

    def _bulk(self, items, fields):
        # An uncertain duplicate guess only influences the route.
        n = len(items)
        if n >= 32 and items.count(items[0]) >= 3:
            keys = tuple(dict.fromkeys(items))
            values = _direct(self.score, self.post, keys, fields, None)
            by_key = dict(zip(keys, values))
            return tuple(map(by_key.__getitem__, items)), len(keys)
        return _direct(self.score, self.post, items, fields, None), n

    def _evaluate(self, items, fields, edits):
        n = len(items)
        if not self.cap:
            reply = _direct(self.score, self.post, items, fields, self.k)
            return reply, IntegerStats(n, n, n, "direct")

        # Changes on empty or bypassed frames still commit. Compare subsequent
        # reads with the state of the last admitted frame, allowing reversions.
        pending = self._pending
        if edits:
            for name, value in edits.items():
                if pending.setdefault(name, self.fields[name]) == value:
                    del pending[name]
        if not n:
            return (), IntegerStats(0, 0, 0, "direct" if self.adaptive else "reuse")

        same = self._reply is not None and items == self._keys
        if same and not pending:
            self._cold = 0
            return self._reply, IntegerStats(n, 0, 0, "replay")

        bank = self._bank
        if bank is not None:
            if self.adaptive and not same and _unlikely(bank, items):
                # A short detour leaves both the old proof and the original
                # replay candidate intact. Drop them after three cold frames.
                if self._cold < 2:
                    values, calls = self._bulk(items, fields)
                    self._cold += 1
                    strategy = "direct" if calls == n else "reuse"
                    return _rank(values, self.k), IntegerStats(n, calls, calls, strategy)
                self._bank = bank = None
            else:
                bank.fields = fields
                if pending and not bank.invalidate(pending) and same:
                    pending.clear()
                    self._cold = 0
                    return self._reply, IntegerStats(n, 0, 0, "replay")
        else:
            overlap = self._keys is not None and (same or _intersects(self._keys, items))
            if not self.adaptive or overlap or (n >= 32 and self._cold >= 3):
                track = fields is not None and (not self.adaptive or bool(pending))
                self._bank = bank = _Bank(self.score, self.post, fields, self.cap, track)
                if overlap and not pending:
                    bank.update(zip(self._keys, self._values))

        if bank is None:
            values, calls = self._bulk(items, fields)
            posts = calls
            strategy = "direct" if calls == n else "reuse"
            self._cold = min(3, self._cold + 1)
        else:
            before = len(bank)
            bank.posts.calls = 0
            values = tuple(map(bank.__getitem__, items))
            if len(values) != n:
                raise RuntimeError("callback raised StopIteration")
            calls = len(bank) - before
            posts = bank.posts.calls
            bank.compact(items, self.cap)
            self._cold = 0
            strategy = "reuse"

        if self.k is not None and self._reply is not None and values == self._values:
            reply = self._reply
        else:
            reply = _rank(values, self.k)
        if n <= self.cap:
            self._keys, self._values, self._reply = items, values, reply
        elif bank is None:
            self._keys, self._values = items[:self.cap], values[:self.cap]
            self._reply = None
        else:
            self._keys = self._values = self._reply = None
        if pending:
            pending.clear()
        return reply, IntegerStats(n, calls, posts, strategy)

    def apply(self, items, changes):
        """Complete one checked frame. Failure may discard uncommitted caches."""
        edits = _validate(items, changes, self.fields, self.k, self._keys)
        fields = self.fields | edits if edits else self.fields
        prior = self.stats
        try:
            reply, stats = self._evaluate(items, fields, edits)
        except BaseException:
            self.clear()
            self.stats = prior
            raise
        self.fields, self.stats = fields, stats
        return reply
