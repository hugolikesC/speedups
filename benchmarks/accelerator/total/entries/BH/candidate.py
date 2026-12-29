"""Gather covered blocks in one pass, and reconsider reuse on misses."""


def _gather(keys, table):
    if len(keys) < 96:
        return tuple(map(table.__getitem__, keys))
    if len(table) == 1 and keys.count(keys[0]) == len(keys):
        return (table[keys[0]],) * len(keys)
    from operator import itemgetter
    return itemgetter(*keys)(table)


def _block(keys, table, compute, phase):
    n = len(keys)
    if table:
        try:
            return _gather(keys, table)
        except KeyError:
            pass  # The gather has made no callback.

    if n < 16:
        return compute(keys)
    stride = n // 32
    if stride > 2:
        # Rotate adjacent sample positions to look beyond the block prefix.
        a = phase % stride
        b = (phase + 1) % stride
        sample = keys[a::stride] + keys[b::stride]
        if 16 * len(set(sample)) > 15 * len(sample):
            if not table or sample[0] not in table or sample[-1] not in table:
                return compute(keys)

    distinct = dict.fromkeys(keys)
    if not table and 8 * len(distinct) > 7 * n:
        return compute(keys)
    missing = tuple(k for k in distinct if k not in table) if table else distinct
    table.update(zip(missing, compute(missing)))
    return _gather(keys, table)


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    def finish_many(values):
        return tuple(map(finish, values))

    def transform(values):
        nonlocal previous_prepared, prepared_reply
        prepared = tuple(map(prepare, values))
        if prepared != previous_prepared:
            prepared_reply = _block(prepared, middle, finish_many, phase + 2)
            previous_prepared = prepared
        return prepared_reply

    raw, middle = {}, {}
    previous_prepared = prepared_reply = ()
    phase = 0
    if n <= 1024:
        return _block(items, raw, transform, phase)
    output = []
    previous_raw = raw_reply = ()
    for phase, start in enumerate(range(0, n, 1024)):
        block = items[start:start + 1024]
        if block != previous_raw:
            raw_reply = _block(block, raw, transform, phase)
            previous_raw = block
        output.extend(raw_reply)
    return tuple(output)
