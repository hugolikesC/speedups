from itertools import islice


def _reorder(rows, keys, secondary, count):
    size = len(keys)
    order = sorted(range(size), key=keys.__getitem__)
    result = []
    i = 0
    while i < count:
        first = order[i]
        value = keys[first]
        j = i + 1
        while j < size and keys[order[j]] == value:
            j += 1
        if j == i + 1:
            result.append(rows[first])
        else:
            group = [rows[index] for index in order[i:j]]
            group.sort(key=secondary)
            result.extend(group[:count - i])
        i = j
    return tuple(result)


def rank(rows, primary, secondary, limit=None):
    size = len(rows)
    count = size if limit is None else min(limit, size)
    if not count or size < 2:
        return rows[:count]
    if primary is secondary:
        return tuple(sorted(rows, key=primary)[:count])

    source = iter(rows)
    last = primary(next(source))
    keys = [last]
    ties = []
    start = None
    prefix = source if count == size else islice(source, count - 1)
    for value in map(primary, prefix):
        if value > last:
            if start is not None:
                ties.append((start, len(keys)))
                start = None
            last = value
        elif value == last:
            if start is None:
                start = len(keys) - 1
        else:
            keys.append(value)
            keys.extend(map(primary, source))
            return _reorder(rows, keys, secondary, count)
        keys.append(value)

    # The prefix already supplies count rows at or below its last key.
    if count < size:
        extra = []
        lower = False
        for row in source:
            value = primary(row)
            if value <= last:
                extra.append(row)
                keys.append(value)
                if value < last:
                    lower = True
        if extra:
            rows = rows[:count] + tuple(extra)
            if lower:
                return _reorder(rows, keys, secondary, count)
            if start is None:
                start = count - 1

    if start == 0:
        return tuple(sorted(rows[:len(keys)], key=secondary)[:count])
    if start is not None:
        ties.append((start, len(keys)))
    if not ties:
        return rows[:count]

    del keys
    result = list(rows[:count])
    for left, right in ties:
        group = sorted(rows[left:right], key=secondary)
        if right > count:
            del group[count - left:]
        result[left:right] = group
    return tuple(result)
