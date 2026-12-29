"""Fold clustered keys before building ordered tables at either stage."""


def _plan(keys):
    """Return work keys, lookup order, optional run lengths and copy count."""
    n = len(keys)
    middle = keys[n // 2]
    copies = keys.count(middle)
    if copies == n:
        return keys[:1], None, None, n
    if copies == 1 and keys[0] != keys[1] and keys[-1] != keys[-2]:
        return keys, None, None, 1

    # A frequency suggests a period. Only equality of the whole tuple proves it.
    if copies > 1 and keys[0] != keys[1]:
        width, extra = divmod(n, copies)
        if not extra and keys[width] == keys[0]:
            prefix = keys[:width]
            if prefix * copies == keys:
                return prefix, None, None, copies

    lengths = None
    if (n >= 64 and keys[:16].count(keys[0]) == 16
            and keys[n // 2:n // 2 + 16].count(middle) == 16):
        from itertools import groupby
        runs, lengths = [], []
        for key, group in groupby(keys):
            runs.append(key)
            lengths.append(len(list(group)))
            if 12 * len(runs) > n:  # Even the final average would be too short.
                lengths = None
                break
        if lengths is not None:
            keys = runs

    table = dict.fromkeys(keys)
    if 4 * len(table) > 3 * len(keys):
        return keys, None, lengths, 1
    return table, keys, lengths, 1


def _expand(plan, answers):
    work, order, lengths, copies = plan
    if order is not None:
        # Replace existing values without inserting or removing keys.
        work.update(zip(work, answers))
        answers = map(work.__getitem__, order)
    if lengths is not None:
        from itertools import chain, repeat
        answers = chain.from_iterable(map(repeat, answers, lengths))
    if copies > 1:
        return tuple(answers) * copies
    return answers


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        return tuple(map(finish, map(prepare, items)))
    first = _plan(items)
    if len(first[0]) == 1:
        return (finish(prepare(items[0])),) * n
    values = tuple(map(prepare, first[0]))
    second = _plan(values)
    if len(second[0]) == 1:
        return (finish(values[0]),) * n
    results = map(finish, second[0])
    return tuple(_expand(first, _expand(second, results)))
