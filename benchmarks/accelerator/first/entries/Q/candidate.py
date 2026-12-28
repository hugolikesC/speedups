"""Defer building either stage's lookup until the current job shows reuse."""

from itertools import compress, repeat
from operator import gt


def _plan(keys, previous):
    """Return the pending keys and an optional dictionary for expansion."""
    n = len(keys)
    if n < 16:
        return keys, None
    head = keys[:32]
    seen = set(head)
    if previous is not None:
        old_keys, old_values, index = previous
        if index is not None and len(index) <= 3 * n:
            overlap = sum(map(index.__contains__, seen))
        elif len(old_keys) <= 2 * n:
            overlap = len(seen.intersection(old_keys[:32]))
            index = None
        else:
            overlap = 0
        if 2 * overlap >= len(seen):
            # Only now pay to index the preceding unindexed result.
            if index is None:
                index = dict(zip(old_keys, old_values))
            return tuple(set(keys).difference(index)), index

    # A distinct head can be part of a short cycle. For longer batches
    # check a second window before deciding against a local dictionary.
    m = len(head)
    duplicates = m - len(seen)
    if n >= 128 and duplicates < 4:
        mid = n // 2
        seen.update(keys[mid:mid + 16])
        duplicates = m + 16 - len(seen)
    if 8 * duplicates >= m and 2 * n * duplicates >= m * m:
        distinct = dict.fromkeys(keys)
        return distinct, distinct
    return keys, None


def _scatter(keys, pending, results, index):
    # On a cold build all keys already exist. Only their values change.
    index.update(zip(pending, results))
    return tuple(map(index.__getitem__, keys))


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n < 128 or n < 16 * k:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # At least k positions meet the sample cutoff even on skewed inputs.
    stride = 1 << ((n // k).bit_length() // 2)
    floor = sorted(values[::stride], reverse=True)[k - 1]
    ahead = list(compress(range(n), map(gt, values, repeat(floor))))
    ahead.sort(key=values.__getitem__, reverse=True)
    if len(ahead) >= k:
        return tuple(ahead[:k])
    # Each search starts just past the last tie. No position is scanned twice.
    start = 0
    for _ in range(k - len(ahead)):
        i = values.index(floor, start)
        ahead.append(i)
        start = i + 1
    return tuple(ahead)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    source = conversion = last_values = None
    replies = []
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                source = None

        if source is not None and items == source[0]:
            replies.append(replies[-1])
            continue

        if len(items) < 16:
            if fields:
                values = tuple(post(score(x, fields.get)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
            index = None
        else:
            todo, index = _plan(items, source)
            if not todo:
                values = tuple(map(index.__getitem__, items))
            else:
                if fields:
                    raw = [score(x, fields.get) for x in todo]
                else:
                    raw = tuple(map(score, todo))

                # Different inputs and even new field states can project
                # to the same integers. Decide before invoking post.
                if conversion is not None and raw == conversion[0]:
                    cooked = conversion[1]
                else:
                    pending, table = _plan(raw, conversion)
                    if table is None:
                        cooked = tuple(map(post, raw))
                    else:
                        cooked = _scatter(raw, pending, map(post, pending), table)
                    conversion = raw, cooked, table
                values = cooked if index is None else _scatter(items, todo, cooked, index)

        source = items, values, index
        if not k:
            replies.append(values)
        elif values == last_values:
            replies.append(replies[-1])
        else:
            replies.append(_rank(values, k))
            last_values = values
    return tuple(replies)
