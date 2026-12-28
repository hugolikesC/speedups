"""Direct batches with optional grouping at either side of score."""

from heapq import nlargest


_SMALL = 48
_LIMIT = 4096


def _plan(xs, previous):
    """Return keys to compute, optional scatter table, and any ready answer."""
    n = len(xs)
    table = None
    if previous:
        old, results, table = previous
        if xs == old:
            return (), table, results
        # A prior direct pass already paid for these values. Index them
        # only on evidence that a later request contains the same keys.
        if (table is None and n <= 2 * len(old) and len(old) <= min(_LIMIT, 2 * n)
                and xs[0] in old and xs[n // 2] in old):
            table = dict(zip(old, results))

    if table is None:
        # Sample a short run and spaced positions. Raise the evidence
        # requirement for small batches, which have fewer possible savings.
        sample = xs[:16] + xs[16::(n + 15) // 16]
        if (len(sample) - len(set(sample))) * n < 512:
            return xs, None, None
    else:
        try:
            return (), table, tuple(map(table.__getitem__, xs))
        except KeyError:
            pass

    wanted = set(xs)
    missing = wanted if table is None else wanted.difference(table)
    if 4 * len(missing) > 3 * n:
        # The hint was misleading. Do not pay for table writes and scatter.
        return xs, None, None
    if table is None:
        table = {}
    elif len(table) + len(missing) > _LIMIT:
        table = {x: table[x] for x in wanted - missing}
    return tuple(missing), table, None


def _expand(xs, keys, table, values):
    table.update(zip(keys, values))
    if len(table) == 1:
        return (table[xs[0]],) * len(xs)
    return tuple(map(table.__getitem__, xs))


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if k * 16 <= n:
        # Enough copies of the maximum settle every place. Each search
        # resumes one past the previous match, including on long ties.
        best = max(values)
        if values.count(best) >= k:
            winners = []
            start = 0
            for _ in range(k):
                index = values.index(best, start)
                winners.append(index)
                start = index + 1
            return tuple(winners)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    source = finish = last_values = None
    replies = []
    for changes, items in frames:
        if changes:
            # Check a singleton cheaply. Larger edits can conservatively
            # retire the entire source table, even for a no-op.
            if len(changes) > 1 or fields[changes[0][0]] != changes[0][1]:
                fields.update(changes)
                source = None
        n = len(items)
        if _SMALL <= n <= _LIMIT:
            keys, table, values = _plan(items, source)
        elif source and items == source[0]:
            replies.append(replies[-1])
            continue
        elif n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
            keys, table, values = items[:1], {}, None
        else:
            keys, table, values = items, None, None
        if values is None:
            if not _SMALL <= len(keys) <= _LIMIT:
                if fields is None:
                    computed = tuple(map(post, map(score, keys)))
                else:
                    computed = tuple([post(score(x, fields.__getitem__)) for x in keys])
            else:
                # Distinct inputs can still collapse after score. Probe
                # only actual intermediate results, never a pilot call.
                if fields is None:
                    raw = tuple(map(score, keys))
                else:
                    raw = tuple([score(x, fields.__getitem__) for x in keys])
                todo, memo, computed = _plan(raw, finish)
                if computed is None:
                    computed = tuple(map(post, todo))
                    if memo is not None:
                        computed = _expand(raw, todo, memo, computed)
                finish = raw, computed, memo
            values = computed if table is None else _expand(items, keys, table, computed)

        source = items, values, table
        if not k:
            replies.append(values)
        elif values == last_values:
            replies.append(replies[-1])
        else:
            replies.append(_top(values, k))
        last_values = values
    return tuple(replies)
