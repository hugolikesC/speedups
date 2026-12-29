"""Compress verified cycles, then group irregular repeats when worthwhile."""


def _select(keys, probe):
    n = len(keys)
    key = keys[probe]
    first = keys.index(key)
    if first == probe:
        # A unique last key rules out a cycle, but an irregular prefix
        # may still contain many duplicates.
        if probe != n - 1 or keys.index(keys[n // 3]) == n // 3:
            return keys, None
    else:
        # The probe guarantees the second occurrence exists. Its distance
        # from the first is only a guess until the entire overlap agrees.
        step = keys.index(key, first + 1) - first
        if step == 1:
            if keys[0] == key == keys[-1] and keys.count(key) == n:
                return keys[:1], None
        elif 8 * step <= 7 * n and keys[step] == keys[0] and keys[-step - 1] == keys[-1]:
            base = keys[:step]
            copies, tail = divmod(n, step)
            periodic = keys[step:] == keys[:-step] if tail else base * copies == keys
            if periodic:
                # A period can itself contain heavy repetition.
                halfway = step // 2
                if base.index(base[halfway]) == halfway:
                    return base, None
                keys = base

    distinct = dict.fromkeys(keys)
    if 8 * len(distinct) > 7 * len(keys):
        return keys, None
    return distinct, keys


def _expand(size, work, order, results):
    if order:
        from operator import itemgetter

        # Only values change. The original insertion order stays fixed.
        work.update(zip(work, results))
        # Grouping requires at least two positions, so this returns a tuple.
        answers = itemgetter(*order)(work)
    else:
        answers = tuple(results)
    if len(answers) == size:
        return answers
    copies, tail = divmod(size, len(answers))
    return answers * copies + answers[:tail]


def run(prepare, finish, items):
    n = len(items)
    if n < 4:
        return tuple(map(finish, map(prepare, items)))
    # A raw cycle spanning at least two copies repeats at the midpoint.
    raw, raw_order = _select(items, n // 2)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * n
    prepared = tuple(map(prepare, raw))
    # The last key can also reveal more distant, partial repeats.
    work, order = _select(prepared, len(prepared) - 1)
    if len(work) == 1:
        return (finish(prepared[0]),) * n
    finished = _expand(len(prepared), work, order, map(finish, work))
    if len(raw) == n:
        return finished
    return _expand(n, raw, raw_order, finished)
