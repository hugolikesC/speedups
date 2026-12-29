"""Bounded two-stage reuse with fresh decisions on consecutive blocks."""


def _group(part):
    # Test only exact primitive values, including for the small sample.
    kind = type(part[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    sample = part[:8] + part[8::8]
    for x in sample:
        if type(x) is not kind:
            return None
    if len(set(sample)) == len(sample):
        return None
    for x in part:
        if type(x) is not kind:
            return None
    keys = dict.fromkeys(part)
    if len(keys) * 4 <= len(part) * 3:
        return keys
    return None


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    tables = {int: {}, str: {}, bytes: {}}
    stored = []
    active = None
    previous = previous_kind = None
    result = []
    try:
        for start in range(0, n, 256):
            part = items[start:start + 256]
            keys = _group(part)
            if keys is not None and type(part[0]) is previous_kind:
                if keys.keys() <= previous.keys():
                    result.extend(map(previous.__getitem__, part))
                    continue
            work = part if keys is None else keys
            prepared = map(prepare, work)
            values = []
            emit = values.append
            cutoff = 16
            for value in prepared:
                kind = type(value)
                if kind is not active:
                    active = kind
                    if kind is int or kind is str or kind is bytes:
                        cache = tables[kind]
                        find = cache.get
                    else:
                        cache = None
                if cache is None:
                    emit(finish(value))
                else:
                    slot = find(value)
                    if slot is not None:
                        emit(stored[slot])
                        cutoff = -1
                        continue
                    answer = finish(value)
                    if len(stored) == 4096:
                        for table in tables.values():
                            table.clear()
                        stored.clear()
                    cache[value] = len(stored)
                    stored.append(answer)
                    emit(answer)

                # After a miss streak, run a bounded direct stretch. Check
                # for early exhaustion before resuming the same iterator.
                if len(values) == cutoff:
                    end = min(len(work), cutoff + 80)
                    values.extend(map(finish, islice(prepared, end - cutoff)))
                    if len(values) != end:
                        raise RuntimeError("callback raised StopIteration")
                    cutoff = end + 16

            if len(values) != len(work):
                raise RuntimeError("callback raised StopIteration")
            if keys is None:
                result.extend(values)
            else:
                keys.update(zip(keys, values))
                previous, previous_kind = keys, type(part[0])
                if len(keys) == 1:
                    result.extend(values * len(part))
                else:
                    result.extend(map(keys.__getitem__, part))
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(result)
