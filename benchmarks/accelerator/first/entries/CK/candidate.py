"""Fuse cold maps, then pay for a key index only on evidence of reuse."""

from collections import defaultdict
from heapq import nlargest
from itertools import chain, islice


class _After(dict):
    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        value = self[raw] = self.post(raw)
        return value


class _Keys(dict):
    def __init__(self, score, post, fields, trace):
        self.score = score
        self.post = post
        self.fields = fields
        self.users = defaultdict(set) if trace else None

    def __missing__(self, key):
        fields = self.fields
        if not fields:
            raw = self.score(key)
        elif self.users is None:
            raw = self.score(key, fields.__getitem__)
        else:
            def read(name):
                self.users[name].add(key)
                return fields[name]
            raw = self.score(key, read)
            del read
        value = self[key] = self.post(raw)
        return value


def _direct(score, post, items, fields):
    if fields:
        raw = (score(x, fields.__getitem__) for x in items)
    else:
        raw = map(score, items)
    if len(items) < 96:
        return tuple(map(post, raw))
    # Distinct keys can produce just a few intermediate values.
    head = tuple(islice(raw, 16))
    if len(set(head)) <= 10:
        post = _After(post).__getitem__
    return tuple(map(post, chain(head, raw)))


def _sample(items):
    mid = len(items) // 2
    return items[:16] + items[mid:mid + 16] if mid >= 32 else items[:24]


def _rank(values, k, repeated):
    if k == 1:
        return (values.index(max(values)),)
    if 12 * k <= len(values):
        if repeated:
            # Try the highest tier only. The searches never revisit a prefix.
            best = max(values)
            winners = []
            start = 0
            try:
                for _ in range(k):
                    i = values.index(best, start)
                    winners.append(i)
                    start = i + 1
            except ValueError:
                pass
            else:
                return tuple(winners)
        return tuple(nlargest(k, range(len(values)), key=values.__getitem__))
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    index = previous = values = None
    out = []
    for frame, (changes, items) in enumerate(frames, 1):
        valid = True
        for name, replacement in changes:
            if fields[name] == replacement:
                continue
            fields[name] = replacement
            if index is None or index.users is None:
                index = None
                valid = False
            else:
                # Old subscriptions may over-invalidate after a branch switch.
                for key in index.users.pop(name, ()):
                    index.pop(key, None)
                    valid = False

        if valid and items == previous:
            out.append(out[-1])
            continue

        n, old_values = len(items), values
        if not n:
            values = ()
        elif items[0] == items[-1] and items.count(items[0]) == n:
            if k:
                out.append(tuple(range(k)))
                previous = values = None
                continue
            x = items[0]
            if index is not None:
                values = (index[x],) * n
            else:
                raw = score(x, fields.__getitem__) if fields else score(x)
                values = (post(raw),) * n
        elif n < 12 and index is None:
            values = _direct(score, post, items, fields)
        else:
            sample = _sample(items)
            unique = set(sample)
            repeats = len(sample) - len(unique)
            repeated = repeats >= 3 if n >= 128 else 4 * repeats >= len(sample)
            if index is not None:
                hits = sum(map(index.__contains__, unique))
            elif previous and (valid or len(changes) < len(initial)):
                hits = len(unique.intersection(_sample(previous)))
            else:
                hits = 0
            overlap = 2 * hits >= len(unique)
            if repeated or overlap:
                if index is None:
                    promote = valid and overlap
                    trace = fields and not promote and frame < len(frames)
                    index = _Keys(score, post, fields, trace)
                    if promote:
                        index.update(zip(previous, old_values))
                before = len(index)
                values = tuple(map(index.__getitem__, items))
                if len(index) - before > n // 2 and not (overlap and index.users is not None):
                    index = None
            else:
                index = None
                values = _direct(score, post, items, fields)

        if not k:
            answer = values
        elif values == old_values:
            answer = out[-1]
        elif values[0] == values[-1] and values.count(values[0]) == n:
            answer = tuple(range(k))
        else:
            answer = _rank(values, k, index is not None)
        out.append(answer)
        previous = items
    return tuple(out)
