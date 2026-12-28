"""Decide separately whether repeated inputs and repeated scores pay for lookup."""

from collections import defaultdict
from itertools import islice


class _Post(dict):
    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        self[raw] = result = self.post(raw)
        return result


class _Items(dict):
    def __init__(self, score, finish, fields, track):
        self.score = score
        self.finish = finish
        self.fields = fields
        self.users = defaultdict(set) if track else None

    def _read(self, name):
        self.users[name].add(self.key)
        return self.fields[name]

    def __missing__(self, key):
        if not self.fields:
            raw = self.score(key)
        elif self.users is None:
            raw = self.score(key, self.fields.__getitem__)
        else:
            self.key = key
            raw = self.score(key, self._read)
        self[key] = result = self.finish(raw)
        return result

    def replace(self, changes):
        invalidated = False
        for name, v in changes:
            if v != self.fields[name]:
                self.fields[name] = v
                # An old branch may leave an extra edge until this edit.
                users = self.users.pop(name, None)
                if users:
                    invalidated = True
                    for key in users:
                        self.pop(key, None)
        return invalidated


def _direct(items, score, finish, fields):
    if fields:
        return tuple(finish(score(x, fields.__getitem__)) for x in items)
    return tuple(map(finish, map(score, items)))


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    # Many repeated keys can put the entire answer on the highest level.
    if 4 * k <= len(values):
        best = max(values)
        if values.count(best) >= k:
            result = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                result.append(i)
                start = i + 1
            return tuple(result)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    single = len(frames) == 1
    if single:
        changes, items = frames[0]
        fields.update(changes)
        if items and items[0] == items[-1] and items.count(items[0]) == len(items):
            if k:
                return (tuple(range(k)),)
            return (_direct(items[:1], score, post, fields) * len(items),)
        if len(items) <= 12:
            return (_reply(_direct(items, score, post, fields), k),)

    raw = _Post(post)
    finish = raw.__getitem__
    memo = _Items(score, finish, fields, bool(initial) and not single)
    lookup = memo.__getitem__
    replies = []
    prior_items = prior_values = None
    seen = misses = batches = 0
    for changes, items in frames:
        dirty = False
        if changes and not single:
            if memo is None:
                fields.update(changes)
                dirty = True
            else:
                dirty = memo.replace(changes)
        if not dirty and items == prior_items:
            replies.append(replies[-1])
            continue

        if memo is None:
            values = _direct(items, score, finish, fields)
        elif batches >= 2 or not items:
            values = tuple(map(lookup, items))
        else:
            # Use required output positions as the sample. Count new entries
            # after invalidation, so recomputed items also count as misses.
            before = len(memo)
            split = single and len(items) > 64
            if split:
                rest = iter(items)
                values = tuple(map(lookup, islice(rest, 32)))
            else:
                values = tuple(map(lookup, items))
            seen += len(values)
            misses += len(memo) - before
            batches += 1

            if single or batches == 2:
                if 4 * len(raw) > 3 * misses:
                    memo.finish = finish = post
                    raw = None
                if 4 * misses > 3 * seen:
                    lookup = memo = None
                if split:
                    if memo is None:
                        values += _direct(rest, score, finish, fields)
                    else:
                        values += tuple(map(lookup, rest))

        if k and values == prior_values:
            replies.append(replies[-1])
        else:
            replies.append(_reply(values, k))
        prior_items, prior_values = items, values
    return tuple(replies)
