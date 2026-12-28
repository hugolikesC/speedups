"""Build a result table only where a batch shows reuse."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    size = len(items)
    if size < 32:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)

    from itertools import chain, filterfalse, repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _apply(function, items)
    if items[0] == items[-1] and items.count(items[0]) == size:
        return _apply(function, items[:1]) * size

    width = 2048
    table = {}
    parts = []
    for start in range(0, size, width):
        stop = start + width
        block = items[start:stop]
        if table and len(block) > 1 and block[0] in table:
            try:
                part = itemgetter(*block)(table)
            except KeyError:
                pass
            else:
                parts.append(part)
                continue

        distinct = dict.fromkeys(block)
        new = tuple(filterfalse(table.__contains__, distinct)) if table else distinct
        if len(new) == len(block):
            # Every position is new. Keep results only if the next block
            # starts with a key this block already paid to evaluate.
            part = _apply(function, block)
            parts.append(part)
            if stop < size and items[stop] in distinct:
                table = dict(zip(block, part))
            del distinct, new
            continue

        values = _apply(function, new)
        if len(table) + len(new) > width:
            # Keep just the current hits before installing the new values.
            table = {key: table[key] for key in distinct if key in table}
        table.update(zip(new, values))
        if len(distinct) == 1:
            parts.append((table[block[0]],) * len(block))
        else:
            parts.append(itemgetter(*block)(table))
        del distinct, new

    return parts[0] if len(parts) == 1 else tuple(chain.from_iterable(parts))
