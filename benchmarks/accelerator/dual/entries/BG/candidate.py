"""Index finished positions by intermediate value in recurring short windows."""


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        if not n:
            return ()
        if n == 1:
            try:
                return (finish(prepare(items[0])),)
            except StopIteration as error:
                raise RuntimeError("callback raised StopIteration") from error
        answer = tuple(map(finish, map(prepare, items)))
        if len(answer) != n:
            raise RuntimeError("callback raised StopIteration")
        return answer

    output = []
    append = output.append
    tables = {}
    active = None
    stored = 0
    start = 0
    width = 16
    try:
        while start < n:
            end = min(start + width, n)
            reused = False
            for value in map(prepare, items[start:end]):
                kind = type(value)
                if kind is not active:
                    if kind is not int and kind is not str and kind is not bytes:
                        append(finish(value))
                        continue
                    active = kind
                    table = tables.get(kind)
                    if table is None:
                        tables[kind] = table = {}

                position = table.get(value)
                if position is not None:
                    append(output[position])
                    reused = True
                else:
                    result = finish(value)
                    if stored == 4096:
                        tables.clear()
                        tables[kind] = table = {}
                        stored = 0
                    table[value] = len(output)
                    stored += 1
                    append(result)

            # A StopIteration in prepare can end map without reaching the bound.
            if len(output) != end:
                raise RuntimeError("callback raised StopIteration")
            start = end
            if reused:
                width = min(256, width * 2)
            else:
                # Bypass indexing for a bounded interval. Keep the tail visible.
                width = 16
                end = min(start + 48, n - width)
                if end > start:
                    output.extend(map(finish, map(prepare, items[start:end])))
                    if len(output) != end:
                        raise RuntimeError("callback raised StopIteration")
                    start = end
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
