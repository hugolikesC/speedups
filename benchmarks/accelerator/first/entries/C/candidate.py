"""Job-local memoization with lazy field subscriptions and sparse rank repair."""

from collections import defaultdict
from heapq import nlargest


class _Answers(dict):
    def __init__(self, score, post, fields, track):
        self.score = score
        self.post = post
        self.fields = fields
        self.users = defaultdict(set) if fields and track else None

    def __missing__(self, item):
        fields = self.fields
        users = self.users
        if users is not None:
            def read(name):
                users[name].add(item)
                return fields[name]

            raw = self.score(item, read)
            del read
        elif fields:
            raw = self.score(item, fields.__getitem__)
        else:
            raw = self.score(item)
        self[item] = value = self.post(raw)
        return value


def _admit(items, fields, frames, i, resume):
    # Inspect only input keys. No trial calls or scoring future requests.
    if len(items) < 4 and i + 1 == len(frames):
        return False
    sample = items[:16]
    keys = set(sample)
    if len(keys) * 4 <= len(sample) * 3:
        return True
    if i < resume or i + 1 == len(frames):
        return False
    changes, following = frames[i + 1]
    if changes and len(changes) * 2 > len(fields):
        return False
    if not changes and items == following:
        return False
    return not keys.isdisjoint(following)


def _reply(values, k):
    if not k:
        return tuple(values)
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 16 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _positions(items):
    positions = dict(zip(items, range(len(items))))
    if len(positions) == len(items):
        return positions
    groups = defaultdict(list)
    for j, item in enumerate(items):
        groups[item].append(j)
    return groups


def _repair(values, previous, k, memo, dirty, locations):
    cutoff = values[previous[-1]] if k else None
    touched = []
    for item in dirty:
        indices = locations.get(item)
        if indices is None:
            continue
        if type(indices) is int:
            indices = (indices,)
        old = values[indices[0]]
        new = memo[item]
        if new != old:
            for j in indices:
                values[j] = new
            if not k or old >= cutoff or new >= cutoff:
                touched.extend(indices)
    if not touched:
        return previous
    if k and (k + len(touched)) * 2 < len(values):
        candidates = sorted(set(previous).union(touched))
        candidates.sort(key=values.__getitem__, reverse=True)
        last = candidates[k - 1]
        # Every omitted position is strictly behind the old score-position pair.
        if values[last] > cutoff or (values[last] == cutoff and last <= previous[-1]):
            return tuple(candidates[:k])
    return _reply(values, k)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    replies = []
    memo = locations = previous = None
    resume = 0
    for i, (changes, items) in enumerate(frames):
        same = items == previous
        changed = False
        dirty = set() if changes and memo is not None else ()
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
                if memo is not None:
                    dirty.update(memo.users.pop(name, ()))
        if same and (not changed or (memo is not None and not dirty)):
            replies.append(replies[-1])
            continue
        previous = items
        if not items:
            memo = locations = None
            replies.append(())
            continue
        if not same:
            locations = None
            resume = 0
        if memo is not None and len(dirty) * 2 > len(memo):
            # Discard the table and pause speculative reuse after broad changes.
            memo = None
            resume = i + 3
        if memo is not None:
            for item in dirty:
                memo.pop(item, None)
            if same and len(dirty) * 4 < len(items) and (
                    locations is not None or
                    (i + 1 < len(frames) and items == frames[i + 1][1])):
                if locations is None:
                    locations = _positions(items)
                replies.append(_repair(values, replies[-1], k, memo, dirty, locations))
                continue
            if not same and (len(memo) > 4 * len(items) or
                             memo.keys().isdisjoint(items[:16])):
                memo = None
        if memo is None and _admit(items, fields, frames, i, resume):
            memo = _Answers(score, post, fields, i + 1 < len(frames))
        if memo is None:
            if fields:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
        else:
            values = (list if fields else tuple)(map(memo.__getitem__, items))
        replies.append(_reply(values, k))
    return tuple(replies)
