"""Choose between direct mapping and sharing at each stage of each block."""


def _sample(xs):
    if len(xs) < 32:
        return xs
    step = 1 << ((len(xs).bit_length() - 2) // 2)
    mid = len(xs) // 2
    return xs[:step] + xs[step:mid:step] + xs[mid:-step:step-1] + xs[-step:]


def _stage(keys, state, evaluate, carry):
    memo, recent = state
    if recent and keys == recent[0]:
        return recent[1]

    first = keys[0]
    if first == keys[-1] and keys.count(first) == len(keys):
        if first not in memo:
            memo[first] = next(iter(evaluate((first,))))
        return (memo[first],) * len(keys)

    if memo and first in memo and keys[-1] in memo:
        try:
            return tuple(map(memo.__getitem__, keys))
        except KeyError:
            pass

    sample = _sample(keys)
    if len(set(sample)) == len(sample) and (not memo or memo.keys().isdisjoint(sample)):
        values = tuple(evaluate(keys))
        if carry:
            # One full block for exact replay, sparse entries for partial overlap.
            recent[:] = keys, values
            memo.update(zip(sample, _sample(values)))
        return values

    new = dict.fromkeys(keys)
    if memo:
        new = [x for x in new if x not in memo]
    if new:
        memo.update(zip(new, evaluate(new)))
    return tuple(map(memo.__getitem__, keys))


def run(prepare, finish, items):
    if items and items[0] == items[-1] and items.count(items[0]) == len(items):
        return (finish(prepare(items[0])),) * len(items)
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))

    raw = {}, []
    prepared = {}, []

    def complete(keys):
        return map(finish, keys)

    def project(keys):
        values = tuple(map(prepare, keys))
        return _stage(values, prepared, complete, carry)

    width = 4096
    if len(items) <= width:
        carry = False
        return _stage(items, raw, project, carry)

    result = []
    for start in range(0, len(items), width):
        carry = start + width < len(items)
        block = items[start:start + width]
        result.extend(_stage(block, raw, project, carry))
    return tuple(result)
