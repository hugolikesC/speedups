"""A bounded two-stage map that revisits sharing after cold stretches."""


def _direct(prepare, finish, items):
    row = tuple(map(finish, map(prepare, items)))
    if len(row) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return row


def _groups(block):
    kind = type(block[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    sample = block[::(len(block) + 15) // 16]
    for actual in map(type, sample):
        if actual is not kind:
            return None
    if len(set(sample)) == len(sample):
        return None
    for actual in map(type, block):
        if actual is not kind:
            return None
    keys = dict.fromkeys(block)
    if 4 * len(keys) <= 3 * len(block):
        return keys
    return None


def run(prepare, finish, items):
    if len(items) < 16:
        return _direct(prepare, finish, items)

    out = []
    previous = previous_kind = None
    numbers, text, binary = {}, {}, {}
    kind, memo = int, numbers
    lookup = memo.get
    absent = object()
    free = 4096
    cold = False
    try:
        for start in range(0, len(items), 256):
            block = items[start:start + 256]
            groups = _groups(block)
            if groups is None:
                if cold:
                    out.extend(_direct(prepare, finish, block))
                    cold = False
                    continue
                source, row = block, out
            else:
                if type(block[0]) is previous_kind and all(map(previous.__contains__, groups)):
                    out.extend(map(previous.__getitem__, block))
                    cold = False
                    continue
                source, row = groups, []

            before = len(row)
            push = row.append
            misses = 0
            for value in map(prepare, source):
                actual = type(value)
                if actual is not kind:
                    if actual is int:
                        memo = numbers
                    elif actual is str:
                        memo = text
                    elif actual is bytes:
                        memo = binary
                    else:
                        push(finish(value))
                        misses += 1
                        continue
                    kind = actual
                    lookup = memo.get
                answer = lookup(value, absent)
                if answer is not absent:
                    push(answer)
                    continue

                answer = finish(value)
                if not free:
                    numbers.clear()
                    text.clear()
                    binary.clear()
                    free = 4096
                memo[value] = answer
                free -= 1
                misses += 1
                push(answer)

            if len(row) - before != len(source):
                raise RuntimeError("callback raised StopIteration")
            # After a block with no reuse, try the direct maps for one block.
            cold = misses == len(block)
            if groups is not None:
                groups.update(zip(groups, row))
                out.extend(map(groups.__getitem__, block))
                previous, previous_kind = groups, type(block[0])
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
