"""Evaluate integer batches directly and materialize a lookup only on reuse."""


class _Observed(dict):
    """Lazily copy just the fields read since the last invalidation."""

    __slots__ = ("current",)

    def __init__(self, current):
        self.current = current

    def __missing__(self, name):
        value = self.current[name]
        self[name] = value
        return value


def _direct(score, post, fields, keys):
    if fields is None:
        return tuple(map(post, map(score, keys)))
    return tuple(post(score(x, fields.__getitem__)) for x in keys)


def _batch(items, table, evaluate):
    n = len(items)
    if table is not None:
        try:
            return tuple(map(table.__getitem__, items)), table
        except KeyError:
            pass

    if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
        return evaluate((items[0],)) * n, table
    if n < 12:
        return evaluate(items), table
    if table is None and n > 48 and items[0] != items[n // 2]:
        # Adjacent keys catch runs that a regular stride can step over.
        # No callbacks are run to decide whether to count distinct keys.
        stride = (n + 39) // 40
        sample = items[:8] + items[8::stride]
        if len(set(sample)) == len(sample):
            return evaluate(items), None

    distinct = dict.fromkeys(items)
    if table is None:
        missing = distinct
    else:
        missing = [x for x in distinct if x not in table]
    if 4 * len(missing) > 3 * n:
        return evaluate(items), None

    values = evaluate(missing)
    if table is None:
        table = distinct
    table.update(zip(missing, values))
    return tuple(map(table.__getitem__, items)), table


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    lookup = values.__getitem__
    if n >= 128 and 8 * k <= n:
        # Approximately sqrt(n*k) positions give a valid threshold. Later
        # ties at that threshold always lose to the earlier prefix.
        cut = 1 << ((n * k).bit_length() // 2)
        head = sorted(range(cut), key=lookup, reverse=True)[:k]
        floor = values[head[-1]]
        if values[head[0]] == floor == max(values):
            return tuple(head)
        head += [i for i in range(cut, n) if values[i] > floor]
        if len(head) == k:
            return tuple(head)
        head.sort(key=lookup, reverse=True)
        return tuple(head[:k])
    return tuple(sorted(range(n), key=lookup, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    current = dict(initial) if initial else None
    if len(frames) == 1 and len(frames[0][1]) < 12:
        changes, items = frames[0]
        if changes:
            current.update(changes)
        values = _direct(score, post, current, items)
        return (_top(values, k) if k else values,)

    observed = _Observed(current) if initial and len(frames) > 1 else None
    fields = current if observed is None else observed
    source = transformed = previous = ranked = None
    exact_keys = False
    replies = []

    def finish(raw):
        return tuple(map(post, raw))

    def compute(keys):
        nonlocal transformed
        if transformed is None and len(keys) < 12:
            return _direct(score, post, fields, keys)
        if fields is None:
            raw = tuple(map(score, keys))
        else:
            raw = [score(x, fields.__getitem__) for x in keys]
        result, transformed = _batch(raw, transformed, finish)
        return result

    for changes, items in frames:
        refresh = False
        if changes:
            if observed:
                for name, value in changes:
                    if name in observed and observed[name] != value:
                        observed.clear()
                        refresh = exact_keys and items == previous
                        previous = None
                        if not refresh:
                            source = None
                            exact_keys = False
                        break
            current.update(changes)
        if not items:
            replies.append(())
            continue
        if items == previous:
            replies.append(reply)
            continue

        # A direct pass left real results that can seed a table if the next
        # request appears to rearrange the same keys.
        if (source is None and previous and len(items) >= 12
                and len(previous) <= 2 * len(items)
                and items[0] in previous and items[-1] in previous):
            source = dict(zip(previous, values))
        if refresh:
            # Retain only the grouping. Replace every stale value before use.
            source.update(zip(source, compute(source)))
            values = tuple(map(source.__getitem__, items))
        else:
            cold = source is None
            values, source = _batch(items, source, compute)
            # Only a newly built table is guaranteed to have no extra keys.
            exact_keys = cold and source is not None
        if not k:
            reply = values
        elif values != ranked:
            reply = _top(values, k)
            ranked = values
        replies.append(reply)
        previous = items
    return tuple(replies)
