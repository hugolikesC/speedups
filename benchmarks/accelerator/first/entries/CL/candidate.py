"""Job-local gathers with expiry at the earliest change to an observed field."""

from itertools import chain
from operator import itemgetter


class _Scheduled(dict):
    """Each cached item has at most one pending removal."""

    def __init__(self, score, post, initial, frames):
        self.score = score
        self.post = post
        self.finals = {}
        end = len(frames)
        self.fields = {name: [value, end] for name, value in initial}
        latest = self.fields.copy()
        self.steps = []
        for i, (changes, _) in enumerate(frames):
            writes = {}
            for name, value in changes:
                old = latest[name]
                if value != old[0]:
                    old[1] = i
                    latest[name] = writes[name] = [value, end]
            self.steps.append((writes, []))

    def advance(self, i):
        writes, expired = self.steps[i]
        self.steps[i] = None
        self.fields.update(writes)
        for key in expired:
            del self[key]
        return bool(expired)

    def __missing__(self, item):
        fields = self.fields
        end = first = len(self.steps)

        def read(name):
            nonlocal first
            value, until = fields[name]
            if until < first:
                first = until
            return value

        raw = self.score(item, read)
        del read
        if first < end:
            self.steps[first][1].append(item)
        result = self.finals.get(raw)
        if result is None:
            result = self.finals[raw] = self.post(raw)
        self[item] = result
        return result


def _table(score, post, fields, keys):
    # Updating values leaves insertion order and the key set intact.
    table = dict.fromkeys(keys)
    if fields is None:
        raw = map(score, table)
    else:
        raw = (score(x, fields.__getitem__) for x in table)
    table.update(zip(table, map(post, raw)))
    return table


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _reuse(frames):
    n = len(frames)
    sample = frames[0][1][:96]
    if n == 1 and len(sample) < 24:
        return False
    if n > 1:
        sample += frames[1][1][:96]
    if n > 2:
        sample += frames[-1][1][:96]
    size = len(sample)
    repeats = size - len(set(sample))
    if repeats < 1:
        return False
    if 5 * repeats >= size:
        return True
    # Sparse collisions can still indicate many repeats across a long job.
    return repeats >= 4 and 2 * repeats * sum(len(xs) for _, xs in frames) >= size * size


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()

    table = schedule = fields = None
    batch = False
    if _reuse(frames):
        edits = sum(len(c) for c, _ in frames) - len(frames[0][0]) if initial else 0
        if not edits:
            if initial:
                fields = dict(initial)
                fields.update(frames[0][0])
            keys = frames[0][1] if len(frames) == 1 else chain.from_iterable(xs for _, xs in frames)
            table = _table(score, post, fields, keys)
        elif 3 * edits <= len(initial) * (len(frames) - 1):
            schedule = table = _Scheduled(score, post, initial, frames)
        else:
            # Dense rewrites can still benefit from within-frame repeats.
            sample = frames[0][1][:96]
            batch = bool(sample) and 2 * len(set(sample)) <= len(sample)

    if initial and table is None:
        fields = dict(initial)
    replies = []
    previous = last_values = None
    for i, (changes, items) in enumerate(frames):
        if schedule is not None:
            touched = schedule.advance(i)
        elif table is None and changes:
            fields.update(changes)
            touched = True
        else:
            touched = False
        if not touched and previous == items:
            replies.append(replies[-1])
            continue

        active = _table(score, post, fields, items) if batch else table
        if active is not None:
            if len(items) > 1:
                values = itemgetter(*items)(active)
            else:
                values = (active[items[0]],) if items else ()
        elif fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            values = tuple(post(score(x, fields.__getitem__)) for x in items)

        if not k:
            replies.append(values)
        elif values == last_values:
            replies.append(replies[-1])
        else:
            replies.append(_rank(values, k))
        previous, last_values = items, values
    return tuple(replies)
