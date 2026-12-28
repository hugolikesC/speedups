"""First-use projection and stable selection over equal stretches."""

from itertools import groupby
from operator import itemgetter


class _Scores(dict):
    """Created only for jobs showing duplicate keys."""

    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields
        self.readers = {}
        self.projected = {}

    def _read(self, name):
        users = self.readers.get(name)
        if users is None:
            users = self.readers[name] = set()
        users.add(self.current)
        return self.fields[name]

    def __missing__(self, key):
        if self.fields:
            self.current = key
            raw = self.score(key, self._read)
        else:
            raw = self.score(key)
        value = self.projected.get(raw)
        if value is None:
            value = self.projected[raw] = self.post(raw)
        self[key] = value
        return value

    def invalidate(self, name):
        for key in self.readers.pop(name, ()):
            self.pop(key, None)


def _stretches(items):
    # These probes select an algorithm. Only exact adjacent equality forms a run.
    a = len(items) // 3
    b = 2 * a
    return (items[a] == items[a + 1] == items[a + 2]
            and items[b] == items[b + 1] == items[b + 2])


def _by_run(items, k, table):
    out = []
    spans = []
    start = 0
    for key, copies in groupby(items):
        width = len(tuple(copies))
        value = key if table is None else table[key]
        if k:
            spans.append((value, start, start + width))
            start += width
        else:
            out.extend((value,) * width)
    if k:
        spans.sort(key=itemgetter(0), reverse=True)
        for _, start, stop in spans:
            out.extend(range(start, min(stop, start + k - len(out))))
            if len(out) == k:
                break
    return tuple(out)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n >= 32 and _stretches(values):
        if values[0] == values[-1] and values.count(values[0]) == n:
            return tuple(range(k))
        return _by_run(values, k, None)
    if k <= 12 and 32 * k <= n:
        # Repeated maxima can fill a short reply without a position sort.
        best = max(values)
        if values.count(best) >= k:
            answer = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                answer.append(i)
                start = i + 1
            return tuple(answer)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    table = previous = None
    replies = []
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                previous = None
                if table is not None:
                    table.invalidate(name)
        if items == previous:
            replies.append(replies[-1])
            continue
        previous = items
        n = len(items)
        if not n:
            replies.append(())
            continue

        stretches = n >= 32 and _stretches(items)
        if n == 1 or (stretches and items[0] == items[-1] and items.count(items[0]) == n):
            if k:
                replies.append(tuple(range(k)))
            else:
                raw = score(items[0], fields.__getitem__) if fields else score(items[0])
                replies.append((post(raw),) * n)
            continue

        if stretches or (table and items[0] in table and items[-1] in table) or (
                n >= 32 and len(set(items[:32])) <= 24):
            if table is None:
                table = _Scores(score, post, fields)
            if stretches:
                replies.append(_by_run(items, k, table))
                continue
            values = itemgetter(*items)(table)
        elif fields:
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        replies.append(_rank(values, k) if k else values)
    return tuple(replies)
