"""Keep the direct map intact until a region shows evidence of reuse."""


def _mapped(function, source):
    values = tuple(map(function, source))
    # map treats a callback's StopIteration as the end of its input.
    if len(values) != len(source):
        raise RuntimeError("callback raised StopIteration")
    return values


def _repeats(items, start, stop):
    if stop - start < 32:
        return False
    sample = (items[start:start + 12] + items[start + 12:stop - 12:32]
              + items[stop - 12:stop])
    return len(sample) - len(set(sample)) >= 2


def _gather(function, block):
    n = len(block)
    if block[0] == block[-1] and block.count(block[0]) == n:
        return _mapped(function, block[:1]) * n
    table = dict.fromkeys(block)
    if 8 * len(table) > 7 * n:
        return _mapped(function, block)

    from operator import itemgetter
    # Only values change, so both passes see the same first-occurrence order.
    table.update(zip(table, _mapped(function, table)))
    return itemgetter(*block)(table)


def run(function, items):
    n = len(items)
    if n < 96:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _mapped(function, items)
    for item in items:
        if type(item) is not kind:
            return _mapped(function, items)

    output = None
    limit = 4096
    for start in range(0, n, limit):
        stop = min(start + limit, n)
        if _repeats(items, start, stop):
            if n <= limit:
                return _gather(function, items)
            if output is None:
                # Consume the preceding blocks together without slicing them.
                from itertools import islice
                output = list(map(function, islice(items, start)))
                if len(output) != start:
                    raise RuntimeError("callback raised StopIteration")
            output.extend(_gather(function, items[start:stop]))
        elif output is not None:
            output.extend(_mapped(function, items[start:stop]))
    if output is None:
        return _mapped(function, items)
    return tuple(output)
