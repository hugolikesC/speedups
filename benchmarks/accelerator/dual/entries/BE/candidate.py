"""Resolve both stages in order, indexing only observed intermediate values."""


def run(prepare, finish, items):
    n = len(items)
    prepared = map(prepare, items)
    if n <= 32:
        answer = tuple(map(finish, prepared))
    else:
        from itertools import chain, islice

        parts = _segments(finish, prepared, n, islice)
        answer = tuple(chain.from_iterable(parts))
    # A built-in map can silently stop when either callback raises StopIteration.
    if len(answer) != n:
        raise RuntimeError("callback raised StopIteration")
    return answer


def _segments(finish, prepared, n, take):
    # Window decisions use only completed requests. One later window can
    # catch reuse that begins after a mostly distinct prefix.
    width = min(256, int(n ** 0.5))
    middle = n // 2 if n >= 256 else 0
    span = width
    table = {}
    lookup = table.get
    missing = object()
    kind = None
    position = 0

    while position < n:
        count = min(span, n - position)
        hits = 0
        block = []
        append = block.append
        # A StopIteration escaping an explicit finish call in this generator
        # becomes RuntimeError. Check the length for iterator exhaustion too.
        for value in take(prepared, count):
            current = type(value)
            if current is not kind:
                if kind is None and (current is int or current is str or current is bytes):
                    kind = current
                else:
                    append(finish(value))
                    continue
            result = lookup(value, missing)
            if result is missing:
                result = finish(value)
                if len(table) < 4096:
                    table[value] = result
            else:
                hits += 1
            append(result)

        if len(block) != count:
            raise RuntimeError("callback raised StopIteration")
        yield block
        del block, append
        position += count
        if position == n:
            return

        # One hit earns another window. Later windows must save a
        # noticeable fraction of calls to justify continued lookup.
        if hits and (span == width or 16 * hits >= count):
            span = min(4096, 2 * span)
        elif position < middle:
            # Never resume a shortened map after a callback failure.
            while position < middle:
                count = min(4096, middle - position)
                gap = tuple(map(finish, take(prepared, count)))
                if len(gap) != count:
                    raise RuntimeError("callback raised StopIteration")
                yield gap
                del gap
                position += count
            span = width
        else:
            table.clear()
            yield map(finish, prepared)
            return
