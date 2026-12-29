"""Choose direct evaluation, broadcast or dictionary lookup per block and stage."""


def _gather(keys, table, convert):
    from operator import itemgetter
    take = itemgetter(*keys)
    if table:
        try:
            return take(table)
        except KeyError:
            pass
    missing = dict.fromkeys(keys)
    if table:
        from itertools import filterfalse
        missing = tuple(filterfalse(table.__contains__, missing))
    if 8 * len(missing) > 7 * len(keys):
        return convert(keys)
    table.update(zip(missing, convert(missing)))
    return take(table)


def _stage(convert):
    table = {}
    previous = reply = None
    pending = set()

    def apply(keys):
        nonlocal previous, reply, pending
        if keys == previous:
            return reply
        n = len(keys)
        first = keys[0]
        if first == keys[-1] == keys[n // 2] and keys.count(first) == n:
            if first not in table:
                table[first] = convert((first,))[0]
            reply = (table[first],) * n
            pending.clear()
        elif table and first in table and keys[-1] in table:
            reply = _gather(keys, table, convert)
            pending.clear()
        else:
            head = 1 << ((n.bit_length() - 1) // 2)
            stride = 2 * head + 1
            sample = keys[:head] + keys[head::stride] + keys[head+1::stride]
            seen = set(sample)
            # Only index the preceding direct block once its keys reappear.
            overlap = len(pending & seen)
            if overlap >= 2:
                table.update(zip(previous, reply))
            if overlap >= 2 or len(sample) - len(seen) >= 2:
                reply = _gather(keys, table, convert)
                pending.clear()
            else:
                reply = convert(keys)
                pending = seen
        previous = keys
        return reply

    return apply


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))
    prepared = _stage(lambda keys: tuple(map(finish, keys)))
    raw = _stage(lambda keys: prepared(tuple(map(prepare, keys))))
    if len(items) <= 2048:
        return raw(items)
    output = []
    for start in range(0, len(items), 2048):
        output.extend(raw(items[start:start + 2048]))
    return tuple(output)
