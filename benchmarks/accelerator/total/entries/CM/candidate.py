"""Two-stage mapping with sparse ruler sampling and exact cycle checks."""


def _plan(keys):
    n = len(keys)
    if n > 16:
        step = int(n ** 0.5)
        # The differences between these positions cover every possible lag.
        marks = keys[:step] + keys[step::step]
        if (n - 1) % step:
            marks += keys[-1:]
        distinct = len(set(marks))
        if distinct == len(marks):
            return keys, None
        if distinct == 1 and keys.count(keys[0]) == n:
            return keys[:1], None

        # Check at most one short cycle. The sample alone never proves it.
        if distinct > 1 and keys[0] in marks[1:step + 1]:
            period = marks.index(keys[0], 1, step + 1)
            if (period > 1 and keys[-1] == keys[(n - 1) % period]
                    and keys[:step] == keys[period:period + step]
                    and keys[period:] == keys[:-period]):
                keys = keys[:period]
                if distinct == period:
                    return keys, None

    table = dict.fromkeys(keys)
    if len(table) == len(keys):
        return keys, None
    # Iterating the table supplies the distinct arguments in insertion order.
    return table, table


def _expand(keys, table, answers):
    if table is not None:
        table.update(zip(table, answers))
        if len(keys) <= 16:
            return tuple(map(table.__getitem__, keys))
        from operator import itemgetter
        return itemgetter(*keys)(table)
    cycle = tuple(answers)
    if len(cycle) == len(keys):
        return cycle
    copies, rest = divmod(len(keys), len(cycle))
    return cycle * copies + cycle[:rest]


def run(prepare, finish, items):
    if not items:
        return ()
    if len(items) == 1:
        return (finish(prepare(items[0])),)
    raw, outer = _plan(items)
    prepared = tuple(map(prepare, raw))
    if len(prepared) == 1:
        return (finish(prepared[0]),) * len(items)
    middle, inner = _plan(prepared)
    if len(middle) == 1:
        return (finish(prepared[0]),) * len(items)
    answers = map(finish, middle)
    if len(middle) < len(prepared):
        answers = _expand(prepared, inner, answers)
    return _expand(items, outer, answers)
