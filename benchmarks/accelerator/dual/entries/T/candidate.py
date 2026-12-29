"""Online second-stage sharing with bounded direct intervals."""


def run(prepare, finish, items):
    size = len(items)
    if size < 16:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != size:
            raise RuntimeError("a callback raised StopIteration")
        return result

    out = []
    append = out.append
    tables = {}
    active = table = None
    start = used = 0
    width = 32
    gap = 128

    while start < size:
        stop = min(start + width, size)
        # Even if every position inserts, the tables together fit the budget.
        if used + (stop - start) > 4096:
            tables.clear()
            active = table = None
            used = 0

        misses = 0
        try:
            for i in range(start, stop):
                key = prepare(items[i])
                kind = type(key)
                if kind is not active:
                    if kind is not int and kind is not str and kind is not bytes:
                        append(finish(key))
                        misses += 1
                        continue
                    active = kind
                    table = tables.get(kind)
                    if table is None:
                        table = tables[kind] = {}

                # An existing key always points to an earlier answer.
                first = table.setdefault(key, i)
                if first == i:
                    append(finish(key))
                    misses += 1
                else:
                    append(out[first])
        except StopIteration as exc:
            raise RuntimeError("a callback raised StopIteration") from exc

        del key  # Release even a large, ineligible value before a direct run.
        if stop == size:
            break
        used += misses  # Conservative when some keys were ineligible.
        if 32 * (width - misses) >= width:
            width = min(2 * width, 256)
            gap = 128
            start = stop
            continue

        # Little sharing. Use a bounded direct run, then reconsider.
        if used >= 256:
            tables.clear()
            active = table = None
            used = 0
        start = min(stop + gap, size)
        out.extend(map(finish, map(prepare, items[stop:start])))
        if len(out) != start:
            # map treats StopIteration from either callback as exhaustion.
            raise RuntimeError("a callback raised StopIteration")
        width = 32
        gap = min(2 * gap, 512)
    return tuple(out)
