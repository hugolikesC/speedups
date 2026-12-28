"""Direct evaluation with optional compression of either input sequence."""

from operator import itemgetter


def _evaluate(score, post, fields, keys, projections):
    """Suppress repeated post inputs when at least half the calls can be saved."""
    if len(keys) < 12:
        if fields:
            return tuple(post(score(x, fields.__getitem__)) for x in keys)
        return tuple(map(post, map(score, keys)))

    if fields:
        raw = tuple(score(x, fields.__getitem__) for x in keys)
    else:
        raw = tuple(map(score, keys))
    distinct = set(raw)
    if len(distinct) == 1:
        value = raw[0]
        if value not in projections:
            projections[value] = post(value)
        return (projections[value],) * len(raw)

    needed = distinct.difference(projections) if projections else distinct
    if len(needed) * 2 > len(raw):
        return tuple(map(post, raw))
    for value in needed:
        projections[value] = post(value)
    return itemgetter(*raw)(projections)


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 4 * k <= n:
        best = max(values)
        copies = values.count(best)
        if copies == n:
            return tuple(range(k))
        if copies >= k:
            # Successive searches scan disjoint intervals, including ties
            # contributed by different source keys.
            result = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                result.append(i)
                start = i + 1
            return tuple(result)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    sources = {}
    projections = {}
    previous = None
    previous_values = None
    keys = gather = None
    # A direct reply can seed a table if another frame actually arrives
    # with overlapping keys and unchanged field values.
    seed_table = False

    for changes, items in frames:
        changed = False
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
        same_order = items == previous
        if same_order and not changed:
            answers.append(answers[-1])
            continue
        if changed:
            sources.clear()
        elif seed_table and not keys.isdisjoint(items):
            sources.update(zip(previous, previous_values))
        seed_table = False

        n = len(items)
        if not same_order:
            keys = set(items) if n >= 8 else None
            gather = None

        if k and (n == 1 or (keys is not None and len(keys) == 1)):
            # Identical inputs tie under every field state.
            answers.append(tuple(range(k)))
            previous, previous_values = items, None
            continue
        if keys is None:
            values = _evaluate(score, post, fields, items, projections)
        elif len(keys) == 1:
            x = items[0]
            if x not in sources:
                raw = score(x, fields.__getitem__) if fields else score(x)
                if raw not in projections:
                    projections[raw] = post(raw)
                sources[x] = projections[raw]
            values = (sources[x],) * n
        else:
            needed = keys.difference(sources) if sources else keys
            if 2 * len(needed) > n:
                values = _evaluate(score, post, fields, items, projections)
                seed_table = True
            else:
                if needed:
                    missing = tuple(needed)
                    fresh = _evaluate(score, post, fields, missing, projections)
                    sources.update(zip(missing, fresh))
                if gather is None:
                    gather = itemgetter(*items)
                values = gather(sources)

        if not k:
            answers.append(values)
        elif values == previous_values:
            answers.append(answers[-1])
        else:
            answers.append(_top(values, k))
        previous, previous_values = items, values
    return tuple(answers)
