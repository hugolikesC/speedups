"""Fold exact cycles and gather scattered repeats from a small local table."""


def _apply(values, transform):
    n = len(values)
    if n < 32:
        return transform(values)

    # Both ends filter candidate shifts. Only a full check authorizes
    # copying an answer block, including a final partial cycle.
    first = values[0]
    shift = matches = 0
    prefix, suffix = values[:12], values[-12:]
    for _ in range(4):
        try:
            shift = values.index(first, shift + 1, n // 2 + 1)
        except ValueError:
            break
        matches += 1
        if values[shift:shift + 12] != prefix or values[-12 - shift:-shift] != suffix:
            continue
        if shift == 1:
            if values.count(first) == n:
                return transform(values[:1]) * n
            break
        copies, tail = divmod(n, shift)
        block = values[:shift]
        if block * copies + block[:tail] == values:
            result = transform(block)
            return result * copies + result[:tail]
        break

    # For a small alphabet, try gathering directly from observed keys.
    sample = prefix + values[12:-12:1 + n // 32] + suffix
    table = dict.fromkeys(sample)
    if 2 * len(table) > len(sample):
        if matches < 2 and len(table) + 1 >= len(sample):
            return transform(values)
        table = dict.fromkeys(values)

    from operator import itemgetter
    gather = itemgetter(*values)
    table.update(zip(table, transform(table)))
    try:
        return gather(table)
    except KeyError:
        # Complete the table once, without evaluating a sampled key again.
        missing = dict.fromkeys(values)
        for key in table:
            del missing[key]
        table.update(zip(missing, transform(missing)))
        return gather(table)


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))

    def last(keys):
        return tuple(map(finish, keys))

    def both(keys):
        return _apply(tuple(map(prepare, keys)), last)

    return _apply(items, both)
