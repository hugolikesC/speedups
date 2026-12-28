"""Gather final values through a job-local dictionary with lazy misses."""

from collections import defaultdict


class _Results(dict):
    __slots__ = ("score", "post")

    def __init__(self, score, post):
        self.score = score
        self.post = post

    def __missing__(self, item):
        self[item] = value = self.post(self.score(item))
        return value


class _Watched(_Results):
    __slots__ = ("fields", "users")

    def __init__(self, score, post, initial, track):
        super().__init__(score, post)
        self.fields = dict(initial)
        self.users = defaultdict(set) if track else None

    def __missing__(self, item):
        fields, users = self.fields, self.users
        if users is None:
            raw = self.score(item, fields.__getitem__)
        else:
            def read(name):
                users[name].add(item)
                return fields[name]

            raw = self.score(item, read)
            del read
        self[item] = value = self.post(raw)
        return value

    def edit(self, changes):
        fields, users = self.fields, self.users
        invalidated = False
        for name, value in changes:
            if fields[name] == value:
                continue
            fields[name] = value
            if users:
                keys = users.pop(name, None)
                if keys:
                    invalidated = True
                    # Old edges may evict extra keys. Never need a reverse list.
                    if len(keys) >= len(self):
                        self.clear()
                        users.clear()
                    else:
                        for item in keys:
                            self.pop(item, None)
        return invalidated


def _rank(values, k, results):
    n = len(values)
    # A small dictionary gives an upper bound even with absent items.
    # If k copies are found, they settle the entire page in position order.
    if k * 4 <= n and len(results) < n:
        best = max(results.values())
        page = []
        start = 0
        try:
            for _ in range(k):
                position = values.index(best, start)
                page.append(position)
                start = position + 1
        except ValueError:
            pass
        else:
            return tuple(page)
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if initial:
        results = _Watched(score, post, initial, len(frames) > 1)
    else:
        results = _Results(score, post)
    lookup = results.__getitem__
    previous_items = previous_values = None
    replies = []
    for changes, items in frames:
        if changes and results.edit(changes):
            previous_items = None
        if items != previous_items:
            values = tuple(map(lookup, items))
            if not k:
                reply = values
            elif values != previous_values:
                reply = _rank(values, k, results)
                previous_values = values
            previous_items = items
        replies.append(reply)
    return tuple(replies)
