"""Choose item and intermediate reuse independently during one ordered map."""


def _memo(operation):
    numbers, text, binary = {}, {}, {}
    misses = used = 0

    def lookup(key):
        nonlocal misses, used
        kind = type(key)
        if kind is int:
            table = numbers
        elif kind is str:
            table = text
        elif kind is bytes:
            table = binary
        else:
            misses += 1
            return operation(key)

        if key in table:
            return table[key]
        misses += 1
        result = operation(key)
        if used == 4096:
            numbers.clear()
            text.clear()
            binary.clear()
            used = 0
        table[key] = result
        used += 1
        return result

    def count():
        return misses

    return lookup, count


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    reuse_finish, finishes = _memo(finish)

    def both(item):
        return finish_step(prepare(item))

    reuse_item, prepares = _memo(both)
    source = iter(items)
    output = []
    width = min(16, n // 8)
    span = 128

    while len(output) < n:
        # These are the next actual answers. Only misses invoke a callback.
        finish_step = reuse_finish
        start = len(output)
        p0, f0 = prepares(), finishes()
        output.extend(map(reuse_item, islice(source, width)))
        if len(output) != start + width:
            raise RuntimeError("callback raised StopIteration")

        # Only positions that reached prepare could supply a finish hit.
        prepared = prepares() - p0
        finished = finishes() - f0
        if not prepared or 8 * (prepared - finished) < prepared:
            finish_step = finish

        stop = start + span
        if n - stop < 32:
            stop = n
        block = islice(source, stop - len(output))
        if 8 * (width - prepared) >= width:
            output.extend(map(reuse_item, block))
        else:
            output.extend(map(finish_step, map(prepare, block)))
        if len(output) != stop:
            raise RuntimeError("callback raised StopIteration")
        span = min(2 * span, 1024)

    return tuple(output)
