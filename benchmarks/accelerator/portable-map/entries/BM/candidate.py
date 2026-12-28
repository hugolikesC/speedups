"""Map with ordered lookups carried between neighboring blocks."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _refresh(function, block, old):
    new = dict.fromkeys(block)
    try:
        for key in new:
            new[key] = old[key] if key in old else function(key)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return new


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_, itemgetter
    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    answer = []
    table = {}
    previous = values = ()
    prior = set()
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if block == previous:
            answer.extend(values)
            continue
        if len(block) == 1:
            key = block[0]
            answer.append(table[key] if key in table else _direct(function, block)[0])
            break

        reuse = table and (block[0] in table or block[-1] in table)
        if not reuse:
            width = 160 if kind is bytes and len(block[0]) == 1 else 32
            sample = block if len(block) <= 2 * width else block[:width] + block[-width:]
            seen = set(sample)
            adjacent = not table and 2 * len(seen & prior) >= len(seen)
            if adjacent:
                table = dict(zip(previous, values))
            reuse = adjacent or len(seen) < len(sample)
            prior = set() if reuse else seen

        if reuse:
            gather = itemgetter(*block)
            values = None
            if table:
                try:
                    values = gather(table)
                except KeyError:
                    pass
            if values is None:
                table = _refresh(function, block, table)
                values = gather(table)
        else:
            table = {}
            values = _direct(function, block)
        if n <= 2048:
            return values
        answer.extend(values)
        previous = block
    return tuple(answer)
