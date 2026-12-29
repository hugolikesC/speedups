"""Reduce exact cycles and irregular repeats before each map."""


def _matches(keys, shift):
    return keys[-1] == keys[-shift - 1] and keys[shift:] == keys[:-shift]


def _reduce(keys):
    n = len(keys)
    first = keys[0]
    copies = keys.count(first)
    if copies == n:
        return keys[:1], None
    if copies > 1:
        period = keys.index(first, 1)
        # Reject implausible shifts before allocating the comparison slices.
        if (n - 1) // period + 1 == copies and _matches(keys, period):
            return keys[:period], None
        if copies >= 3:
            shift = keys.index(first, period + 1)
            turns, tail = divmod(n, shift)
            expected = 2 * turns + (tail > 0) + (tail > period)
            if copies == expected and _matches(keys, shift):
                return keys[:shift], None
    elif keys[-1] not in keys[-33:-1]:
        mid = n // 2
        if n < 64 or keys[mid] not in keys[mid + 1:mid + 33]:
            return keys, None

    # Reuse the ordered dictionary as the eventual answer table.
    table = dict.fromkeys(keys)
    if 8 * len(table) > 7 * n:
        return keys, None
    return table, table


def _expand(keys, table, values):
    if table is None:
        cycles, tail = divmod(len(keys), len(values))
        return values * cycles + values[:tail]
    table.update(zip(table, values))
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    if n == 1:
        return (finish(prepare(items[0])),)
    if n == 2:
        a, b = items
        if a == b:
            return (finish(prepare(a)),) * 2
        x, y = prepare(a), prepare(b)
        result = finish(x)
        return result, result if x == y else finish(y)

    raw, raw_table = _reduce(items)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * n
    middle = tuple(map(prepare, raw))
    chosen, mid_table = _reduce(middle)
    if len(chosen) == 1:
        return (finish(middle[0]),) * n

    answers = tuple(map(finish, chosen))
    if len(answers) < len(middle):
        answers = _expand(middle, mid_table, answers)
    if len(answers) < n:
        answers = _expand(items, raw_table, answers)
    return answers
