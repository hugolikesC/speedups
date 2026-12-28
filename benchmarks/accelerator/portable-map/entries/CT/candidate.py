"""Carry first-use results between adjacent blocks of a pure map."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for x in items:
        if type(x) is not kind:
            return _direct(function, items)

    out = []
    table = {}
    previous = ()
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if block == previous:
            out.extend(out[-len(block):])
            continue

        # An all-hit block needs neither a distinct-key pass nor a new table.
        if table:
            try:
                out.extend(map(table.__getitem__, block))
            except KeyError:
                pass
            else:
                previous = block
                continue
        tail = block[len(out) - start:]
        keys = dict.fromkeys(tail)

        # Direct blocks already paid for these values. Recover them only on overlap.
        if not table and previous and not keys.keys().isdisjoint(previous):
            table.update(zip(previous, out[-len(previous):]))

        if len(keys) == len(block) and keys.keys().isdisjoint(table):
            table.clear()
            values = _direct(function, block)
        else:
            try:
                if not table:
                    table = keys
                    for x in keys:
                        table[x] = function(x)
                else:
                    for x in keys:
                        if x not in table:
                            if len(table) == 2048:
                                table = {v: table[v] for v in block if v in table}
                            table[x] = function(x)
            except StopIteration as exc:
                raise RuntimeError("callback raised StopIteration") from exc
            values = tuple(map(table.__getitem__, tail))
        previous = block
        if n == len(block):
            return values
        out.extend(values)
    return tuple(out)
