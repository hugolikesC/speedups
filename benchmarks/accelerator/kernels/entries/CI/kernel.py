"""Bounded online memoization with shared, lazily checked read signatures."""

from collections import OrderedDict
from heapq import nlargest


class _Guard:
    __slots__ = ("pairs", "epoch", "valid", "users")

    def __init__(self, pairs, epoch):
        self.pairs = pairs
        self.epoch = epoch
        self.valid = True
        self.users = 0

    def matches(self, fields, epoch):
        if self.epoch is not epoch:
            for name, value in self.pairs:
                if fields[name] != value:
                    self.valid = False
                    break
            else:
                self.valid = True
            self.epoch = epoch
        return self.valid


def _reply(items, values, k):
    result = tuple(map(values.__getitem__, items))
    if k is None:
        return result
    if k == 1:
        return (result.index(max(result)),)
    positions = range(len(items))
    if k * 16 < len(items):
        return tuple(nlargest(k, positions, key=result.__getitem__))
    return tuple(sorted(positions, key=result.__getitem__, reverse=True)[:k])


class _Layout:
    __slots__ = ("items", "values", "members", "answer", "epoch", "promoted")

    def __init__(self, items, values, members, answer, epoch):
        self.items = items
        self.values = values
        self.members = members
        self.answer = answer
        self.epoch = epoch
        self.promoted = False


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.cap = capacity
        self.epoch = object()
        self.guards = {}
        self.hot = OrderedDict()
        self.trial = OrderedDict()
        self.posts = OrderedDict()
        self.layout = None

        if self.fields is not None:
            fields = self.fields
            seen = {}

            def read(name):
                value = fields[name]
                seen[name] = value
                return value

            self.read = read
            self.seen = seen

    def _finish(self, raw):
        posts = self.posts
        value = posts.get(raw)
        if value is None:
            value = posts[raw] = self.post(raw)
        else:
            posts.move_to_end(raw)
        return value

    def _trim_posts(self):
        # During the frame, even overflowing post results can be shared.
        cache = self.posts
        if len(cache) > 2 * self.cap:
            # Release the large temporary dictionary after a wide sweep.
            tail = []
            for key in reversed(cache):
                tail.append((key, cache[key]))
                if len(tail) == self.cap:
                    break
            self.posts = OrderedDict(reversed(tail))
        else:
            while len(cache) > self.cap:
                cache.popitem(last=False)

    def _learn(self, key):
        guard = None
        if self.fields is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.read)
            if self.seen:
                signature = frozenset(self.seen.items())
                self.seen.clear()
                guard = self.guards.get(signature)
                if guard is None:
                    guard = self.guards[signature] = _Guard(signature, self.epoch)
                else:
                    # This actual read trace witnesses the entire signature.
                    guard.epoch = self.epoch
                    guard.valid = True
                guard.users += 1
        return self._finish(raw), guard

    def _release(self, guard):
        if guard is not None:
            guard.users -= 1
            if not guard.users:
                del self.guards[guard.pairs]

    def _balance(self):
        while len(self.hot) > self.cap // 2:
            key, entry = self.hot.popitem(last=False)
            self.trial[key] = entry

    def _repeat(self, plan):
        # A repeated ordered frame also supplies a second touch, even when
        # all its values can be returned immediately.
        if not plan.promoted:
            for key in plan.values:
                entry = self.trial.pop(key, None)
                if entry is not None:
                    self.hot[key] = entry
                else:
                    self.hot.move_to_end(key)
            self._balance()
            plan.promoted = True

        if plan.epoch is self.epoch:
            return plan.answer
        plan.epoch = self.epoch
        dirty = [g for g in plan.members if not g.matches(self.fields, self.epoch)]
        if not dirty:
            return plan.answer

        rebuild = False
        if self.k is not None:
            cutoff = plan.values[plan.items[plan.answer[-1]]]
        for group in dirty:
            for key in plan.members.pop(group):
                previous = plan.values[key]
                self._release(group)
                bank = self.hot if key in self.hot else self.trial
                value, guard = bank[key] = self._learn(key)
                if guard is not None:
                    plan.members.setdefault(guard, []).append(key)
                if value != previous:
                    plan.values[key] = value
                    # Ties at the old cutoff conservatively trigger ranking.
                    if self.k is None or value >= cutoff or previous >= cutoff:
                        rebuild = True
        self._trim_posts()
        if rebuild:
            plan.answer = _reply(plan.items, plan.values, self.k)
        return plan.answer

    def _fresh(self, items):
        # Resolve each unique key once. Evictions happen AFTER all old keys
        # have had their chance to hit, regardless of their positions.
        previous = self.layout
        values = dict.fromkeys(items)
        hot, trial = self.hot, self.trial
        budget = self.cap - len(hot)
        small = len(values) <= self.cap // 2
        retain = len(items) <= self.cap
        members = {}
        fields = self.fields
        direct_read = None if fields is None else fields.__getitem__
        score = self.score

        for key in values:
            entry = hot.get(key)
            if entry is not None:
                hot.move_to_end(key)
                bank = hot
            else:
                entry = trial.pop(key, None)
                if entry is not None:
                    bank = hot
                    hot[key] = entry
                elif budget:
                    budget -= 1
                    # A small first visit can seed vacant protected slots.
                    bank = hot if small and len(hot) < self.cap // 2 else trial
                else:
                    retain = False
                    raw = score(key) if fields is None else score(key, direct_read)
                    values[key] = self._finish(raw)
                    continue
            if entry is None:
                entry = bank[key] = self._learn(key)
            else:
                guard = entry[1]
                if guard is not None and not guard.matches(fields, self.epoch):
                    self._release(guard)
                    entry = bank[key] = self._learn(key)
            value, guard = entry
            values[key] = value
            if retain and guard is not None:
                members.setdefault(guard, []).append(key)

        self._balance()
        while len(hot) + len(trial) > self.cap:
            key, (_, guard) = trial.popitem(last=False)
            self._release(guard)
            if key in values:
                retain = False
        self._trim_posts()
        answer = _reply(items, values, self.k)
        if retain:
            self.layout = _Layout(items, values, members, answer, self.epoch)
        elif previous is not None and len(previous.values) <= len(hot) and all(
                x in hot and x not in values for x in previous.values):
            # An oversized detour need not evict a small layout. Its members
            # still own the very same guarded entries. Validate on return.
            self.layout = previous
        else:
            self.layout = None
        return answer

    def _uncached(self, items):
        values = dict.fromkeys(items)
        posts = {}
        read = None if self.fields is None else self.fields.__getitem__
        score, post = self.score, self.post
        for key in values:
            raw = score(key) if read is None else score(key, read)
            value = posts.get(raw)
            if value is None:
                value = posts[raw] = post(raw)
            values[key] = value
        return _reply(items, values, self.k)

    def apply(self, items, changes):
        fields = self.fields
        if changes:
            changed = False
            for name, value in changes.items():
                if fields[name] != value:
                    fields[name] = value
                    changed = True
            if changed:
                self.epoch = object()
        if not items:
            return ()
        if not self.cap:
            return self._uncached(items)
        plan = self.layout
        if plan is not None and plan.items == items:
            return self._repeat(plan)
        return self._fresh(items)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
