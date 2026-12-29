"""Fold verified periods and scattered repeats at either mapping stage."""


def _repeat_seen(keys):
    n = len(keys)
    if n < 4:
        return False
    if keys[0] == keys[1] or keys[-2] == keys[-1]:
        return True
    s = int(n ** 0.5)
    # Prefix indices and multiples of s cover every gap through n - s.
    # In odd rows check a neighbor. In even rows move across the row.
    d = s + 1
    sample = keys[:s] + keys[s::s] + keys[d::2*s] + keys[2*d:s*d:2*d]
    return len(set(sample)) < len(sample)


def _fold(keys):
    n = len(keys)
    if not _repeat_seen(keys):
        return None
    # A period saving at least a quarter must repeat this position.
    pivot = 3 * n // 4
    anchor = keys[pivot]
    first = keys.index(anchor)
    if first < pivot:
        if first == 0 and keys[1] == anchor == keys[-1] and keys.count(anchor) == n:
            return keys[:1], (), n
        # Jump over a tight cluster. The pivot guarantees another match.
        step = 1
        while first + step < pivot and keys[first + step] == anchor:
            step *= 2
        if first + step <= pivot:
            p = keys.index(anchor, first + step) - first
            if (keys[p] == keys[0] and keys[-1 - p] == keys[-1]
                    and keys[p:] == keys[:-p]):
                keys = keys[:p]
                if not _repeat_seen(keys):
                    return keys, (), n
    table = dict.fromkeys(keys)
    if 4 * len(table) <= 3 * len(keys):
        return table, keys, n
    return (keys, (), n) if len(keys) < n else None


def _expand(plan, results):
    keys, order, n = plan
    if order:
        from operator import itemgetter
        # Replace values only. Key order stays fixed during both traversals.
        keys.update(zip(keys, results))
        block = itemgetter(*order)(keys)
    else:
        block = tuple(results)
    if len(block) == n:
        return block
    copies, tail = divmod(n, len(block))
    return block * copies + block[:tail]


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    raw = _fold(items)
    middle = tuple(map(prepare, raw[0] if raw else items))
    prepared = _fold(middle)
    results = map(finish, prepared[0] if prepared else middle)
    answers = _expand(prepared, results) if prepared else tuple(results)
    return _expand(raw, answers) if raw else answers
