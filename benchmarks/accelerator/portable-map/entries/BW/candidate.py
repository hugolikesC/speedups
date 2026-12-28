"""One-batch mapping with exact block replay and bounded value reuse."""


def _apply(function, keys):
    results = tuple(map(function, keys))
    # map treats StopIteration from the callback as end of input.
    if len(results) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return results


def _block(function, block, table):
    size = len(block)
    if table and block[0] in table:
        try:
            return tuple(map(table.__getitem__, block))
        except KeyError:
            pass  # Only table reads have run so far.

    # A contiguous strip and spaced probes also catch off-stride periods.
    sample = block[:16] + block[16::16]
    if len(set(sample)) == len(sample) and (not table or table.keys().isdisjoint(sample)):
        return _apply(function, block)

    # A repeated first key suggests a period. Verify the entire overlap,
    # including the partial copy at the end, before shortening the input.
    try:
        period = block.index(block[0], 1, size // 2 + 1)
    except ValueError:
        period = size
    if period < size and block[period:] != block[:-period]:
        period = size
    pattern = block[:period]

    if len(table) > 1024:
        table.clear()
    keys = dict.fromkeys(pattern)
    missing = tuple(x for x in keys if x not in table) if table else keys
    values = _apply(function, missing)
    table.update(zip(missing, values))
    if len(missing) < period:
        values = tuple(map(table.__getitem__, pattern))
    if period == size:
        return values
    copies, tail = divmod(size, period)
    return values * copies + values[:tail]


def run(function, items):
    if len(items) < 64:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)

    from itertools import repeat
    from operator import is_
    if not all(map(is_, map(type, items), repeat(kind))):
        return _apply(function, items)

    table = {}
    previous = answers = ()
    output = []
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        if block == previous[:len(block)]:
            output.extend(answers[:len(block)])
        else:
            answers = _block(function, block, table)
            previous = block
            output.extend(answers)
    return tuple(output)
