"""Share requested keys within one job. All tables die with the call."""

from collections import defaultdict
from heapq import nlargest
from itertools import chain, islice
from operator import itemgetter


class _Projection(dict):
    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        self[raw] = result = self.post(raw)
        return result


class _Watch(dict):
    def __init__(self, score, post, fields):
        self.score = score
        self.project = _Projection(post)
        self.fields = fields
        self.users = defaultdict(set)

    def read(self, name):
        self.users[name].add(self.active)
        return self.fields[name]

    def __missing__(self, item):
        self.active = item
        raw = self.score(item, self.read)
        self[item] = value = self.project[raw]
        return value

    def edit(self, changes):
        dirty = False
        for name, value in changes:
            if self.fields[name] != value:
                self.fields[name] = value
                # Leave other subscriptions alone. Each can only cause an
                # extra eviction before its own field changes and drops it.
                for item in self.users.pop(name, ()):
                    self.pop(item, None)
                    dirty = True
        return dirty


def _rank(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if 12 * k < n:
        high = max(values)
        if values.count(high) >= k:
            indices = []
            start = 0
            for _ in range(k):
                i = values.index(high, start)
                indices.append(i)
                start = i + 1
            return tuple(indices)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def _scores(score, fields, items):
    if fields is None:
        return map(score, items)
    return (score(x, fields.__getitem__) for x in items)


def _project(post, raw):
    # These real results feed the same pass, with no extra scoring.
    prefix = tuple(islice(raw, 32))
    if len(set(prefix)) <= 24:
        post = _Projection(post).__getitem__
    return post, chain(prefix, raw)


def _direct(score, post, k, fields, frames):
    answers = []
    undecided = True
    for changes, items in frames:
        if changes:
            fields.update(changes)
        raw = _scores(score, fields, items)
        if undecided and len(items) >= 32:
            post, raw = _project(post, raw)
            undecided = False
        answers.append(_rank(tuple(map(post, raw)), k))
    return tuple(answers)


def run(score, post, k, payload):
    initial, frames = payload
    rows = tuple(items for _, items in frames)
    total = sum(map(len, rows))
    if not total:
        return ((),) * len(frames)
    fields = dict(initial) if initial else None
    if total <= 8:
        return _direct(score, post, k, fields, frames)

    # Avoid a job-sized discovery index on long, apparently unique scans.
    # Two strides reduce the chance of sampling one phase of a repeated row.
    frequent = False
    if total >= 2048 and len(rows) <= 128:
        step = (total + 255) // 256
        sample = [row[:len(row) // 2:step] + row[len(row) // 2::step + 1]
                  for row in rows]
        size = sum(map(len, sample))
        count = len(set().union(*sample))
        del sample
        if count == size:
            return _direct(score, post, k, fields, frames)
        frequent = 2 * count <= size

    fixed = fields is None or not any(changes for changes, _ in frames[1:])
    if fixed:
        # Use the same insertion-ordered dictionary to discover distinct
        # requests and to hold their answers. Only values change during fill.
        table = dict.fromkeys(chain.from_iterable(rows))
        if 8 * len(table) > 7 * total:
            del table
            return _direct(score, post, k, fields, frames)
        if fields is not None:
            fields.update(frames[0][0])
        raw = _scores(score, fields, table)
        if len(table) >= 32:
            post, raw = _project(post, raw)
        table.update(zip(table, map(post, raw)))
        del raw, post  # The filled table already holds final values.
    else:
        if not frequent and 8 * len(set().union(*rows)) > 7 * total:
            return _direct(score, post, k, fields, frames)
        table = _Watch(score, post, fields)

    answers = []
    previous = None
    for changes, items in frames:
        dirty = not fixed and changes and table.edit(changes)
        new_layout = items != previous
        if new_layout or dirty:
            if len(items) > 1:
                if new_layout:
                    gather = itemgetter(*items)
                values = gather(table)
            elif items:
                values = (table[items[0]],)
            else:
                values = ()
            reply = _rank(values, k)
            previous = items
        answers.append(reply)
    return tuple(answers)
