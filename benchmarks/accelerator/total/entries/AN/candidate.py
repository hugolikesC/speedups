"""Use three small windows to decide where to share work."""


def _sample(keys, width):
    mid = len(keys) // 2
    return keys[:width] + keys[mid:mid + width] + keys[-width:]


def _project(keys, table, width, batch):
    """The table starts with the distinct keys from the three windows."""
    if len(table) == 1 and keys.count(keys[0]) == len(keys):
        return batch((keys[0],)) * len(keys)

    if len(table) <= width:
        # A small observed vocabulary may already cover the entire batch.
        known = tuple(table)
        table.update(zip(known, batch(known)))
        try:
            return tuple(map(table.__getitem__, keys))
        except KeyError:
            pass
        remaining = tuple(k for k in dict.fromkeys(keys) if k not in table)
    else:
        remaining = tuple(dict.fromkeys(keys))

    table.update(zip(remaining, batch(remaining)))
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    n = len(items)
    if n <= 16:
        return tuple(map(finish, map(prepare, items)))

    def finish_all(values):
        return tuple(map(finish, values))

    def process(records):
        size = len(records)
        if size <= 16:
            return tuple(map(finish, map(prepare, records)))

        from itertools import chain, islice
        span = int(size ** 0.5)
        sample = tuple(map(prepare, _sample(records, span)))
        table = dict.fromkeys(sample)
        # Exhausting left puts the shared iterator at the middle window.
        mid = size // 2
        stream = iter(records)
        left = map(prepare, islice(stream, span, mid))
        right = map(prepare, islice(stream, span, size - mid - span))
        ordered = chain(sample[:span], left, sample[span:-span],
                        right, sample[-span:])
        if len(sample) - len(table) < 2:
            return finish_all(ordered)
        return _project(tuple(ordered), table, span, finish_all)

    width = int(n ** 0.5)
    raw = dict.fromkeys(_sample(items, width))
    if 3 * width - len(raw) < 2:
        return process(items)
    return _project(items, raw, width, process)
