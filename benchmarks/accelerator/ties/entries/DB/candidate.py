def rank(rows, primary, secondary, limit=None):
    """Return a stable prefix ordered by two keys, preserving row identity."""
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return rows
    stop = n if limit is None else min(n, limit)

    first = {}
    ties = {}
    distinct = 0
    for row in rows:
        key = primary(row)
        head = first.setdefault(key, row)
        # Growth detects insertion even when the same row occurs twice.
        size = len(first)
        if size != distinct:
            distinct = size
            continue
        group = ties.get(key)
        if group is None:
            ties[key] = [head, row]
        else:
            group.append(row)

    if stop == 1:
        keys = (min(first),)
    else:
        keys = sorted(first)
        if stop < distinct:
            del keys[stop:]
    if not ties:
        return tuple(map(first.get, keys))

    result = []
    for key in keys:
        group = ties.get(key)
        if group is None:
            result.append(first[key])
        else:
            needed = stop - len(result)
            if primary is not secondary:
                if needed == 1:
                    result.append(min(group, key=secondary))
                    break
                group.sort(key=secondary)
            if needed < len(group):
                del group[needed:]
            result.extend(group)
        if len(result) == stop:
            break
    return tuple(result)
