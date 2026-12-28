"""Evaluate short pipelines directly and share work on repetitive batches."""


def _gather(score, post, fields, items, table):
    keys = dict.fromkeys(items)
    if len(table) + len(keys) > 4096:
        table.clear()
    missing = [x for x in keys if x not in table] if table else keys
    if missing:
        if fields is None:
            table.update(zip(missing, map(post, map(score, missing))))
        else:
            for x in missing:
                table[x] = post(score(x, fields.__getitem__))
    return tuple(map(table.__getitem__, items))


def _leaders(values, k, grouped):
    if k == 1:
        return (values.index(max(values)),)

    # A frequent maximum can fill the entire list without ordering lower bands.
    n = len(values)
    if grouped and k * 8 <= n:
        best = max(values)
        if values.count(best) >= k:
            picks = []
            start = 0
            for _ in range(k):
                pos = values.index(best, start)
                picks.append(pos)
                start = pos + 1
            return tuple(picks)

    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not initial and not k and len(frames) == 1:
        items = frames[0][1]
        if len(items) < 64:
            return (tuple(map(post, map(score, items))),)

    fields = dict(initial) if initial else None
    replies = []
    previous = None
    table = None
    for changes, items in frames:
        if changes:
            fields.update(changes)
            table = None
        elif items == previous:
            replies.append(replies[-1])
            continue
        previous = items
        n = len(items)

        if not n:
            replies.append(())
            continue
        if items[0] == items[-1] and items.count(items[0]) == n:
            if k:
                replies.append(tuple(range(k)))
            else:
                x = items[0]
                raw = score(x) if fields is None else score(x, fields.__getitem__)
                replies.append((post(raw),) * n)
            continue

        # Only a routing hint. The table, if used, covers every actual key.
        grouped = 64 <= n <= 4096 and len(set(items[:16])) <= 10
        if grouped:
            if table is None:
                table = {}
            values = _gather(score, post, fields, items, table)
        elif fields is None:
            pipeline = map(post, map(score, items))
            values = list(pipeline) if k else tuple(pipeline)
        else:
            values = [post(score(x, fields.__getitem__)) for x in items]

        replies.append(_leaders(values, k, grouped) if k else tuple(values))
    return tuple(replies)
