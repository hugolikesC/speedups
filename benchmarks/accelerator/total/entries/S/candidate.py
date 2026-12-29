"""Reduce inputs and prepared keys independently, then restore both orders."""


def _pool(values):
    n = len(values)
    first = values[0]
    if first == values[-1] == values[n // 2] and values.count(first) == n:
        return values[:1], False

    if n > 32:
        # Widely spaced pairs expose both scattered repeats and local runs.
        step = 1 + 2 * int(n ** 0.5 / 3)
        sample = values[::step] + values[1::step]
        if len(set(sample)) + 1 >= len(sample):
            # Two identical halves may be sampled at disjoint offsets.
            half = n // 2
            if (n % 2 == 0 and first == values[half] and values[half - 1] == values[-1]
                    and values[:half] == values[half:]):
                return values[:half], False
            return values, False

        # A repeated prefix can be expanded by tuple repetition, even with
        # an incomplete final cycle. The full shifted equality is essential.
        try:
            width = values.index(first, 1)
        except ValueError:
            width = n
        if (1 < width <= n // 2 and values[1] == values[width + 1]
                and values[-1] == values[-1 - width]
                and values[width:] == values[:-width]):
            return values[:width], False

    table = dict.fromkeys(values)
    if len(table) == n:
        return values, False
    return table, True


def _restore(values, pool, grouped, answers):
    if grouped:
        # Only replace values. The keys and their encounter order stay fixed.
        pool.update(zip(pool, answers))
        return map(pool.__getitem__, values)
    if len(pool) == len(values):
        return answers
    cycles, extra = divmod(len(values), len(pool))
    block = tuple(answers)
    return block * cycles + block[:extra]


def run(prepare, finish, items):
    if len(items) < 2:
        return tuple(map(finish, map(prepare, items)))
    raw, grouped = _pool(items)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * len(items)
    prepared = tuple(map(prepare, raw))
    shared, merged = _pool(prepared)
    if len(shared) == 1:
        return (finish(prepared[0]),) * len(items)
    finished = _restore(prepared, shared, merged, map(finish, shared))
    return tuple(_restore(items, raw, grouped, finished))
