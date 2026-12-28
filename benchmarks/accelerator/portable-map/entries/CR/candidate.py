"""First-batch map with bounded carry between blocks."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(function, items):
    n = len(items)
    if n < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    try:
        if n <= 4096:
            table = dict.fromkeys(items)
            if len(table) == n:
                return _direct(function, items)
            for key in table:
                table[key] = function(key)
            return tuple(map(table.__getitem__, items))

        out = []
        active = {}
        pending = False
        for start in range(0, n, 2048):
            block = items[start:start + 2048]
            if active and not pending:
                try:
                    out.extend(map(active.__getitem__, block))
                    continue
                except KeyError:
                    # Only dictionary reads occurred. Rebuild this block in order.
                    del out[start:]

            current = dict.fromkeys(block)
            distinct = len(current) == len(block)
            if pending or distinct:
                if active.keys().isdisjoint(current):
                    if distinct:
                        out.extend(_direct(function, block))
                        active = current
                        pending = True
                        continue
                    active.clear()
                elif pending:
                    # The previous block was all distinct, in insertion order.
                    active.update(zip(active, out[start - len(active):start]))

            for key in current:
                current[key] = active[key] if key in active else function(key)
            if distinct:
                out.extend(current.values())
            else:
                out.extend(map(current.__getitem__, block))
            active = current
            pending = False
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
