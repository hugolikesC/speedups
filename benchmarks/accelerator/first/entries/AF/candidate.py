"""Use small samples to admit either stage of an integer pipeline to a cache."""

from collections import defaultdict
from itertools import chain, islice


_LIMIT = 4096


class _Memo(dict):
    def __init__(self, compute):
        self.compute = compute

    def __missing__(self, x):
        if len(self) == _LIMIT:
            self.clear()
        value = self[x] = self.compute(x)
        return value


def _repeats(xs, memo):
    n = len(xs)
    if memo and n and xs[0] in memo and xs[n // 2] in memo:
        return True
    if n < 12:
        return False
    head = xs[:32]
    if 4 * len(set(head)) <= 3 * len(head):
        return True
    # A periodic request can have an entirely distinct prefix.
    return n >= 128 and xs.count(xs[0]) >= 5


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 4 * k <= n:
        peak = max(values)
        count = values.count(peak)
        if count == n:
            return tuple(range(k))
        if count >= k:
            find = values.index
            leaders = []
            start = 0
            for _ in range(k):
                pos = find(peak, start)
                leaders.append(pos)
                start = pos + 1
            return tuple(leaders)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    users = defaultdict(set)
    credits = 2 * _LIMIT
    source = after = None
    previous = prior_values = None
    replies = []

    def evaluate(x):
        if not fields:
            raw = score(x)
        elif credits:
            def read(name):
                nonlocal credits
                if credits:
                    users[name].add(x)
                    credits -= 1
                return fields[name]

            raw = score(x, read)
            del read
        else:
            raw = score(x, fields.__getitem__)
        return after[raw] if after is not None else post(raw)

    for frame, (changes, items) in enumerate(frames):
        if items == previous and (not changes or all(
                fields[name] == value for name, value in changes)):
            replies.append(replies[-1])
            continue
        if changes:
            broad = 4 * len(changes) >= len(fields)
            if not source or not credits or broad:
                # An incomplete read log cannot justify even a single hit.
                fields.update(changes)
                source = None
                users.clear()
                credits = 0 if broad else 2 * _LIMIT
            else:
                for name, value in changes:
                    if fields[name] != value:
                        fields[name] = value
                        for x in users.pop(name, ()):
                            source.pop(x, None)

        # A shuffled batch can reuse the previous frame even with no duplicates.
        overlap = (not source and previous and len(items) >= 12
                   and len(previous) <= 4 * len(items)
                   and items[0] in previous and items[len(items) // 2] in previous)
        if overlap or _repeats(items, source):
            if source is None:
                source = _Memo(evaluate)
            if overlap and not changes:
                source.update(zip(previous, prior_values))
                credits = 0  # No read sets for these precomputed entries.
            if frame + 1 == len(frames):
                credits = 0
            values = tuple(map(source.__getitem__, items))
        else:
            raw = ((score(x, fields.__getitem__) for x in items)
                   if fields else map(score, items))
            transform = post
            if len(items) >= 32:
                # Buffer only real results. Each one goes through the next stage.
                head = tuple(islice(raw, 32))
                raw = chain(head, raw)
                if _repeats(head, after):
                    if after is None:
                        after = _Memo(post)
                    transform = after.__getitem__
            values = tuple(map(transform, raw))

        if not k:
            replies.append(values)
        elif values == prior_values:
            replies.append(replies[-1])
        else:
            replies.append(_rank(values, k))
        if len(items) <= _LIMIT:
            previous = items
            prior_values = values
        else:
            previous = prior_values = None
    return tuple(replies)
