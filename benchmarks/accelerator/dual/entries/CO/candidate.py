"""Use short lookup windows separated by direct map calls on sparse streams."""


def _check_length(results, expected):
    # Either callback can terminate a map early by raising StopIteration.
    if len(results) != expected:
        raise RuntimeError("callback raised StopIteration")


def run(prepare, finish, items):
    total = len(items)
    keys = map(prepare, items)
    if total < 64:
        results = tuple(map(finish, keys))
        _check_length(results, total)
        return results

    from itertools import islice

    results = []
    append = results.append
    integers, strings, binary = {}, {}, {}
    held = 0
    width, stride = 16, 64
    while len(results) < total:
        start = len(results)
        end = min(start + width, total)
        hits = 0
        try:
            for position in range(start, end):
                key = next(keys)
                kind = type(key)
                if kind is int:
                    table = integers
                elif kind is str:
                    table = strings
                elif kind is bytes:
                    table = binary
                else:
                    append(finish(key))
                    continue

                prior = table.get(key)
                if prior is not None:
                    append(results[prior])
                    hits += 1
                    continue

                append(finish(key))
                if held == 4096:
                    integers.clear()
                    strings.clear()
                    binary.clear()
                    held = 0
                table[key] = position
                held += 1
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc

        if hits * 16 >= end - start:
            width = min(512, width * 2)
            stride = 64
            continue

        # Retain sampled keys so separated windows can detect longer cycles.
        width = 16
        if hits:
            stride = 64
        # Move off power-of-two boundaries to see different parts of periodic jobs.
        stop = min(total, start + stride - 1)
        stride = min(2048, stride * 2)
        if stop > end:
            results.extend(map(finish, islice(keys, stop - end)))
            _check_length(results, stop)

    return tuple(results)
