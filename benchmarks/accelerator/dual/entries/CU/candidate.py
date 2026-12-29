"""Select direct, intermediate or complete-result reuse within each batch."""


def _layer(call):
    buckets = {}, {}, {}
    kind = table = None
    misses = used = 0

    def lookup(key):
        nonlocal kind, table, misses, used
        cls = type(key)
        if cls is not kind:
            if cls is int:
                table = buckets[0]
            elif cls is str:
                table = buckets[1]
            elif cls is bytes:
                table = buckets[2]
            else:
                misses += 1
                return call(key)
            kind = cls
        if key in table:
            return table[key]
        misses += 1
        result = call(key)
        if used == 4096:
            for bucket in buckets:
                bucket.clear()
            used = 0
        table[key] = result
        used += 1
        return result

    def state():
        return misses, kind, table

    return lookup, state


def _emit(output, results, end):
    output.extend(results)
    if len(output) != end:
        raise RuntimeError("pipeline callback raised StopIteration")


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("pipeline callback raised StopIteration")
        return result

    resolve, middle = _layer(finish)
    render, source = _layer(lambda x: resolve(prepare(x)))
    output = []
    probe = min(32, n // 8)
    start = 0
    width = 4 * probe
    while start < n:
        end = min(n, start + width)
        width = min(1024, width * 2)
        split = min(end, start + probe)
        before, prior = source()[0], middle()[0]
        _emit(output, map(render, items[start:split]), split)
        if split == end:
            break
        misses, kind, table = source()
        raw_misses = misses - before
        ready_misses = middle()[0] - prior
        tail = items[split:end]

        # After a perfect input probe, attempt a pure dictionary map. Only
        # primitive keys reach the dictionary and no callback runs in this try.
        if not raw_misses:
            for key in tail:
                if type(key) is not kind:
                    break
            else:
                try:
                    output.extend(map(table.__getitem__, tail))
                except KeyError:
                    # Start a short window at the first unprocessed position.
                    width = 4 * probe
                start = len(output)
                continue

        if (probe - raw_misses) * 8 >= probe:
            results = map(render, tail)
        elif (raw_misses - ready_misses) * 8 >= probe:
            results = map(resolve, map(prepare, tail))
        else:
            results = map(finish, map(prepare, tail))
        _emit(output, results, end)
        start = end
    return tuple(output)
