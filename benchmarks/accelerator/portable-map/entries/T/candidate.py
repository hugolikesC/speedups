"""First-batch map with exact block replay and local admission to a value table."""


def _direct(function, values):
    result = tuple(map(function, values))
    # map treats StopIteration from the function as exhaustion.
    if len(result) != len(values):
        raise RuntimeError("mapping function raised StopIteration")
    return result


def _share(function, block, table):
    lookup = table.__getitem__
    if table:
        try:
            return tuple(map(lookup, block))
        except KeyError:
            pass
    # Only the ordered first occurrences that missed need a call.
    keys = dict.fromkeys(block)
    missing = tuple(k for k in keys if k not in table) if table else keys
    table.update(zip(missing, _direct(function, missing)))
    return tuple(map(lookup, block))


def run(function, items):
    n = len(items)
    if n < 128:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not str and kind is not bytes and kind is not int:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    out = []
    table = {}
    previous = result = ()
    unindexed = False
    for start in range(0, n, 512):
        block = items[start:start + 512]
        if block != previous:
            # Reserve space for both a previous direct block and this one.
            if len(table) > 3072:
                table.clear()
            pivot = block[len(block) // 2]
            promote = unindexed and pivot in previous
            if promote:
                table.update(zip(previous, result))
            unindexed = False
            if table and pivot in table:
                result = _share(function, block, table)
            else:
                # A single equality scan avoids hashing every new text value.
                count = block.count(pivot)
                if count == len(block):
                    value = _direct(function, block[:1])[0]
                    table[pivot] = value
                    result = (value,) * count
                elif count > 1:
                    result = _share(function, block, table)
                else:
                    result = _direct(function, block)
                    unindexed = True
            previous = block
        if n <= 512:
            return result
        out.extend(result)
    return tuple(out)
