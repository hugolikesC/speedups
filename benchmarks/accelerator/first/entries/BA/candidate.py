"""Share postprocessing over the actual scores of one job."""

from itertools import chain, repeat


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _scores(score, fields, items):
    if fields:
        return tuple(map(score, items, repeat(fields.__getitem__)))
    return tuple(map(score, items))


def _uniform(row):
    return row[0] == row[-1] and row.count(row[0]) == len(row)


def _project(post, raw, k):
    if _uniform(raw):
        if k:
            return tuple(range(k))
        return (post(raw[0]),) * len(raw)
    if len(raw) == 2:
        a, b = post(raw[0]), post(raw[1])
        if k:
            return ((1, 0) if b > a else (0, 1))[:k]
        return a, b
    # This batch has just one order. No inverse index is needed if unique.
    keys = dict.fromkeys(raw)
    if len(keys) == len(raw):
        values = tuple(map(post, raw))
    else:
        # Only replace values. Both iterators keep the original key order.
        keys.update(zip(keys, map(post, keys)))
        values = tuple(map(keys.__getitem__, raw))
    return _top(values, k) if k else values


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()

    if len(frames) == 1:
        edits, items = frames[0]
        if not items:
            return ((),)
        n = len(items)
        uniform = n == 1 or _uniform(items)
        if uniform and k:
            return (tuple(range(k)),)
        fields = dict(initial) if initial else None
        if edits:
            fields.update(edits)
        if uniform:
            x = items[0]
            raw = score(x, fields.__getitem__) if fields else score(x)
            return ((post(raw),) * n,)
        return (_project(post, _scores(score, fields, items), k),)

    # A fixed source function allows composition before expanding duplicates.
    fields = dict(initial) if initial else None
    fixed = not initial or not any(edits for edits, _ in frames[1:])
    if fixed:
        if frames[0][0]:
            fields.update(frames[0][0])
        items_by_frame = tuple(items for _, items in frames)
        if k == 1 and max(map(len, items_by_frame)) == 1:
            return ((0,),) * len(frames)
        sources = dict.fromkeys(chain.from_iterable(items_by_frame))
        if not sources:
            return ((),) * len(frames)
        if k and len(sources) == 1:
            return (tuple(range(k)),) * len(frames)
        raw = _scores(score, fields, sources)
        if not k:
            values = _project(post, raw, 0)
            if _uniform(values):
                return tuple((values[0],) * len(items) for items in items_by_frame)
            sources.update(zip(sources, values))
            get = sources.__getitem__
            return tuple(tuple(map(get, items)) for items in items_by_frame)
        if _uniform(raw):
            return (tuple(range(k)),) * len(frames)
        sources.update(zip(sources, raw))
        get = sources.__getitem__

    # Defer post until all real score inputs are available. An empty row
    # represents either an empty map or a rank query proved to be all ties.
    rows = []
    total = 0
    for changes, items in frames:
        if changes and not fixed:
            fields.update(changes)
        if k and len(items) == 1:
            row = ()
        elif fixed:
            row = tuple(map(get, items))
        elif len(items) > 1 and _uniform(items):
            row = () if k else (score(items[0], fields.__getitem__),) * len(items)
        else:
            row = _scores(score, fields, items)
        if k and row and _uniform(row):
            row = ()
        rows.append(row)
        total += len(row)

    keys = dict.fromkeys(chain.from_iterable(rows))
    if not keys:
        return (tuple(range(k)),) * len(rows)
    if not k and len(keys) == 1:
        value = post(next(iter(keys)))
        return tuple((value,) * len(row) for row in rows)
    if len(keys) != total:
        keys.update(zip(keys, map(post, keys)))
        post = keys.__getitem__
    if not k:
        return tuple(tuple(map(post, row)) for row in rows)
    ties = tuple(range(k))
    return tuple(_top(tuple(map(post, row)), k) if row else ties for row in rows)
