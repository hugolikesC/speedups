"""Stateless exact batches for the portability READ and FIND interfaces."""
from operator import itemgetter


class Probe:
    __slots__ = ("row", "fields")

    def __init__(self, row):
        self.row = row
        self.fields = set()

    def __getitem__(self, i):
        self.fields.add(i if i >= 0 else len(self.row) + i)
        return self.row[i]


def grouped(fn, rows, requests, *, adaptive=False):
    """One projection proposed by the first row, validated per distinct key."""
    probe = Probe(rows[0])
    first = fn(probe)
    fields = probe.fields
    if not fields:
        return (first,) * len(rows)
    project = itemgetter(*sorted(fields))
    if adaptive and len(set(map(project, rows[:32]))) > 24:
        return (first,) + tuple(map(fn, rows[1:]))

    keys = tuple(map(project, rows))
    reps = dict(zip(keys, rows))
    if adaptive and 8 * len(reps) > len(rows):
        return (first,) + tuple(map(fn, rows[1:]))

    del reps[keys[0]]
    proved = {keys[0]: first}
    exceptions = {}
    for key, row in reps.items():
        probe = Probe(row)
        value = fn(probe)
        if probe.fields <= fields:
            proved[key] = value
        else:
            exceptions[key] = row, value
    if not exceptions:
        return tuple(map(proved.__getitem__, keys))

    out = []
    for row, key in zip(rows, keys):
        value = proved.get(key)
        if value is None:
            representative, answer = exceptions[key]
            value = answer if row is representative else fn(row)
        out.append(value)
    return tuple(out)


def reverse(fn, rows, requests):
    """The last assignment in reverse order is the earliest original index."""
    first = dict(zip(map(fn, reversed(rows)), range(len(rows) - 1, -1, -1)))
    return tuple(first.get(q, -1) for q in requests)


def pending(fn, rows, requests):
    """Stop once every distinct request has its first match."""
    waiting = set(requests)
    answer = dict.fromkeys(requests, -1)
    for i, key in enumerate(map(fn, rows)):
        if key in waiting:
            answer[key] = i
            waiting.remove(key)
            if not waiting:
                break
    return tuple(map(answer.__getitem__, requests))
