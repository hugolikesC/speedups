"""Observe reuse at each stage while resolving real positions in order."""


def _layer(operation, hits, stage):
    current = table = tables = None
    room = 4096

    def resolve(value):
        nonlocal current, table, tables, room
        kind = type(value)
        if kind is not current:
            if kind is not int and kind is not str and kind is not bytes:
                return operation(value)
            # The first eligible type needs only one dictionary. Introduce
            # a directory of disjoint tables only on an actual type switch.
            if current is None:
                table = {}
            else:
                if tables is None:
                    tables = {current: table}
                table = tables.get(kind)
                if table is None:
                    table = tables[kind] = {}
            current = kind

        if value in table:
            hits[stage] = True
            return table[value]
        answer = operation(value)
        if not room:
            tables = None
            table = {}
            room = 4096
        table[value] = answer
        room -= 1
        return answer

    return resolve


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    hits = [False, False]
    cached_finish = _layer(finish, hits, 1)

    def both(item):
        return transform(prepare(item))

    cached_both = _layer(both, hits, 0)
    stream = iter(items)
    results = []
    width = min(24, max(4, n // 8))
    for start in range(0, n, 1024):
        stop = min(n, start + 1024)
        cut = min(stop, start + width)
        hits[0] = hits[1] = False
        transform = cached_finish
        results.extend(map(cached_both, islice(stream, cut - start)))
        # map treats a callback's StopIteration as exhaustion. Check before
        # advancing the shared iterator again, including at block boundaries.
        if len(results) != cut:
            raise RuntimeError("callback raised StopIteration")

        transform = cached_finish if hits[1] else finish
        tail = stream if stop == n else islice(stream, stop - cut)
        if hits[0]:
            results.extend(map(cached_both, tail))
        else:
            results.extend(map(transform, map(prepare, tail)))
        if len(results) != stop:
            raise RuntimeError("callback raised StopIteration")
    return tuple(results)
