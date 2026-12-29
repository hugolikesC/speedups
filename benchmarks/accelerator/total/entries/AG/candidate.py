"""Share two-stage work by block and expand verified constant tails."""


def _share(keys, evaluate, table):
    n = len(keys)
    if not n:
        return ()

    # The last key may mark the start of a long run after a diverse prefix.
    tail = ()
    last = keys[-1]
    if n == 1 or (last == keys[-2] and last == keys[-min(n, 8)]):
        # Its frequency bounds the possible run length, even with earlier hits.
        start = keys.index(last, n - keys.count(last))
        if not start or keys[start:].count(last) == n - start:
            if last not in table:
                table[last] = evaluate((last,))[0]
            tail = (table[last],) * (n - start)
            if not start:
                return tail
            keys = keys[:start]
            n = start

    if table:
        try:
            return tuple(map(table.__getitem__, keys)) + tail
        except KeyError:
            pass

    # Spaced pairs detect both adjacent runs and scattered repetitions.
    step = max(4, n // 32)
    sample = keys[::step] + keys[1::step]
    if len(set(sample)) == len(sample):
        if not table or 4 * sum(map(table.__contains__, sample)) < len(sample):
            return evaluate(keys) + tail

    missing = dict.fromkeys(keys)
    if table:
        missing = tuple(key for key in missing if key not in table)
    table.update(zip(missing, evaluate(missing)))
    return tuple(map(table.__getitem__, keys)) + tail


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    raw, prepared = {}, {}

    def finish_all(keys):
        return tuple(map(finish, keys))

    def both(keys):
        return _share(tuple(map(prepare, keys)), finish_all, prepared)

    block = 4096
    if n <= block:
        return _share(items, both, raw)
    output = []
    for pos in range(0, n, block):
        output.extend(_share(items[pos:pos + block], both, raw))
    return tuple(output)
