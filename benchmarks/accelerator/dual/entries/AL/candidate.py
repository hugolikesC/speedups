"""Choose a single point of reuse for each bounded portion of a job."""


def _block(prepare, finish, part, out):
    start = len(out)
    first = part[0]
    kind = type(first)
    raw = False
    if kind is int or kind is str or kind is bytes:
        # Include a contiguous run and a spread of later positions.
        probe = part[:8] + part[8::max(1, len(part) // 16)]
        for item in probe:
            if type(item) is not kind:
                break
        else:
            distinct = len(set(probe))
            if distinct == 1:
                for item in part:
                    if type(item) is not kind or item != first:
                        break
                else:
                    out.extend((finish(prepare(first)),) * len(part))
                    return
            raw = 4 * distinct <= 3 * len(probe)

    # Collapse both stages for common raw keys. Otherwise prepare in order
    # and keep only the final answer for each eligible intermediate.
    keys = iter(part) if raw else map(prepare, part)
    head = next(keys)
    kind = type(head)
    answer = finish(prepare(head) if raw else head)
    out.append(answer)

    if kind is int or kind is str or kind is bytes:
        # A constant intermediate needs just one answer and no dictionary.
        append = out.append
        for key in keys:
            if type(key) is not kind or key != head:
                break
            append(answer)
        else:
            return

        second = len(out)
        append(finish(prepare(key) if raw else key))
        if type(key) is kind:
            # Positions are internal integers. No possible result is a sentinel.
            memo = {head: start, key: second}
            budget = 128 if raw else max(8, len(part) // 16)
            for key in keys:
                if type(key) is not kind:
                    append(finish(prepare(key) if raw else key))
                    break
                index = memo.get(key)
                if index is not None:
                    append(out[index])
                    continue
                position = len(out)
                append(finish(prepare(key) if raw else key))
                count = len(memo)
                # Check only on misses. Retire an unproductive table early.
                if count == 128 or (count >= budget and 5 * count > 4 * (position - start)):
                    break
                memo[key] = position
            else:
                return
            del memo

    # Type change, unsupported key, poor reuse or a full table.
    if raw:
        keys = map(prepare, keys)
    out.extend(map(finish, keys))


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()

    try:
        if n == 1:
            return (finish(prepare(items[0])),)
        if n < 64:
            result = tuple(map(finish, map(prepare, items)))
            if len(result) != n:
                raise RuntimeError("callback raised StopIteration")
            return result

        out = []
        for start in range(0, n, 1024):
            part = items[start:start + 1024]
            _block(prepare, finish, part, out)
            # A map can interpret a callback's StopIteration as exhaustion.
            if len(out) != start + len(part):
                raise RuntimeError("callback raised StopIteration")
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
