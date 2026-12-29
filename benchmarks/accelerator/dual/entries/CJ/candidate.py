"""Adapt two ordered maps using misses observed while producing answers."""


def _share(function):
    # Equal hashes of bytes and text must never cause cross-type comparisons.
    tables = {str: {}, bytes: {}, int: {}}
    active = table = None
    calls = size = 0

    def apply(key):
        nonlocal active, table, calls, size
        kind = type(key)
        if kind is not active:
            if kind is not str and kind is not bytes and kind is not int:
                calls += 1
                return function(key)
            active = kind
            table = tables[kind]
        if key in table:
            return table[key]
        if size == 4096:
            for store in tables.values():
                store.clear()
            size = 0
        calls += 1
        value = function(key)
        table[key] = value
        size += 1
        return value

    return apply, lambda: calls


def _extend(output, values, end):
    output.extend(values)
    # A map can stop early if either callback raises StopIteration.
    if len(output) != end:
        raise RuntimeError("callback raised StopIteration")


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    post, finishes = _share(finish)
    both, prepares = _share(lambda item: post(prepare(item)))
    source = iter(items)
    output = []
    width = 8
    while len(output) < n:
        start = len(output)
        middle = min(n, start + width)
        end = min(n, start + 16 * width)
        before_p, before_f = prepares(), finishes()
        # The prefix is part of the reply. Never prepare ahead of finish.
        _extend(output, map(both, islice(source, width)), middle)
        if middle == n:
            break

        made = prepares() - before_p
        done = finishes() - before_f
        rest = islice(source, end - middle)
        if 4 * made <= 3 * width:
            values = map(both, rest)
        else:
            complete = post if 4 * done <= 3 * made else finish
            values = map(complete, map(prepare, rest))
        _extend(output, values, end)
        width = min(width * 2, 256)
    return tuple(output)
