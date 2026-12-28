"""Direct maps with optional exact sharing inside one job."""

from operator import itemgetter


class _Lookup(dict):
    __slots__ = ("fn", "fields")

    def __init__(self, fn, fields):
        self.fn = fn
        self.fields = fields

    def __missing__(self, key):
        if self.fields is None:
            value = self.fn(key)
        else:
            value = self.fn(key, self.fields.__getitem__)
        self[key] = value
        return value


def _stage(fn, keys, fields, previous):
    """Sample actual stage inputs. Materialize a lookup only on evidence."""
    if previous is not None and keys == previous[1]:
        return previous
    n = len(keys)
    sample = keys[::(n + 23) // 24]
    seen = set(sample)
    table = None
    if previous is not None:
        prior, old_keys, old_values, old_table = previous
        if len(old_keys) <= 2 * n and 2 * len(seen & prior) >= len(seen):
            if old_table is not None and len(old_table) <= 2 * n:
                table = old_table
            else:
                table = _Lookup(fn, fields)
                table.update(zip(old_keys, old_values))
    if table is None and len(sample) - len(seen) >= 2:
        table = _Lookup(fn, fields)

    if table is not None:
        # Every key is looked up exactly, including those outside the sample.
        values = itemgetter(*keys)(table)
    elif fields is None:
        values = tuple(map(fn, keys))
    else:
        values = [fn(x, fields.__getitem__) for x in keys]
    return seen, keys, values, table


def _rank(values, k, table):
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    if table is not None and len(table) <= 8 and 8 * k <= len(values):
        # Every current result is in the post table. Older bands can be
        # absent, so take positions only from this frame's actual values.
        winners = []
        for band in sorted(set(table.values()), reverse=True):
            start = 0
            while len(winners) < k:
                try:
                    pos = values.index(band, start)
                except ValueError:
                    break
                winners.append(pos)
                start = pos + 1
            if len(winners) == k:
                return tuple(winners)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    last = first = second = None
    answers = []
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                # Only raw-to-final results survive a field change.
                last = first = None
        if items == last:
            answers.append(answers[-1])
            continue
        last = items
        n = len(items)
        if not n:
            answers.append(())
            continue
        if items[0] == items[-1] and items.count(items[0]) == n:
            if k:
                answers.append(tuple(range(k)))
            else:
                x = items[0]
                raw = score(x) if fields is None else score(x, fields.__getitem__)
                answers.append((post(raw),) * n)
            continue

        table = None
        if n < 128:
            if fields is None:
                values = tuple(map(post, map(score, items)))
            else:
                values = [post(score(x, fields.__getitem__)) for x in items]
                if not k:
                    values = tuple(values)
        else:
            first = _stage(score, items, fields, first)
            second = _stage(post, first[2], None, second)
            values = second[2]
            table = second[3]
        answers.append(_rank(values, k, table) if k else values)
    return tuple(answers)
