"""Fold recurring keys at either stage and expand only the final answer."""


def _table(keys):
    index = dict.fromkeys(keys)
    if 5 * len(index) <= 4 * len(keys):
        return index
    return None


def _expand(index, keys, answers):
    if index is None:
        return answers
    # The keys are fixed. Fill existing slots in first-occurrence order.
    index.update(zip(index, answers))
    return map(index.__getitem__, keys)


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    first = items[0]
    if n == 1 or (first == items[-1] and items.count(first) == n):
        return (finish(prepare(first)),) * n
    if n == 2:
        left, right = prepare(first), prepare(items[1])
        answer = finish(left)
        return (answer, answer) if left == right else (answer, finish(right))
    if n < 8:
        codes = tuple(map(prepare, items))
        if codes.count(codes[0]) == n:
            return (finish(codes[0]),) * n
        return tuple(map(finish, codes))

    # Look for repetition in two separated slices of the raw tuple.
    source = None
    if n >= 16:
        span = 1 << (n.bit_length() // 2 + 1)
        middle = n // 2
        sample = items[:span] + items[middle:middle + span]
        if len(set(sample)) + 1 < len(sample):
            source = _table(items)

    work = items if source is None else source
    size = len(work)
    width = 1 << (size.bit_length() // 2 + 2)
    if size <= width:
        values = map(prepare, work)
    else:
        from itertools import chain, islice
        if source is None and n >= 64:
            # Reuse both sample slices and prepare just the gaps on demand.
            seen = tuple(map(prepare, sample))
            values = chain(seen[:span], map(prepare, items[span:middle]),
                           seen[span:], map(prepare, items[middle + span:]))
        else:
            values = map(prepare, work)
            seen = tuple(islice(values, width))
            values = chain(seen, values)
        if len(set(seen)) + 1 >= width:
            return tuple(_expand(source, items, map(finish, values)))

    codes = tuple(values)
    if codes[0] == codes[-1] and codes.count(codes[0]) == size:
        return (finish(codes[0]),) * n
    table = _table(codes) if size >= 8 else None
    distinct = codes if table is None else table
    answers = _expand(table, codes, map(finish, distinct))
    return tuple(_expand(source, items, answers))
