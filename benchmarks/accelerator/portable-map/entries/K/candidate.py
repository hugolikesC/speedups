"""Order-preserving map with a job-local page of reusable values."""


def _mapped(function, keys):
    values = tuple(map(function, keys))
    # A callback's StopIteration otherwise looks like normal map exhaustion.
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 32:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _mapped(function, items)

    from itertools import filterfalse, repeat
    from operator import is_, itemgetter

    # Test type identity over the entire input before comparing any keys.
    if not all(map(is_, map(type, items), repeat(kind))):
        return _mapped(function, items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return _mapped(function, items[:1]) * n

    if n <= 4096:
        keys = dict.fromkeys(items)
        if len(keys) == n:
            return _mapped(function, items)
        values = _mapped(function, keys)
        keys.update(zip(keys, values))
        return itemgetter(*items)(keys)

    result = []
    table = {}
    for start in range(0, n, 2048):
        part = items[start:start + 2048]
        if len(part) == 1:
            key = part[0]
            if key in table:
                result.append(table[key])
            else:
                result.extend(_mapped(function, part))
            break

        gather = itemgetter(*part)
        if table:
            try:
                row = gather(table)
            except KeyError:
                pass
            else:
                result.extend(row)
                continue

        # Count uncached positions as an upper bound on new keys.
        todo = tuple(filterfalse(table.__contains__, part)) if table else part
        if len(table) + len(todo) > 4096:
            # Retain current hits. Their keys plus all misses fit in one block.
            if len(todo) == len(part):
                table.clear()
            else:
                hits = dict.fromkeys(filter(table.__contains__, part))
                table = dict(zip(hits, map(table.__getitem__, hits)))
                del hits
        missing = dict.fromkeys(todo)
        values = _mapped(function, missing)
        if len(values) == len(part):
            result.extend(values)
            if start + len(part) < n:
                table.update(zip(missing, values))
        else:
            table.update(zip(missing, values))
            result.extend(gather(table))
        del missing
    return tuple(result)
