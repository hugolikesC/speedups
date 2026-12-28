"""Dense source indexing with application-specific prefix construction."""

from itertools import repeat
from operator import floordiv


def _columns(sources, sizes):
    # Only the positions of tabs affect the result. Canonicalize short labels
    # in C so identical layouts can reuse a tuple even across source IDs.
    mask = b'\x00' * 9 + b'\x09' + b'\x00' * 246
    layouts = {}
    result = []
    for text, n in zip(sources, sizes):
        if not n:
            result.append(())
            continue
        key = text[:n].translate(mask)
        answer = layouts.get(key)
        if answer is None:
            column = 0
            values = []
            for ch in key:
                if ch:
                    column |= 7
                column += 1
                values.append(column)
            answer = layouts[key] = tuple(values)
        result.append(answer)
    return result


def _inventory(source, n):
    stock, cap, week = source
    levels = []
    weeks, tail = divmod(n, 7)
    for index in range(weeks):
        start = stock
        for delta in week:
            stock += delta
            if stock < 0:
                stock = 0
            elif stock > cap:
                stock = cap
            levels.append(stock)
        if stock == start:
            # Every later week starts at the same stock and weekday.
            cycle = tuple(levels[-7:])
            return tuple(levels) + cycle * (weeks - index - 1) + cycle[:tail]
    for delta in week[:tail]:
        stock += delta
        if stock < 0:
            stock = 0
        elif stock > cap:
            stock = cap
        levels.append(stock)
    return tuple(levels)


def _line(source, n):
    y, end, width = source
    rise = end - y
    if not rise:
        return (y,) * n
    # Incorporate the intercept and rounding offset before advancing x.
    first = y * width + width // 2
    numerators = range(first, first + n * rise, rise)
    return tuple(map(floordiv, numerators, repeat(width)))


def competitor(payload):
    tag, sources, queries = payload
    if not queries:
        return ()
    limits = [0] * len(sources)
    for i, n in queries:
        if n > limits[i]:
            limits[i] = n

    if tag == 'columns':
        full = _columns(sources, limits)
    else:
        draw = _inventory if tag == 'inventory' else _line
        full = [draw(src, n) if n else () for src, n in zip(sources, limits)]

    # For a small gather, slicing directly avoids a dictionary of pair keys.
    # Bound its potential traffic to 16,384 result slots.
    if len(queries) * max(limits) <= 16384:
        return tuple([full[i][:n] for i, n in queries])

    # For large gathers cache by length within each source. The maximum is
    # already materialized, so these slot arrays scale with existing output.
    tables = [[None] * n + [values] for n, values in zip(limits, full)]
    replies = []
    for i, n in queries:
        table = tables[i]
        answer = table[n]
        if answer is None:
            answer = table[n] = table[-1][:n]
        replies.append(answer)
    return tuple(replies)
