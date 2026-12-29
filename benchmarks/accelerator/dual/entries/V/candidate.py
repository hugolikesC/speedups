"""Reuse prepared values densely on hits and check spaced pairs on misses."""


def run(prepare, finish, items):
    n = len(items)
    stream = map(prepare, items)
    if n < 16:
        result = tuple(map(finish, stream))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    output = []
    append = output.append
    integers, strings, octets = {}, {}, {}
    stored = 0
    active = None
    window = 64
    pairs_left = 0

    try:
        while len(output) < n:
            # After a cold window, watch adjacent pairs at the same spacing.
            width = 2 if pairs_left else window
            stop = min(n, len(output) + width)
            hit = False
            for key in islice(stream, width):
                kind = type(key)
                if kind is active:
                    if key == last:
                        append(answer)
                        hit = True
                        continue
                else:
                    if kind is int:
                        table = integers
                    elif kind is str:
                        table = strings
                    elif kind is bytes:
                        table = octets
                    else:
                        append(finish(key))
                        continue
                    active = kind

                position = table.get(key)
                if position is None:
                    answer = finish(key)
                    # Leave room for one recent key outside the tables.
                    if stored < 4095:
                        table[key] = len(output)
                        stored += 1
                else:
                    answer = output[position]
                    hit = True
                last = key
                append(answer)

            # An iterator can consume a callback StopIteration as exhaustion.
            if len(output) != stop:
                raise RuntimeError("callback raised StopIteration")
            if hit:
                pairs_left = 0
                continue

            # Keep a useful full table through a few isolated new values.
            if stored == 4095:
                integers.clear()
                strings.clear()
                octets.clear()
                stored = 0
            if not pairs_left:
                pairs_left = 16
            else:
                rest = window - width
                stop = min(n, stop + rest)
                output.extend(map(finish, islice(stream, rest)))
                if len(output) != stop:
                    raise RuntimeError("callback raised StopIteration")
                pairs_left -= 1
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
