"""Use a bulk lookup to verify and expand a tentative set of representatives."""


def _repair(table, keys, batch):
    missing = tuple(set(keys).difference(table))
    if missing:
        table.update(zip(missing, batch(missing)))


def _expand(keys, batch):
    n = len(keys)
    if n < 2:
        return batch(keys)
    if n < 64:
        sample = keys
    else:
        step = 1 << (n.bit_length() // 2)
        sample = keys[:step] + keys[step:-step:step] + keys[-step:]

    table = dict.fromkeys(sample)
    distinct = len(table)
    if distinct == len(sample):
        return batch(keys)
    if distinct == 1:
        if len(sample) == n or keys.count(keys[0]) == n:
            return batch(keys[:1]) * n
        # The sample demonstrably missed a key.
        table = dict.fromkeys(keys)
    elif len(sample) < n and distinct * 4 > len(sample):
        # Many sample keys suggest that more will appear outside it.
        table = dict.fromkeys(keys)

    from operator import itemgetter
    gather = itemgetter(*keys)
    # Only values change during the update. The key order stays fixed.
    table.update(zip(table, batch(table)))
    try:
        return gather(table)
    except KeyError:
        pass

    # One repair suffices. Never evaluate a sampled key again here.
    _repair(table, keys, batch)
    return gather(table)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))

    def finish_group(values):
        return tuple(map(finish, values))

    previous = None

    def solve_group(raw):
        nonlocal previous
        values = tuple(map(prepare, raw))
        if previous is not None:
            # Disjoint raw groups can still share intermediate values.
            known = dict(zip(*previous))
            _repair(known, values, finish_group)
            if len(values) == 1:
                return (known[values[0]],)
            from operator import itemgetter
            return itemgetter(*values)(known)
        answers = _expand(values, finish_group)
        previous = values, answers
        return answers

    return _expand(items, solve_group)
