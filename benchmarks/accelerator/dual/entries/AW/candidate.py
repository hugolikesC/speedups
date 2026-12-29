"""An ordered two-stage map with local period checks and typed result tables."""


def _work(block, cycle):
    """Return inputs in call order, a dictionary for expansion or an empty replay."""
    n = len(block)
    kind = type(block[0])
    if kind is not int and kind is not str and kind is not bytes:
        return block

    # For a period at most n/2, a prefix position repeats on the stride.
    if n >= 64 and not cycle:
        sample = block[:8] + block[8:-8:8] + block[-8:]
        for t in map(type, sample):
            if t is not kind:
                return block
        if sample[0] != sample[1] and sample[-1] != sample[-2]:
            if len(set(sample)) == len(sample):
                return block
    for t in map(type, block):
        if t is not kind:
            return block

    # Empty work means that the previous rotation covers the entire block.
    if cycle and kind is type(cycle[0]):
        p = len(cycle)
        if block[:p] == cycle[:n] and block[p:] == block[:-p]:
            return ()
    if n < 8:
        return block

    # Only a complete equality check permits repeating a mapped prefix.
    first = block[0]
    if first == block[1]:
        if block[-1] == first and block.count(first) == n:
            return block[:1]
    elif first in block[2:n // 2 + 1]:
        p = block.index(first, 2)
        if block[p:] == block[:-p]:
            return block[:p]

    keys = dict.fromkeys(block)
    return keys if len(keys) * 4 <= n * 3 else block


def run(prepare, finish, items):
    if len(items) < 8:
        # An escaping StopIteration becomes a RuntimeError in a generator.
        return tuple(finish(prepare(x)) for x in items)

    tables = {int: {}, str: {}, bytes: {}}
    room = 4096
    active = None
    output = []
    cycle = ()
    try:
        for start in range(0, len(items), 1024):
            block = items[start:start + 1024]
            work = _work(block, cycle)
            batch = [] if work else saved
            for x in work:
                value = prepare(x)
                kind = type(value)
                if kind is active:
                    if value == previous:
                        batch.append(answer)
                        continue
                else:
                    if kind is not int and kind is not str and kind is not bytes:
                        batch.append(finish(value))
                        continue
                    active = kind
                    table = tables[kind]
                if value in table:
                    answer = table[value]
                else:
                    answer = finish(value)
                    if not room:
                        for bank in tables.values():
                            bank.clear()
                        room = 4096
                    table[value] = answer
                    room -= 1
                previous = value
                batch.append(answer)

            if type(work) is dict:
                cycle = ()
                work.update(zip(work, batch))
                output.extend(map(work.__getitem__, block))
            elif len(work) < len(block):
                keys = work or cycle
                copies, tail = divmod(len(block), len(keys))
                output.extend(batch * copies)
                output.extend(batch[:tail])
                cycle = keys[tail:] + keys[:tail]
                saved = batch[tail:] + batch[:tail]
            else:
                cycle = ()
                output.extend(batch)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
