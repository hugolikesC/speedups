"""Group missing keys in order and reuse results within one mapping call."""


def _eligible(items):
    if len(items) < 32:
        return False
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    for item in items:
        if type(item) is not kind:
            return False
    return True


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _fill(table, function, block):
    # First appearances determine the order of the two independent iterators.
    keys = dict.fromkeys(block)
    fresh = [x for x in keys if x not in table] if table else keys
    if len(table) + len(fresh) > 4096:
        table.clear()
        fresh = keys
    expected = len(table) + len(fresh)
    table.update(zip(fresh, map(function, fresh)))
    if len(table) != expected:
        raise RuntimeError("callback raised StopIteration")
    return len(keys)


def run(function, items):
    if not _eligible(items):
        return _direct(function, items)
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return _direct(function, items[:1]) * len(items)

    result = []
    table = {}
    width = 1024
    for start in range(0, len(items), width):
        block = items[start:start + width]
        prior = start - width
        if prior >= 0 and block[0] == items[prior]:
            if block == items[prior:prior + len(block)]:
                result.extend(result[prior:prior + len(block)])
                continue

        if table and block[0] in table:
            try:
                result.extend(map(table.__getitem__, block))
            except KeyError:
                # Only dictionary lookups run here. Keep the completed prefix.
                block = block[len(result) - start:]
            else:
                continue

        sample = block
        if len(block) > 64:
            sample = block[:16] + block[16:-16:32] + block[-16:]
        if len(set(sample)) == len(sample) and (
                not table or table.keys().isdisjoint(sample)):
            if len(block) == len(items):
                return _direct(function, block)
            result.extend(map(function, block))
            if len(result) != min(start + width, len(items)):
                raise RuntimeError("callback raised StopIteration")
        elif _fill(table, function, block) == 1:
            result.extend((table[block[0]],) * len(block))
        elif len(block) == len(items):
            return tuple(map(table.__getitem__, block))
        else:
            result.extend(map(table.__getitem__, block))
    return tuple(result)
