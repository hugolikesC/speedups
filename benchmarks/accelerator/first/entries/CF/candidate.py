"""Direct evaluation with optional compression at both integer boundaries."""


def _pack(items):
    n = len(items)
    if n < 8:
        return items
    if n >= 96:
        middle = n // 2
        sample = items[:24] + items[middle:middle + 24] + items[-16:]
        if len(set(sample)) == 64:
            return items
    keys = dict.fromkeys(items)
    return tuple(keys) if 8 * len(keys) <= 7 * n else items


def _expand(items, keys, results):
    if len(keys) == len(items):
        return results
    if len(keys) == 1:
        return results * len(items)
    table = dict(zip(keys, results))
    return tuple(map(table.__getitem__, items))


def _evaluate(fn, fields, keys):
    if fields is None:
        return tuple(map(fn, keys))
    return tuple(fn(x, lambda name: fields[name]) for x in keys)


def _column(fn, fields, keys, previous):
    # Only materialize a cross-frame table on evidence of overlap.
    if previous and keys == previous[0]:
        return previous
    if previous and len(keys) >= 8:
        old, results, table = previous
        if table is None and keys[0] in old:
            table = dict(zip(old, results))
        if table and keys[0] in table:
            try:
                values = tuple(map(table.__getitem__, keys))
            except KeyError:
                missing = dict.fromkeys(x for x in keys if x not in table)
                table.update(zip(missing, _evaluate(fn, fields, missing)))
                values = tuple(map(table.__getitem__, keys))
            return keys, values, table if len(table) <= 3 * len(keys) else None
    return keys, _evaluate(fn, fields, keys), None


def _first(values, target, k):
    positions = []
    start = 0
    for _ in range(k):
        pos = values.index(target, start)
        positions.append(pos)
        start = pos + 1
    return tuple(positions)


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if 4 * k <= n or values[0] == values[-1]:
        peak = max(values)
        count = values.count(peak)
        if count == n:
            return tuple(range(k))
        if count >= k:
            return _first(values, peak, k)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def _rank(items, keys, grades, k):
    if len(keys) == len(items):
        return _top(grades, k)
    # Compact keys follow first occurrences, even when several keys tie.
    peak = max(grades)
    winner = keys[grades.index(peak)]
    if k == 1:
        return (items.index(winner),)
    tied = grades.count(peak)
    if tied == len(keys):
        return tuple(range(k))
    if tied == 1 and items.count(winner) >= k:
        return _first(items, winner, k)
    return _top(_expand(items, keys, grades), k)


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    if len(frames) == 1 and len(frames[0][1]) < 8:
        changes, items = frames[0]
        if fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            fields.update(changes)
            values = tuple(post(score(x, lambda name: fields[name])) for x in items)
        return (_top(values, k) if k else values,)

    replies = []
    source = projection = None
    last_items = last_raw = last_grades = None
    for changes, items in frames:
        changed = False
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
        same = items == last_items
        if same and not changed:
            replies.append(replies[-1])
            continue

        # Reuse the layout even if an edit invalidated every source result.
        keys = source[0] if same else _pack(items)
        source = _column(score, fields, keys, None if changed else source)
        raw = source[1]
        if raw == last_raw:
            grades = last_grades
        else:
            distinct = _pack(raw)
            projection = _column(post, None, distinct, projection)
            grades = _expand(raw, distinct, projection[1])

        if same and grades == last_grades:
            replies.append(replies[-1])
        elif k:
            replies.append(_rank(items, keys, grades, k))
        else:
            replies.append(_expand(items, keys, grades))
        last_items, last_raw, last_grades = items, raw, grades
    return tuple(replies)
