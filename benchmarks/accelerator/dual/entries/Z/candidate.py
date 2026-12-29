"""Use intermediate values to find earlier answers in the current output."""


def run(prepare, finish, items):
    n = len(items)
    if n <= 16:
        direct = tuple(map(finish, map(prepare, items)))
        if len(direct) != n:
            raise RuntimeError("callback raised StopIteration")
        return direct

    tables = {int: {}, str: {}, bytes: {}}
    active = None
    room = 4096
    answers = []
    emit = answers.append
    start = 0
    width = gap = 16

    try:
        while start < n:
            stop = min(n, start + width)
            hits = stop - start
            for i in range(start, stop):
                key = prepare(items[i])
                kind = type(key)
                if kind is not active:
                    if kind is not int and kind is not str and kind is not bytes:
                        hits -= 1
                        emit(finish(key))
                        continue
                    active = kind
                    table = tables[kind]
                    locate = table.setdefault if room else table.get

                # A prior position is always strictly smaller than i. No
                # possible callback result has to serve as a miss marker.
                first = locate(key, i)
                if first != i:
                    emit(answers[first])
                    continue

                hits -= 1
                if room:
                    room -= 1
                    if not room:
                        locate = table.get
                else:
                    # At capacity the read-only lookup still serves hits.
                    # The first miss starts a new set of positions.
                    for old in tables.values():
                        old.clear()
                    table[key] = i
                    room = 4095
                    locate = table.setdefault
                emit(finish(key))

            if stop == n:
                break
            if hits:
                width = 256 if 8 * hits >= width else 16
                gap = 16
                start = stop
            else:
                # Keep the positions we learned, but skip lookups for a
                # bounded interval. Both maps are consumed one item at a time.
                start = min(n, stop + gap)
                answers.extend(map(finish, map(prepare, items[stop:start])))
                if len(answers) != start:
                    raise RuntimeError("callback raised StopIteration")
                gap = min(512, 2 * gap)
                width = 16
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(answers)
