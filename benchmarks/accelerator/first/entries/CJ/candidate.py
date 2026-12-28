"""Batch-local sharing with selective invalidation and an exact rank boundary."""

from collections import defaultdict
from functools import cache


def _answer(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if 8 * k <= len(values):
        peak = max(values)
        if values.count(peak) >= k:
            # The searches cover disjoint ranges, including on long ties.
            winners = []
            i = -1
            for _ in range(k):
                i = values.index(peak, i + 1)
                winners.append(i)
            return tuple(winners)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _once(score, post, k, initial, frame):
    changes, items = frame
    if initial:
        fields = dict(initial)
        fields.update(changes)

        def evaluate(x):
            return score(x, fields.__getitem__)
    else:
        evaluate = score
    if len(items) < 32:
        return _answer(tuple(map(post, map(evaluate, items))), k)
    # These samples decide only whether sharing is worth trying. Every
    # score used to make the second decision contributes to this answer.
    if len(set(items[:32])) <= 24:
        evaluate = cache(evaluate) if initial else cache(lambda x: score(x))
    raw = tuple(map(evaluate, items))
    finish = cache(lambda x: post(x)) if len(set(raw[:32])) <= 24 else post
    return _answer(tuple(map(finish, raw)), k)


class _Reads(dict):
    """A scratch dictionary for one score call only."""

    __slots__ = ("source", "item")

    def __missing__(self, name):
        self.source.users[name].add(self.item)
        value = self.source.fields[name]
        self[name] = value
        return value


class _Watched(dict):
    def __init__(self, initial, score, finish):
        self.fields = dict(initial)
        self.users = defaultdict(set)
        self.score = score
        self.finish = finish

    def __missing__(self, item):
        reads = _Reads()
        reads.source, reads.item = self, item
        result = self.finish(self.score(item, reads.__getitem__))
        self[item] = result
        return result

    def replace(self, changes):
        dirty = set()
        for name, value in changes:
            if self.fields[name] != value:
                self.fields[name] = value
                # Other fields may still list this key. Such stale edges
                # can only trigger an extra refresh, never an unsafe hit.
                dirty.update(self.users.pop(name, ()))
        return dirty


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        return (_once(score, post, k, initial, frames[0]),)

    finish = cache(lambda x: post(x))
    results = None
    if initial and any(changes for changes, _ in frames[1:]):
        results = _Watched(initial, score, finish)
        lookup = results.__getitem__
    elif initial:
        fields = dict(initial)
        fields.update(frames[0][0])
        lookup = cache(lambda x: finish(score(x, fields.__getitem__)))
    else:
        lookup = cache(lambda x: finish(score(x)))

    out = []
    previous = ranked = None
    for changes, items in frames:
        rebuild = items != previous
        if rebuild:
            first = None
        if changes and results is not None:
            dirty = results.replace(changes)
            # Broad edits already require many lookups. Skip making an
            # index and use the complete value vector in this case.
            if len(dirty) * 2 > len(items):
                rebuild = True
            if dirty and not rebuild and first is None:
                # On repeated frames, only a key's earliest position can
                # decide whether any of its occurrences clear a tied cutoff.
                first = (dict(zip(reversed(items), range(len(items) - 1, -1, -1)))
                         if k else set(items))
            for item in dirty:
                old = results.pop(item, None)
                if rebuild or old is None or item not in first:
                    continue
                new = lookup(item)
                if new == old:
                    continue
                if not k:
                    rebuild = True
                else:
                    highest = max(old, new)
                    rebuild = highest > cutoff or (highest == cutoff and first[item] <= last)
        if rebuild:
            values = tuple(map(lookup, items))
            if not k or values != ranked:
                reply = _answer(values, k)
                if k:
                    ranked = values
                    last = reply[-1]
                    cutoff = values[last]
            previous = items
        out.append(reply)
    return tuple(out)
