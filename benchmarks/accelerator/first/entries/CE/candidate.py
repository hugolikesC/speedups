"""Share repeated stage inputs and discard stable ties behind a ranked prefix."""

from itertools import compress, repeat
from operator import lt


def _sample(keys):
    if len(keys) <= 64:
        return keys
    middle = len(keys) // 2
    return keys[:32] + keys[middle:middle + 32]


def _plan(keys, history):
    """Choose direct evaluation or the distinct work missing from a local table."""
    n = len(keys)
    if n < 12:
        return keys, None

    sample = _sample(keys)
    distinct = set(sample)
    new = len(distinct)
    table = None
    overlap = 0
    if history is not None:
        previous, answers, table = history
        if table is not None and len(table) > 2 * n:
            table = None
        if table is not None:
            overlap = len(distinct & table.keys())
        elif len(previous) <= 2 * n:
            overlap = len(distinct.intersection(_sample(previous)))
        new -= overlap

    if 4 * new > 3 * len(sample):
        return keys, None

    if table is None:
        table = dict(zip(previous, answers)) if overlap else {}
    if n > len(sample) and (len(distinct) > 1 or keys.count(keys[0]) != n):
        distinct = set(keys)
    if table:
        distinct.difference_update(table)
    if 5 * len(distinct) > 4 * n:
        return keys, None
    return tuple(distinct), table


def _save(keys, work, answers, table):
    if table is not None:
        fresh = not table
        table.update(zip(work, answers))
        if fresh and answers and answers.count(answers[0]) == len(answers):
            answers = answers[:1] * len(keys)
        else:
            answers = tuple(map(table.__getitem__, keys))
    return keys, answers, table


def _leaders(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    key = values.__getitem__
    if n < 64 or 16 * k > n:
        return tuple(sorted(range(n), key=key, reverse=True)[:k])

    # Balance the prefix length against the expected number beating its cutoff.
    width = 1 << ((n * k).bit_length() // 2)
    front = sorted(range(width), key=key, reverse=True)[:k]
    cutoff = values[front[-1]]
    if values[front[0]] == cutoff and max(values) == cutoff:
        return tuple(front)

    # All k retained positions beat every later tie. Only strict gains enter.
    better = map(lt, repeat(cutoff), values[width:])
    front.extend(compress(range(width, n), better))
    if len(front) > k:
        front.sort(key=key, reverse=True)
        del front[k:]
    return tuple(front)


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    source = downstream = previous = None
    replies = []

    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                source = None

        if source is not None and items == source[0]:
            replies.append(replies[-1])
            continue

        if len(items) < 12:
            if initial:
                final = tuple(post(score(x, fields.__getitem__)) for x in items)
            else:
                final = tuple(map(post, map(score, items)))
            source = items, final, None
        else:
            work, table = _plan(items, source)
            mapped = ()
            if work:
                if initial:
                    raw = tuple(score(x, fields.__getitem__) for x in work)
                else:
                    raw = tuple(map(score, work))
                if downstream is None or raw != downstream[0]:
                    needed, index = _plan(raw, downstream)
                    results = tuple(map(post, needed))
                    downstream = _save(raw, needed, results, index)
                mapped = downstream[1]
            source = _save(items, work, mapped, table)
            final = source[1]

        if not k:
            replies.append(final)
        elif final == previous:
            replies.append(replies[-1])
        else:
            replies.append(_leaders(final, k))
        previous = final

    return tuple(replies)
