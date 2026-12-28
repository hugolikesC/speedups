"""Map once, admitting repeated regions to a single bounded dictionary."""


def _direct(function, values):
    result = tuple(map(function, values))
    # Both possible iterables have a fixed length. Only a callback raising
    # StopIteration can cause map to stop before the last value.
    if len(result) != len(values):
        raise RuntimeError("callback raised StopIteration")
    return result


def _repeats(items, start, end):
    # Different steps in the two halves sample different phases of a cycle.
    step = (end - start + 127) // 128
    mid = (start + end) // 2
    sample = items[start:mid:step] + items[mid:end:step + 1]
    return len(set(sample)) < len(sample)


def run(function, items):
    n = len(items)
    if n <= 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for x in items:
        if type(x) is not kind:
            return _direct(function, items)

    width = 4096
    output = table = None
    for start in range(0, n, width):
        end = min(n, start + width)
        if table is not None:
            # Append cached hits directly. A miss leaves a correct prefix.
            try:
                output.extend(map(table.__getitem__, items[start:end]))
            except KeyError:
                table = None
                start = len(output)
            else:
                continue

        if _repeats(items, start, end):
            table = dict.fromkeys(items[start:end])
            if 8 * len(table) > 7 * (end - start):
                table = None
        if table is None:
            if output is not None:
                output.extend(_direct(function, items[start:end]))
            continue

        # Defer the prefix so a fully distinct job uses one direct map.
        if output is None:
            output = []
            for i in range(0, start, width):
                output.extend(_direct(function, items[i:i + width]))

        values = _direct(function, table)
        table.update(zip(table, values))
        if len(table) == 1:
            if not start and (end == n or items.count(items[0]) == n):
                return values * n
            output.extend(values * (end - start))
        elif not start and end == n:
            return tuple(map(table.get, items))
        else:
            output.extend(map(table.get, items[start:end]))

    return _direct(function, items) if output is None else tuple(output)
