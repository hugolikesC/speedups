"""One-job adaptive composition, with no training calls."""

from itertools import chain, islice
from math import isqrt


class _Store(dict):
    """Index either a single transformation or a whole composition."""

    def __init__(self, finish, score=None, fields=None):
        self.finish = finish
        self.score = score
        self.fields = fields

    def __missing__(self, key):
        if self.score is None:
            raw = key
        elif self.fields is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.fields.__getitem__)
        value = self.finish(raw)
        self[key] = value
        return value


def _winners(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n < 128 or n < 12 * k:
        order = sorted(range(n), key=values.__getitem__, reverse=True)
        return tuple(order[:k])

    # At least k actual positions clear this inclusive threshold. A bad
    # sample can make the sort larger but cannot lose a winning position.
    step = isqrt(n // k)
    floor = sorted(values[::step])[-k]
    better = [i for i, value in enumerate(values) if value > floor]
    better.sort(key=values.__getitem__, reverse=True)
    # Searches for ties move forward over disjoint intervals.
    start = 0
    for _ in range(k - len(better)):
        position = values.index(floor, start)
        better.append(position)
        start = position + 1
    return tuple(better[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if len(frames) == 1 and len(frames[0][1]) < 32:
        changes, items = frames[0]
        if fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            fields.update(changes)
            values = tuple([post(score(x, fields.__getitem__)) for x in items])
        return (_winners(values, k) if k else values,)

    replies = []
    previous = last_values = anchors = source = transform = None
    skip = 0
    for changes, items in frames:
        if changes and any(fields[name] != value for name, value in changes):
            fields.update(changes)
            previous = anchors = source = None

        if items == previous:
            replies.append(replies[-1])
            continue

        n = len(items)
        work = items
        if (source is not None and n >= 32 and items[0] not in source
                and items[n // 2] not in source and items[-1] not in source):
            source = anchors = None
        if source is None and n >= 32:
            mid = n // 2
            sample = set(items[:4] + items[mid - 4:mid + 4] + items[-4:])
            overlap = (anchors is not None and len(previous) <= 4 * n
                       and len(sample & anchors) >= 4)
            if overlap or len(sample) <= 4:
                source = _Store(post, score, fields)
                if overlap:
                    source.update(zip(previous, last_values))
            elif len(sample) <= 12:
                # For a mixed sample, check the actual saving before
                # committing to an index and a second gather.
                distinct = tuple(dict.fromkeys(items))
                if 4 * len(distinct) <= 3 * n:
                    work = distinct
            anchors = sample
        else:
            anchors = None

        prior = len(transform) if transform is not None else 0
        finish = transform.__getitem__ if transform is not None else post
        if source is not None:
            source.finish = finish
            old = len(source)
            values = tuple(map(source.__getitem__, items))
            raw_count = len(source) - old
            if 4 * raw_count > 3 * n or len(source) > 4 * n:
                source = anchors = None
        else:
            raw_count = len(work)
            if raw_count >= 32 and transform is None and not skip:
                # Score each entry in work once. The prefix used to
                # decide about post reuse also supplies the first outputs.
                if fields is None:
                    tail = map(score, work)
                    head = tuple(islice(tail, 16))
                    raw = chain(head, tail)
                else:
                    raw = [score(x, fields.__getitem__) for x in work]
                    head = raw[:16]
                if len(set(head)) <= 12:
                    transform = _Store(post)
                    finish = transform.__getitem__
                else:
                    skip = 3
                values = tuple(map(finish, raw))
                del head, raw
            else:
                if skip:
                    skip -= 1
                if fields is None:
                    values = tuple(map(finish, map(score, work)))
                else:
                    values = tuple([finish(score(x, fields.__getitem__)) for x in work])
            if raw_count < n:
                source = _Store(post, score, fields)
                source.update(zip(work, values))
                values = tuple(map(source.__getitem__, items))

        if transform is not None:
            misses = len(transform) - prior
            if (raw_count >= 16 and 4 * misses > 3 * raw_count) or len(transform) > 4 * n:
                transform = None
                skip = 3

        if not k:
            replies.append(values)
        elif values == last_values:
            replies.append(replies[-1])
        else:
            replies.append(_winners(values, k))
        previous, last_values = items, values
    return tuple(replies)
