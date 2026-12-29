"""Collapse repeated keys at either stage and expand the answer once."""


def _groups(values):
    size = len(values)
    first = values[0]
    if first == values[-1] == values[size // 2] and values.count(first) == size:
        return {first: None}

    # Look for both clusters at the edges and repeats across the interior.
    if size >= 64:
        step = 1 << ((size.bit_length() - 1) // 2)
        sample = values[:step] + values[step:-step:step] + values[-step:]
        if len(set(sample)) == len(sample):
            return None

    groups = dict.fromkeys(values)
    if 8 * len(groups) <= 7 * size:
        return groups
    return None


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        return tuple(map(finish, map(prepare, items)))

    raw = _groups(items)
    if raw is not None and len(raw) == 1:
        return (finish(prepare(items[0])),) * n

    # Keep only one intermediate per retained source position.
    middle = tuple(map(prepare, items if raw is None else raw))
    prepared = _groups(middle)
    if prepared is None:
        answers = map(finish, middle)
    elif len(prepared) == 1:
        return (finish(middle[0]),) * n
    else:
        # Replace existing values only. Both iterators follow key order.
        prepared.update(zip(prepared, map(finish, prepared)))
        answers = map(prepared.__getitem__, middle)

    if raw is not None:
        # Stream final values directly into the original source dictionary.
        raw.update(zip(raw, answers))
        answers = map(raw.__getitem__, items)
    return tuple(answers)
