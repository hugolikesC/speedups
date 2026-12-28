"""Start with direct evaluation. Subscribe to fields after observing reuse."""

from collections import defaultdict
from heapq import nlargest
from operator import itemgetter


class _Memo(dict):
    """All values are final results. Only tracked tables survive field edits."""

    def __init__(self, score, post, fields, track):
        self.score = score
        self.post = post
        self.fields = fields
        self.users = defaultdict(set) if track else None
        self.fills = 0

    def read(self, name):
        self.users[name].add(self.key)
        return self.fields[name]

    def __missing__(self, key):
        if not self.fields:
            raw = self.score(key)
        elif self.users is None:
            raw = self.score(key, self.fields.__getitem__)
        else:
            self.key = key
            raw = self.score(key, self.read)
        self.fills += 1
        self[key] = value = self.post(raw)
        return value


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 32 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    memo = gather = broad = None
    previous = values = reply = ()
    answers = []

    for step, (changes, items) in enumerate(frames):
        changed = 0
        avoid = False
        before = len(memo) if memo is not None else 0
        for name, value in changes:
            if fields[name] == value:
                continue
            fields[name] = value
            changed += 1
            if name == broad:
                avoid = True
            if memo is not None:
                if memo.users is None:
                    memo = None
                else:
                    # Old branch memberships can only cause extra eviction.
                    for key in memo.users.pop(name, ()):
                        memo.pop(key, None)

        same = items == previous
        if same and (not changed or (memo is not None and len(memo) == before)):
            answers.append(reply)
            continue

        if changed and memo is not None and 2 * len(memo) < before:
            if len(changes) == 1:
                broad = changes[0][0]
            avoid = True
            memo = None

        n = len(items)
        if not n:
            previous = values = reply = ()
            gather = None
            answers.append(reply)
            continue

        if not same:
            gather = None
        # Limit the lifetime of stale subscriptions and abandon cold tables.
        if memo is not None and (memo.fills > max(256, 5 * n) or
                                 (not same and memo.keys().isdisjoint(items[:16]))):
            memo = None
        if memo is None:
            overlap = same or (items[0] in previous and items[-1] in previous)
            track = (changed and overlap and not avoid and step + 1 < len(frames)
                     and 2 * changed <= len(fields))
            promote = overlap and not changed
            sample = items[:24]
            if track or promote or 4 * len(set(sample)) <= 3 * len(sample):
                memo = _Memo(score, post, fields, track)
                if promote:
                    memo.update(zip(previous, values))
                    memo.fills = len(memo)

        old = values
        if memo is None:
            if fields:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
        elif n == 1:
            values = (memo[items[0]],)
        else:
            if gather is None:
                gather = itemgetter(*items)
            values = gather(memo)

        if not k:
            reply = values
        elif values != old:
            reply = _top(values, k)
        answers.append(reply)
        previous = items
    return tuple(answers)
