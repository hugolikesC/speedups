"""Job-local value reuse with selective repair of an unchanged request."""

from collections import defaultdict
from heapq import nlargest


class _Values(dict):
    __slots__ = ("score", "post", "fields", "users", "outputs", "key")

    def __init__(self, score, post, initial):
        self.score = score
        self.post = post
        self.fields = dict(initial)
        self.users = defaultdict(set)
        self.outputs = {}

    def read(self, name):
        self.users[name].add(self.key)
        return self.fields[name]

    def __missing__(self, key):
        if self.fields:
            self.key = key
            raw = self.score(key, self.read)
        else:
            raw = self.score(key)
        value = self.outputs.get(raw)
        if value is None:
            value = self.outputs[raw] = self.post(raw)
        self[key] = value
        return value

    def replace(self, changes):
        # Drain a field's users only on an effective change to that field.
        # Links from abandoned branches can cause an extra miss, never a hit.
        dirty = None
        for name, value in changes:
            if self.fields[name] != value:
                self.fields[name] = value
                keys = self.users.pop(name, None)
                if keys:
                    if dirty is None:
                        dirty = keys
                    else:
                        dirty.update(keys)
        return dirty


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _once(score, post, initial, changes, items):
    # One frame never needs subscriptions or a persistent score index.
    unique = dict.fromkeys(items) if len(items) >= 16 else None
    if unique and 2 * len(unique) > len(items):
        unique = None
    keys = unique if unique else items
    if initial:
        fields = dict(initial)
        fields.update(changes)
        results = (post(score(x, fields.__getitem__)) for x in keys)
    else:
        results = map(post, map(score, keys))
    if not unique:
        return tuple(results)
    # Replace existing values without changing the dictionary's key order.
    for x, value in zip(unique, results):
        unique[x] = value
    return tuple(map(unique.__getitem__, items))


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        values = _once(score, post, initial, *frames[0])
        return (_rank(values, k) if k else values,)

    cache = _Values(score, post, initial)
    lookup = cache.__getitem__
    answers = []
    previous = members = None
    cutoff = None
    for changes, items in frames:
        dirty = cache.replace(changes) if changes else None
        if items == previous:
            if not dirty:
                answers.append(reply)
                continue
            # Before the first layout change, every cached key is active.
            if not one_layout and members is None:
                members = set(items)
            rebuild = reorder = False
            for key in dirty:
                old = cache.pop(key, None)
                if rebuild or (members is not None and key not in members):
                    continue
                new = cache[key]
                if new == old:
                    continue
                if not k:
                    rebuild = True
                elif old > cutoff and new > cutoff:
                    reorder = True
                elif old >= cutoff or new >= cutoff:
                    rebuild = True
            if not rebuild:
                if reorder:
                    # All strictly higher positions still win. Resolve fresh
                    # ties by original position, not the previous rank order.
                    reply = tuple(sorted(reply, key=lambda i: (-cache[items[i]], i)))
                answers.append(reply)
                continue
        else:
            one_layout = not answers
            members = None
            if dirty:
                for key in dirty:
                    cache.pop(key, None)
            previous = items

        values = tuple(map(lookup, items))
        if k:
            reply = _rank(values, k)
            cutoff = values[reply[-1]]
            del values
        else:
            reply = values
        answers.append(reply)
    return tuple(answers)
