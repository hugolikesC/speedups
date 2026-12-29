"""Share resolved output positions at either stage of an ordered map."""


def _repeated_input(items):
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    # Test a short contiguous prefix and some spaced positions of that type.
    step = len(items) // 16
    sample = items[:8] + items[8::step]
    keys = [x for x in sample if type(x) is kind]
    return len(set(keys)) < len(keys)


def _compact(tables):
    from itertools import islice
    # Keep alternating entries in insertion order, including older periods.
    for kind, index in tables.items():
        tables[kind] = dict(islice(index.items(), 0, None, 2))
    return sum(map(len, tables.values()))


def _misses(values, output):
    """Fill hits immediately. Each yield must be resolved before resuming."""
    tables = {}
    size = 0
    active = None
    for key in values:
        kind = type(key)
        if kind is active:
            if key == previous:
                output.append(output[slot])
                continue
        elif kind is int or kind is str or kind is bytes:
            active = kind
            index = tables.get(kind)
            if index is None:
                tables[kind] = index = {}
        else:
            yield key
            continue

        slot = index.get(key)
        if slot is not None:
            previous = key
            output.append(output[slot])
            continue

        if size == 4096:
            size = _compact(tables)
            index = tables[kind]
        slot = len(output)
        index[key] = slot
        size += 1
        previous = key
        yield key


def run(prepare, finish, items):
    if len(items) < 16:
        result = tuple(map(finish, map(prepare, items)))
    else:
        output = []
        source = _misses(items, output) if _repeated_input(items) else items
        prepared = map(prepare, source)
        try:
            for value in _misses(prepared, output):
                output.append(finish(value))
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
        result = tuple(output)

    # map treats a callback's StopIteration like exhaustion of its input.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result
