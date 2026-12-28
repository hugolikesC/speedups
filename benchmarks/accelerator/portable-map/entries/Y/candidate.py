"""First-batch map with bounded, ordered groups of new keys."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    # map treats a callback's StopIteration as the end of the input.
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _expand(block, keys, table, kind):
    if len(keys) == 1:
        return (table[block[0]],) * len(block)
    if kind is int and 16 * len(keys) <= len(block):
        # A byte translation is exact only for pairs of plain octets.
        codes = bytearray(256)
        for key in keys:
            value = table[key]
            if not (0 <= key <= 255 and type(value) is int and 0 <= value <= 255):
                break
            codes[key] = value
        else:
            return bytes(block).translate(codes)
    return map(table.__getitem__, block)


def run(function, items):
    size = len(items)
    if size < 24:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)
    for item in items:
        if type(item) is not kind:
            return _apply(function, items)

    table = {}
    output = []
    width = 4096 if size <= 4096 else 2048
    for start in range(0, size, width):
        block = items[start:start + width]
        if table:
            # Reuse the known prefix. Only lookups run inside this handler.
            try:
                output.extend(map(table.__getitem__, block))
            except KeyError:
                block = block[len(output) - start:]
            else:
                continue
        keys = dict.fromkeys(block)
        missing = keys
        if table and not table.keys().isdisjoint(keys):
            missing = tuple(key for key in keys if key not in table)
        values = _apply(function, missing)
        if len(missing) == len(block):
            if len(block) == size:
                return values
            output.extend(values)
            # Save an all-new group only with evidence of immediate reuse.
            if start + width >= size or items[start + width] not in keys:
                continue

        if len(table) + len(missing) > 4096:
            # Keep every overlap. All remaining slots go to the new group.
            table = {key: table[key] for key in keys if key in table}
        table.update(zip(missing, values))
        if len(missing) != len(block):
            if len(block) == size:
                return tuple(_expand(block, keys, table, kind))
            output.extend(_expand(block, keys, table, kind))
    return tuple(output)
