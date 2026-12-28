"""Map cold blocks directly, building indexes only on evidence of repetition."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    # An exact tuple or dict cannot finish early. A callback might.
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    if len(items) < 96:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _apply(function, items)

    from itertools import filterfalse, repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _apply(function, items)

    width = 2048
    table = {}
    output = []
    for start in range(0, len(items), width):
        block = items[start:start + width]
        n = len(block)
        if table and block[0] in table:
            if n == 1:
                output.append(table[block[0]])
                continue
            try:
                found = itemgetter(*block)(table)
            except KeyError:
                pass
            else:
                output.extend(found)
                continue
        if n < 64:
            output.extend(_apply(function, block))
            continue

        # A contiguous edge plus a stride covers many possible repeat distances.
        sample = block[:32] + block[32:-32:32] + block[-32:]
        seen = set(sample)
        if len(seen) == len(sample) and table.keys().isdisjoint(seen):
            prior = start - width
            if not start or seen.isdisjoint(items[prior:prior + 32]):
                if n == len(items):
                    return _apply(function, items)
                output.extend(_apply(function, block))
                continue
            # A previously cold block is worth indexing only after a return.
            table.clear()
            table.update(zip(items[prior:start], output[prior:start]))

        ordered = dict.fromkeys(block)
        missing = tuple(filterfalse(table.__contains__, ordered)) if table else ordered
        if 8 * len(missing) > 7 * n:
            values = _apply(function, block)
        else:
            if len(table) + len(missing) > 4096:
                table = {key: table[key] for key in ordered if key in table}
            table.update(zip(missing, _apply(function, missing)))
            values = itemgetter(*block)(table)
        if n == len(items):
            return values
        output.extend(values)
    return tuple(output)
