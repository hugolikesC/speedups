"""Stream mostly fresh values and project dense samples before grouping."""


def _group(values, sample, span, compute):
    if len(sample) == 1 and values.count(values[0]) == len(values):
        return tuple(compute(sample)) * len(values)

    if 4 * len(sample) <= span:
        # A small vocabulary may already cover the entire request.
        sample.update(zip(sample, compute(sample)))
        try:
            return tuple(map(sample.__getitem__, values))
        except KeyError:
            # Only plain dictionary lookups were attempted above.
            missing = dict.fromkeys(values)
            for key in sample:
                del missing[key]
            sample.update(zip(missing, compute(missing)))
        table = sample
    else:
        table = dict.fromkeys(values)
        table.update(zip(table, compute(table)))
    return tuple(map(table.__getitem__, values))


def _finish(prepare, finish, source):
    prepared = map(prepare, source)
    n = len(source)
    if n < 48:
        return map(finish, prepared)

    from itertools import chain, islice

    # Consume real work once. Leave the rest lazy unless reuse is visible.
    head = tuple(islice(prepared, int((2 * n) ** 0.5)))
    sample = dict.fromkeys(head)
    stream = chain(head, prepared)
    if len(sample) + 1 >= len(head):
        return map(finish, stream)
    return _group(tuple(stream), sample, len(head), lambda keys: map(finish, keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 48:
        return tuple(map(finish, map(prepare, items)))

    edge = int((n / 2) ** 0.5)
    sample = dict.fromkeys(items[:edge] + items[-edge:])
    if len(sample) + 1 >= edge * 2:
        return tuple(_finish(prepare, finish, items))
    return _group(items, sample, edge * 2, lambda keys: _finish(prepare, finish, keys))
