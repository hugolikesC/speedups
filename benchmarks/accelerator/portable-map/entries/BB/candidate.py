"""Carry a verified repeated pattern or a small set of results between blocks."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, keys, previous, prior, table):
    if table:
        try:
            return tuple(map(table.__getitem__, keys))
        except KeyError:
            pass

    sample = keys[::(len(keys) + 31) // 32]
    observed = set(sample)
    carry = previous and not observed.isdisjoint(previous[-32:])
    if not carry and len(observed) == len(sample):
        if not table or not any(map(table.__contains__, sample)):
            return _direct(function, keys)

    # Reserve room for the previous and current blocks outside the lookup.
    if len(table) + len(keys) + (len(previous) if carry else 0) > 3072:
        table.clear()
    if carry:
        table.update(zip(previous, prior))
    try:
        for key in dict.fromkeys(keys):
            if key not in table:
                table[key] = function(key)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(map(table.__getitem__, keys))


def run(function, items):
    if len(items) < 48:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    from itertools import repeat
    from operator import is_
    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    previous = prior = ()
    table = {}
    output = []
    for start in range(0, len(items), 512):
        block = items[start:start + 512]
        n = len(block)
        if block == previous[:n]:
            output.extend(prior[:n])
            continue

        step = n
        if block[0] in block[1:min(64, n // 2) + 1]:
            p = block.index(block[0], 1)
            if block[p:] == block[:-p]:
                step = p
        # An unaligned boundary can split the same cycle at a new phase.
        keys = block[:step]
        if step < n and keys == previous[-step:]:
            values = prior[-step:]
        else:
            values = _block(function, keys, previous, prior, table)
        if step < n:
            copies, tail = divmod(n, step)
            values = values * copies + values[:tail]
        if n == len(items):
            return values
        output.extend(values)
        previous, prior = block, values
    return tuple(output)
