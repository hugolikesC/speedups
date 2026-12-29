"""Reduce repeated keys twice, then restore positions in reverse stage order."""


def _reduce(keys):
    # One copy means direct use. Zero denotes a dictionary of representatives.
    size = len(keys)
    copies = keys.count(keys[size // 2])
    if copies == size:
        return keys[:1], size
    if copies == 1 and keys[0] != keys[-1]:
        return keys, 1
    if copies > 1 and size % copies == 0:
        # Frequency suggests a period. Verify the entire sequence by value.
        width = size // copies
        if keys[0] == keys[width]:
            prefix = keys[:width]
            if prefix * copies == keys:
                return prefix, copies

    return dict.fromkeys(keys), 0


def _restore(keys, representatives, copies, results):
    if copies > 1:
        return tuple(results) * copies
    # Replacing existing values preserves the insertion order of all keys.
    representatives.update(zip(representatives, results))
    return map(representatives.__getitem__, keys)


def run(prepare, finish, items):
    n = len(items)
    if n == 0:
        return ()
    if n == 1:
        return (finish(prepare(items[0])),)
    if n == 2:
        x, y = items
        u = prepare(x)
        first = finish(u)
        if x == y:
            return first, first
        v = prepare(y)
        return first, first if u == v else finish(v)
    if n <= 8:
        seen, done, out = {}, {}, []
        for x in items:
            if x not in seen:
                key = prepare(x)
                if key not in done:
                    done[key] = finish(key)
                seen[x] = done[key]
            out.append(seen[x])
        return tuple(out)

    raw, raw_copies = _reduce(items)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * n

    middle = tuple(map(prepare, raw))
    work, middle_copies = _reduce(middle)
    if len(work) == 1:
        return (finish(middle[0]),) * n

    values = map(finish, work)
    if middle_copies != 1:
        values = _restore(middle, work, middle_copies, values)
    if raw_copies != 1:
        values = _restore(items, raw, raw_copies, values)
    return tuple(values)
