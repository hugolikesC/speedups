"""Map directly on short or mixed inputs and adapt to local repetition."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    # A callback raising StopIteration truncates the built-in map.
    if len(values) != len(keys):
        raise RuntimeError("map callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 96:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)

    from itertools import repeat
    from operator import is_
    if not all(map(is_, repeat(kind), map(type, items))):
        return _apply(function, items)

    table = {}
    out = []
    width = 512
    while len(out) < n:
        start = len(out)
        block = items[start:start + width]

        # Commit a whole block only if every lookup succeeds.
        if table and block[0] in table:
            try:
                hits = tuple(map(table.__getitem__, block))
            except KeyError:
                pass
            else:
                out.extend(hits)
                width = min(2048, 2 * width)
                continue

        # Neighbors test for runs. Spaced keys also sample the interior.
        sample = block[:32] + block[32::16]
        keys = set(sample)
        fresh = len(keys) - len(table.keys() & keys)
        if 8 * fresh > 7 * len(sample):
            width = 512
            block = block[:width]
            values = _apply(function, block)
            if len(block) == n:
                return values
            # Keep a few real answers to notice recurring, locally diverse blocks.
            if len(table) + 32 > 4096:
                table.clear()
            table.update(zip(block[:32], values))
            out.extend(values)
        else:
            distinct = dict.fromkeys(block)
            if len(table) + len(distinct) > 4096:
                table.clear()
            missing = tuple(x for x in distinct if x not in table)
            table.update(zip(missing, _apply(function, missing)))
            out.extend(map(table.__getitem__, block))
            width = 1024 if 2 * len(missing) <= len(block) else 512
    return tuple(out)
