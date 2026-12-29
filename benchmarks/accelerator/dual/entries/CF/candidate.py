"""Probe both stages during real work, then keep one table or map directly."""


def _eligible(value):
    kind = type(value)
    if kind is int or kind is bytes or kind is str:
        return kind
    return None


def _batch(prepare, finish, items):
    stream = iter(items)
    width = min(64, max(8, len(items) // 16))
    raw_kind = _eligible(items[0])
    mid_kind = None
    raw = {}
    mid = {}
    raw_hits = mid_hits = 0
    out = []

    # After a cold start, long requests get another chance near the middle.
    extra = width // 2 if len(items) >= 32 * width else 0
    for pos in range(width + extra):
        if pos == width:
            if raw_hits or mid_hits:
                break
            from itertools import islice
            middle = len(items) // 2
            direct = islice(stream, middle - width)
            out.extend(map(finish, map(prepare, direct)))
            if len(out) != middle:
                raise RuntimeError("callback raised StopIteration")

        x = next(stream)
        store = type(x) is raw_kind
        if store and x in raw:
            out.append(raw[x])
            raw_hits += 1
            continue
        y = prepare(x)
        if mid_kind is None:
            mid_kind = _eligible(y)
        if type(y) is mid_kind:
            if y in mid:
                result = mid[y]
                mid_hits += 1
            else:
                result = mid[y] = finish(y)
        else:
            result = finish(y)
        out.append(result)
        if store:
            raw[x] = result
        if raw_kind is None and mid_kind is None:
            break

    if not (raw_hits or mid_hits):
        out.extend(map(finish, map(prepare, stream)))
        return tuple(out)

    # Input hits save both calls. Intermediate hits also cover different inputs.
    whole = raw_hits >= mid_hits
    if whole:
        kind, table, keys = raw_kind, raw, stream
    else:
        kind, table, keys = mid_kind, mid, map(prepare, stream)
    del raw, mid

    remaining = width
    for key in keys:
        eligible = type(key) is kind
        if eligible and key in table:
            out.append(table[key])
            if remaining < width:
                remaining += 7
            continue

        result = finish(prepare(key)) if whole else finish(key)
        out.append(result)
        remaining -= 1
        if not eligible or not remaining or len(table) == 4096:
            # The current position is complete. Both routes share this iterator.
            out.extend(map(finish, map(prepare, stream)))
            break
        table[key] = result
    return tuple(out)


def run(prepare, finish, items):
    try:
        if len(items) < 64:
            answer = tuple(map(finish, map(prepare, items)))
        else:
            answer = _batch(prepare, finish, items)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    # map treats a callback's StopIteration as exhaustion of the input.
    if len(answer) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return answer
