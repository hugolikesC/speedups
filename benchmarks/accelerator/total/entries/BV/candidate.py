"""Choose between direct mapping and two levels of reuse at block boundaries."""

def _cold(sample, cache):
    return len(set(sample)) == len(sample) and (not cache or cache.keys().isdisjoint(sample))


def _missing(values, cache):
    keys = set(values)
    if cache:
        keys = tuple(key for key in keys if key not in cache)
    return tuple(keys) if 4 * len(keys) <= 3 * len(values) else None


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    if n == 1 or (items[0] == items[-1] and items.count(items[0]) == n):
        return (finish(prepare(items[0])),) * n
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    raw, done = {}, {}
    output = []
    previous = ()
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if block == previous:
            output.extend(output[-len(block):])
            continue
        previous = block
        cut = len(block) // 2
        if cut >= 64 and _cold(block[:32] + block[cut:cut + 32], raw):
            left = tuple(map(prepare, block[:32]))
            right = tuple(map(prepare, block[cut:cut + 32]))
            if _cold(left + right, done):
                output.extend(map(finish, left))
                output.extend(map(finish, map(prepare, block[32:cut])))
                output.extend(map(finish, right))
                output.extend(map(finish, map(prepare, block[cut + 32:])))
                continue
            pending = None
            middle = [*left, *map(prepare, block[32:cut]), *right,
                      *map(prepare, block[cut + 32:])]
        else:
            pending = _missing(block, raw)
            if pending is not None and not pending:
                output.extend(map(raw.get, block))
                continue
            middle = list(map(prepare, block if pending is None else pending))

        first = middle[0]
        if first == middle[-1] and middle.count(first) == len(middle):
            if first not in done:
                done[first] = finish(first)
            answers = (done[first],) * len(middle)
        else:
            needed = _missing(middle, done)
            if needed is None:
                answers = map(finish, middle)
            else:
                done.update(zip(needed, map(finish, needed)))
                answers = map(done.get, middle)

        if pending is not None:
            raw.update(zip(pending, answers))
            answers = map(raw.get, block)
        if len(block) == n:
            return tuple(answers)
        output.extend(answers)
    return tuple(output)
