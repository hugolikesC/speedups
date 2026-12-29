"""Stream distinct records and number recurring prepared values within a call."""


def _answers(prepare, finish, records, width):
    from itertools import chain, islice, repeat

    stream = map(prepare, records)
    head = tuple(islice(stream, width))
    distinct = len(set(head))
    if distinct > 1 and len(head) - distinct < 2:
        # The prefix has already been prepared. Pass it on exactly once.
        return map(finish, chain(head, stream))

    # A single long run only needs a length. Keep the first different key
    # for the normal grouping path if the run ends early.
    numbers = {}
    leading = 0
    if distinct == 1:
        first = head[0]
        for leading, other in enumerate(stream, len(head)):
            if other != first:
                numbers[first] = 0
                values = chain((other,), stream)
                break
        else:
            return repeat(finish(first), len(records))
    else:
        values = chain(head, stream)

    # Store one integer per remaining position, never a vector of duplicate
    # prepared objects. Dictionary insertion order gives the same numbering.
    place = numbers.setdefault
    positions = [place(value, len(numbers)) for value in values]
    answers = tuple(map(finish, numbers))
    tail = map(answers.__getitem__, positions)
    return chain(repeat(answers[0], leading), tail) if leading else tail


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    # A bounded sample near the square root of the batch size.
    width = min(256, 1 << (n.bit_length() // 2))
    half = width // 2
    ends = items[:half] + items[-half:]
    distinct = len(set(ends))
    if width - distinct < 2:
        return tuple(_answers(prepare, finish, items, width))
    if distinct == 1 and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    records = dict.fromkeys(items)
    # Both iterators follow insertion order. Only existing values change.
    records.update(zip(records, _answers(prepare, finish, records, width)))
    return tuple(map(records.__getitem__, items))
