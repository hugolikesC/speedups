"""Adjacent reuse for short maps and independent grouping at each stage."""


def _compact(keys):
    n = len(keys)
    if n > 64:
        # Disjoint end runs and a spaced view of the interior.
        width = int(n ** 0.5)
        sample = keys[:width] + keys[width:-width:width] + keys[-width:]
        if len(set(sample)) == len(sample):
            return None
    table = dict.fromkeys(keys)
    return table if 2 * len(table) <= n else None


def _expand(keys, table):
    if len(keys) < 128:
        return tuple(map(table.__getitem__, keys))
    from operator import itemgetter
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    last = items[0]
    if n == 1 or (last == items[-1] and items.count(last) == n):
        return (finish(prepare(last)),) * n

    if n <= 16:
        # Keep the last input and two most recent distinct prepared keys.
        current = older = prepare(last)
        answer = saved = finish(current)
        if n == 2:
            key = prepare(items[1])
            return answer, answer if key == current else finish(key)
        result = [answer]
        for item in items[1:]:
            if item != last:
                last = item
                key = prepare(item)
                if key != current:
                    new = saved if key == older else finish(key)
                    older, current = current, key
                    saved, answer = answer, new
            result.append(answer)
        return tuple(result)

    raw = _compact(items)
    prepared = tuple(map(prepare, items if raw is None else raw))
    first = prepared[0]
    if first == prepared[-1] and prepared.count(first) == len(prepared):
        return (finish(first),) * n

    converted = _compact(prepared)
    if converted is None:
        values = tuple(map(finish, prepared))
    else:
        for key in converted:
            converted[key] = finish(key)
        values = _expand(prepared, converted)

    if raw is None:
        return values
    # Updating existing entries preserves the order used by map(prepare, raw).
    raw.update(zip(raw, values))
    return _expand(items, raw)
