"""Reuse finished output positions and bypass indexing during runs of misses."""


def _indexed(values, finish, total):
    from itertools import islice

    output = []
    append = output.append
    tables = {int: {}, str: {}, bytes: {}}
    active = None
    retained = misses = 0
    span = 128

    for value in values:
        kind = type(value)
        if kind is not active:
            if kind is int or kind is str or kind is bytes:
                active = kind
                locate = tables[kind].setdefault
            else:
                active = None

        if active is not None:
            # Every earlier slot is already filled. Only a new key can
            # receive the current output position.
            position = len(output)
            first = locate(value, position)
            if first != position:
                append(output[first])
                misses = 0
                span = 128
                continue
            retained += 1
            if retained == 4096:
                # Bound methods still refer to these same dictionaries.
                for table in tables.values():
                    table.clear()
                retained = 0

        append(finish(value))
        misses += 1
        if misses == 32:
            # Consume a bounded part of the same lazy stream directly.
            stop = min(total, len(output) + span)
            output.extend(map(finish, islice(values, stop - len(output))))
            if len(output) != stop:
                raise RuntimeError("callback raised StopIteration")
            misses = 0
            span = min(1024, span * 2)

    return tuple(output)


def run(prepare, finish, items):
    total = len(items)
    values = map(prepare, items)
    try:
        if total < 16:
            result = tuple(map(finish, values))
        else:
            result = _indexed(values, finish, total)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error

    # A callback can also end a map iterator without raising to its consumer.
    if len(result) != total:
        raise RuntimeError("callback raised StopIteration")
    return result
