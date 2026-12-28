"""Bounded, ordered grouping for a single pure map."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 24:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not bytes and kind is not str and kind is not int:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    width = 4096 if n <= 4096 else 2048
    table = {}
    deferred = None
    output = []
    for start in range(0, n, width):
        block = items[start:start + width]
        size = len(block)
        if deferred is not None:
            # A unique block already has ordered keys and a parallel answer.
            if block[0] in table or block[-1] in table:
                table.update(zip(table, deferred))
            else:
                table = {}
            deferred = None

        if table:
            try:
                hits = itemgetter(*block)(table) if size > 1 else (table[block[0]],)
            except KeyError:
                pass
            else:
                output.extend(hits)
                continue

        group = dict.fromkeys(block)
        if len(group) == size and (not table or table.keys().isdisjoint(group)):
            row = deferred = _direct(function, block)
        else:
            try:
                if table:
                    for key in group:
                        group[key] = table[key] if key in table else function(key)
                else:
                    for key in group:
                        group[key] = function(key)
            except StopIteration as error:
                raise RuntimeError("callback raised StopIteration") from error
            if len(group) == 1:
                row = (group[block[0]],) * size
            else:
                row = itemgetter(*block)(group)
        if n == size:
            return row
        output.extend(row)
        table = group
    return tuple(output)
