"""First-job map and stable selection with demand-driven integer lookups."""

from heapq import nlargest
from operator import itemgetter


class _Lookup(dict):
    """One stage, keyed by its own inputs, filled on demand."""

    def __init__(self, function, fields=None):
        self.function = function
        self.fields = fields

    def __missing__(self, x):
        if self.fields is None:
            value = self.function(x)
        else:
            value = self.function(x, self.fields.__getitem__)
        self[x] = value
        return value

    def apply(self, xs, old_x, old_y):
        n = len(xs)
        if n >= 32:
            first, middle, last = xs[0], xs[n // 2], xs[-1]
            if first == middle == last and xs.count(first) == n:
                return (self[first],) * n
            if self and first in self and middle in self:
                return itemgetter(*xs)(self)

            # A few aligned matches justify indexing the last completed pass.
            # Those old pairs are known results, even if every probe was lucky.
            if old_y is not None and len(old_x) == n:
                hits = (first == old_x[0]) + (middle == old_x[n // 2]) + (last == old_x[-1])
                if hits >= 2:
                    self.update(zip(old_x, old_y))
                    return itemgetter(*xs)(self)

            # Adjacent pairs cover both local runs and more dispersed repeats.
            stride = n // 16
            probe = xs[::stride] + xs[1::stride]
            if len(set(probe)) * 8 <= len(probe) * 7:
                return itemgetter(*xs)(self)

        fn = self.function
        fields = self.fields
        if fields is None:
            return tuple(map(fn, xs))
        return tuple(fn(x, fields.__getitem__) for x in xs)


def _top(values, k):
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    scores = results = None
    replies = []
    old_items = old_raw = old_final = None

    for changes, items in frames:
        changed = False
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
        if changed:
            if scores:
                scores.clear()
        elif items == old_items:
            replies.append(replies[-1])
            continue

        # A short unranked request can stream both callbacks directly.
        if not k and len(items) < 32:
            if fields is None:
                replies.append(tuple(map(post, map(score, items))))
            else:
                replies.append(tuple(post(score(x, fields.__getitem__)) for x in items))
            old_items = items
            old_raw = old_final = None
            continue

        if scores is None:
            scores = _Lookup(score, fields)
            results = _Lookup(post)
        raw = scores.apply(items, old_items, None if changed else old_raw)
        if raw == old_raw:
            # Different inputs or field states can give identical post inputs.
            reply = replies[-1]
        elif k and raw[0] == raw[-1] and raw.count(raw[0]) == len(raw):
            # All positions tie under any deterministic post function.
            reply = tuple(range(k))
            old_final = None
        else:
            final = results.apply(raw, old_raw, old_final)
            if not k:
                reply = final
            elif final == old_final:
                reply = replies[-1]
            else:
                reply = _top(final, k)
            old_final = final
        replies.append(reply)
        old_items, old_raw = items, raw

    return tuple(replies)
