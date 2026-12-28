"""Bounded online mapping and ranking with exact conditional subscriptions."""

from collections import defaultdict
from itertools import islice


class _Trace(dict):
    """One invocation's read set. Repeated reads hit the dictionary directly."""

    def __init__(self, fields):
        self.fields = fields

    def __missing__(self, name):
        self[name] = value = self.fields[name]
        return value


class _Values(dict):
    """A hit returns the final transformed value without checking field versions."""

    def __init__(self, score, post, initial):
        self.score = score
        self.post = post
        self.transformed = {}
        self.fields = None if initial is None else initial.copy()
        self.trace = _Trace(self.fields)
        self.read = self.trace.__getitem__
        self.paths = {}
        self.users = defaultdict(set)

    def change(self, changes):
        if not self.users:
            self.fields.update(changes)
            return ()
        victims = None
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                readers = self.users.get(name)
                if readers:
                    if victims is None:
                        victims = readers.copy()
                    else:
                        victims.update(readers)
        return victims or ()

    def detach(self, key):
        for name in self.paths.pop(key, ()):
            group = self.users[name]
            group.remove(key)
            if not group:
                del self.users[name]

    def discard(self, key):
        del self[key]
        if self.paths:
            self.detach(key)

    def transform(self, raw):
        value = self.transformed.get(raw)
        if value is None:
            self.transformed[raw] = value = self.post(raw)
        return value

    def refresh(self, key):
        if self.fields is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.read)
            path = tuple(self.trace)
            self.trace.clear()
            # Re-evaluating the same route needs no subscription changes.
            if self.paths.get(key, ()) != path:
                self.detach(key)
                if path:
                    self.paths[key] = path
                    for name in path:
                        self.users[name].add(key)
        self[key] = value = self.transform(raw)
        return value

    __missing__ = refresh

    def temporary(self, key):
        if self.fields is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.fields.__getitem__)
        return self.transform(raw)


def _render(values, items, k):
    scores = tuple(map(values.__getitem__, items))
    if k is None:
        return scores
    if k == 1:
        return (scores.index(max(scores)),)
    return tuple(sorted(range(len(items)), key=scores.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial)
        self.k = k
        self.capacity = capacity
        self.items = self.reply = self.positions = None

    def _new_order(self, items):
        self.items = self.reply = self.positions = None
        values, cap = self.values, self.capacity
        if len(items) <= cap and cap:
            reply = _render(values, items, self.k)
            if len(values) > cap:
                for key in values.keys() - set(items):
                    values.discard(key)
            self.items, self.reply = items, reply
            return reply

        # Protect hits first. Extra distinct keys live in this frame only.
        working = dict.fromkeys(items)
        if len(values) + len(working) > cap and values:
            for key in values.keys() - working.keys():
                values.discard(key)
        for key in working:
            if len(values) < cap or key in values:
                working[key] = values[key]
            else:
                working[key] = values.temporary(key)
        return _render(working, items, self.k)

    def _same_order(self, dirty):
        values, items, previous = self.values, self.items, self.reply
        if self.positions is None:
            positions = defaultdict(list)
            for i, key in enumerate(items):
                positions[key].append(i)
            self.positions = positions

        k = self.k
        if k is not None:
            last = previous[-1]
            cut = values[items[last]]
        updates = []
        for key in dirty:
            indices = self.positions.get(key)
            if not indices:
                values.discard(key)
                continue
            old = values[key]
            new = values.refresh(key)
            if old == new:
                continue
            if k is None:
                updates.append((indices, new))
            elif old > cut or new > cut or (max(old, new) == cut and indices[0] <= last):
                updates.append((indices, new))

        if not updates:
            return previous
        if k is None:
            patched = list(previous)
            for indices, value in updates:
                for i in indices:
                    patched[i] = value
            return tuple(patched)

        # A candidate outside the old winners must cross the old boundary.
        # Try a small repair first, then certify the new kth position.
        if 4 * k < len(items):
            candidates = set(previous)
            for indices, new in updates:
                if new >= cut:
                    candidates.update(indices[:k])
                    if 3 * len(candidates) > len(items):
                        break
            else:
                order = sorted(candidates)
                order.sort(key=lambda i: values[items[i]], reverse=True)
                pos = order[k - 1]
                value = values[items[pos]]
                if value > cut or (value == cut and pos <= last):
                    return tuple(order[:k])
        return _render(values, items, k)

    def apply(self, items, changes):
        values, cap = self.values, self.capacity
        dirty = values.change(changes) if changes else ()
        if items == self.items:
            if not dirty:
                return self.reply
            reply = self.reply = self._same_order(dirty)
        else:
            # Leave old edges in place during this batch. A demanded key can
            # retain them when its path is unchanged, even after a reorder.
            for key in dirty:
                del values[key]
            reply = self._new_order(items)
            for key in dirty:
                if key not in values:
                    values.detach(key)

        posts = values.transformed
        if len(posts) > cap:
            if cap:
                recent = tuple(islice(reversed(posts), cap - cap // 4))
                values.transformed = {x: posts[x] for x in reversed(recent)}
            else:
                posts.clear()
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
