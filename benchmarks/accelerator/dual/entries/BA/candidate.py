"""Alternate short lookup runs with direct work when few keys recur."""


def _resolve(prepare, finish, entries, by_type):
    n = len(entries)
    stream = map(prepare, entries)
    if n < 16:
        values = tuple(map(finish, stream))
        if len(values) != n:
            raise RuntimeError("callback raised StopIteration")
        return values

    from itertools import islice

    used = sum(map(len, by_type.values()))
    kind = None
    missing = object()
    values = []
    width = gap = 32
    try:
        while len(values) < n:
            count = min(width, n - len(values))
            end = len(values) + count
            misses = 0
            for key in islice(stream, count):
                t = type(key)
                if t is not kind:
                    if t is not int and t is not str and t is not bytes:
                        values.append(finish(key))
                        misses += 1
                        continue
                    kind = t
                    table = by_type[t]
                    get = table.get

                answer = get(key, missing)
                if answer is missing:
                    answer = finish(key)
                    if used == 4096:
                        for bucket in by_type.values():
                            bucket.clear()
                        used = 0
                    table[key] = answer
                    used += 1
                    misses += 1
                values.append(answer)
            if len(values) != end:
                raise RuntimeError("prepare raised StopIteration")
            if end == n:
                break

            if 8 * misses <= 7 * count:
                width = min(512, width * 2)
                gap = 32
            elif width > 32:
                width //= 2
            else:
                # Keep earlier keys to detect periods longer than one run.
                skip = min(gap, n - end)
                values.extend(map(finish, islice(stream, skip)))
                if len(values) != end + skip:
                    raise RuntimeError("callback raised StopIteration")
                gap = min(256, gap * 2)
    except StopIteration as exc:
        raise RuntimeError("finish raised StopIteration") from exc
    return tuple(values)


def _group(prepare, finish, items, by_type):
    if len(items) >= 16:
        kind = type(items[0])
        if kind is str or kind is int or kind is bytes:
            # Disjoint positions. A sample match only justifies looking closer.
            sample = items[:8] + items[8:-8:64] + items[-8:]
            if (all(type(x) is kind for x in sample)
                    and len(set(sample)) < len(sample)
                    and all(type(x) is kind for x in items)):
                sources = dict.fromkeys(items)
                answers = _resolve(prepare, finish, sources, by_type)
                sources.update(zip(sources, answers))
                return tuple(map(sources.__getitem__, items))
    return _resolve(prepare, finish, items, by_type)


def run(prepare, finish, items):
    if len(items) < 16:
        return _resolve(prepare, finish, items, None)
    by_type = {int: {}, str: {}, bytes: {}}
    if len(items) <= 4096:
        return _group(prepare, finish, items, by_type)
    out = []
    for start in range(0, len(items), 4096):
        out.extend(_group(prepare, finish, items[start:start + 4096], by_type))
    return tuple(out)
