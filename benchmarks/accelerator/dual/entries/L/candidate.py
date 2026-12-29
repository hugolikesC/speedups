"""Order-preserving reuse at one stage of a two-stage map."""


def _repeat_input(items):
    # Inspect keys only after verifying the sample has one eligible type.
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    sample = items[:8]
    for key in sample:
        if type(key) is not kind:
            return False
    return len(set(sample)) <= 4


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    raw = _repeat_input(items)
    if raw:
        stream = iter(items)

        def resolve(item):
            return finish(prepare(item))
    else:
        stream = map(prepare, items)
        resolve = finish

    integers, strings, binary = {}, {}, {}
    previous_type = table = None
    used = end = 0
    window, gap = 8, 96
    out = []
    try:
        while end < n:
            start = end
            end = min(n, start + window)
            hits = 0
            for position in range(start, end):
                key = next(stream)
                kind = type(key)
                if kind is not previous_type:
                    previous_type = kind
                    if kind is int:
                        table = integers
                    elif kind is str:
                        table = strings
                    elif kind is bytes:
                        table = binary
                    else:
                        table = None
                if table is None:
                    out.append(resolve(key))
                    continue

                if used == 4096 and key not in table:
                    integers.clear()
                    strings.clear()
                    binary.clear()
                    used = 0
                # Store positions, so no result is ever treated as a sentinel.
                first = table.setdefault(key, position)
                if first == position:
                    used += 1
                    out.append(resolve(key))
                else:
                    hits += 1
                    out.append(out[first])

            if hits * 8 >= end - start:
                window = min(256, max(64, 2 * window))
                gap = 96
            elif raw and end < n:
                # New inputs may still collapse to a few prepared values.
                stream = map(prepare, stream)
                resolve = finish
                integers, strings, binary = {}, {}, {}
                previous_type = table = None
                used, window, raw = 0, 8, False
            elif end < n:
                # A mostly new region pays no Python lookup loop here.
                stop = min(n, end + gap)
                batch = stream if stop == n else islice(stream, stop - end)
                out.extend(map(resolve, batch))
                if len(out) != stop:
                    raise RuntimeError("callback raised StopIteration")
                end = stop
                window = 8
                gap = min(1024, 2 * gap)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(out)
