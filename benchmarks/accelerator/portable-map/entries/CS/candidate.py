"""Bounded reuse for a single ordered map."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("map callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 24:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import filterfalse, repeat
    from operator import is_, itemgetter

    if not all(map(is_, repeat(kind), map(type, items))):
        return _direct(function, items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    table = {}
    output = []
    previous = ()
    pending = False
    for start in range(0, n, 1024):
        block = items[start:start + 1024]
        if block == previous:
            output.extend(reply)
            continue

        size = len(block)
        first = block[0]
        if pending and first in previous:
            # Index the preceding direct pass only when overlap becomes visible.
            table.update(zip(previous, reply))
        reuse = first in table or block[size // 2] in table
        if not reuse:
            step = max(2, size // 32)
            probe = block[::step] + block[1::step]
            reuse = len(set(probe)) < len(probe)

        if reuse:
            gather = itemgetter(*block)
            if not table:
                order = dict.fromkeys(block)
                table.update(zip(order, _direct(function, order)))
            try:
                selected = gather(table)
            except KeyError:
                order = dict.fromkeys(block)
                missing = tuple(filterfalse(table.__contains__, order))
                if len(table) + len(missing) > 4096:
                    table = {x: table[x] for x in order if x in table}
                table.update(zip(missing, _direct(function, missing)))
                selected = gather(table)
            reply = (selected,) if size == 1 else selected
        else:
            if len(table) + size > 4096:
                table.clear()
            reply = _direct(function, block)

        if size == n:
            return reply
        output.extend(reply)
        previous = block
        pending = not reuse
    return tuple(output)
