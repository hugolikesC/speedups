"""Use bounded, ordered dictionaries only on regions with substantial reuse."""


def run(function, items):
    n = len(items)
    if not n:
        return ()
    if n >= 32:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            for actual in map(type, items):
                if actual is not kind:
                    break
            else:
                try:
                    result = _regions(function, items)
                except StopIteration as exc:
                    raise RuntimeError("callback raised StopIteration") from exc
                if result is not None:
                    return result
    result = tuple(map(function, items))
    if len(result) != n:
        raise RuntimeError("callback raised StopIteration")
    return result


def _extend(out, function, items, start, stop):
    for lo in range(start, stop, 2048):
        hi = min(stop, lo + 2048)
        out.extend(map(function, items[lo:hi]))
        if len(out) != hi:
            raise RuntimeError("callback raised StopIteration")


def _regions(function, items):
    n = len(items)
    width = n if n <= 4096 else 2048
    done = 0
    for lo in range(0, n, width):
        hi = min(lo + width, n)
        size = hi - lo
        if size < 32:
            break
        # Spread the sample across the region and include consecutive neighbors.
        cut = hi - max(4, size // 32)
        sample = items[lo:cut:8] + items[cut:hi]
        if 32 * len(set(sample)) >= 31 * len(sample):
            continue
        block = items[lo:hi]
        table = dict.fromkeys(block)
        if 4 * len(table) > 3 * size:
            del table
            continue

        if not done:
            from operator import itemgetter
            prior = {}
            out = []
        _extend(out, function, items, done, lo)
        for key in table:
            table[key] = prior[key] if key in prior else function(key)
        prior = table
        if len(table) == 1:
            answer = (table[block[0]],) * size
        else:
            answer = itemgetter(*block)(table)
        if size == n:
            return answer
        out.extend(answer)
        done = hi

    # No selected region means no callbacks yet. Let run map the entire tuple.
    if done:
        _extend(out, function, items, done, n)
        return tuple(out)
    return None
