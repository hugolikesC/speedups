"""A bounded batch map that can index an earlier block after seeing reuse."""


def _direct(function, items):
    values = tuple(map(function, items))
    # A callback's StopIteration can look like normal exhaustion of map.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _eligible(items):
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    for x in items:
        if type(x) is not kind:
            return False
    return True


def _reuse(function, block, table):
    if table:
        try:
            return tuple(map(table.__getitem__, block))
        except KeyError:
            pass

    keys = dict.fromkeys(block)
    if table:
        missing = tuple(x for x in keys if x not in table)
        if len(table) + len(missing) > 4096:
            table.clear()
            missing = keys
    else:
        missing = keys
    table.update(zip(missing, _direct(function, missing)))
    return tuple(map(table.__getitem__, block))


def run(function, items):
    n = len(items)
    if n < 64 or not _eligible(items):
        return _direct(function, items)

    width = 2048
    table = {}
    output = []
    prior = None
    for start in range(0, n, width):
        block = items[start:start + width]
        # Neighbor pairs at intervals sample both runs and distant repeats.
        stride = max(2, (len(block) + 31) // 32)
        sample = block[::stride] + block[1::stride]
        seen = set(sample)
        overlap = prior is not None and not seen.isdisjoint(prior)
        if overlap:
            # The preceding direct block already supplied these answers.
            table.update(zip(previous, values))
        if (overlap or len(seen) < len(sample)
                or (table and not table.keys().isdisjoint(seen))):
            values = _reuse(function, block, table)
            prior = previous = None
        else:
            table.clear()
            values = _direct(function, block)
            prior, previous = seen, block
        if n <= width:
            return values
        output.extend(values)
    return tuple(output)
