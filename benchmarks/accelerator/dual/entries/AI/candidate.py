"""Short discovery windows with independent reuse of inputs and prepared values."""


def _kind(x):
    t = type(x)
    return t if t is int or t is str or t is bytes else None


def run(prepare, finish, items):
    n = len(items)
    if n < 24:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    raw, middle, out = {}, {}, []
    raw_type = mid_type = None
    emit = out.append
    start, mode, gap, revisit = 0, 0, 32, 0
    try:
        while start < n:
            # Mode 0 tries both. Bits 1 and 2 keep the respective stages active.
            end = min(start + (128 if mode else 16), n)
            count = end - start
            page = items[start:end]
            if len(raw) + count > 4096:
                raw.clear()
            if len(middle) + count > 4096:
                middle.clear()

            raw_hits = mid_hits = 0
            if mode == 1 or mode == 2:
                if mode == 1:
                    table, kind, stream = raw, raw_type, page
                else:
                    table, kind, stream = middle, mid_type, map(prepare, page)
                # Infer hits from table growth, discounting ineligible keys.
                possible = len(table) + count
                for key in stream:
                    safe = type(key) is kind
                    if safe and key in table:
                        emit(table[key])
                    else:
                        answer = finish(prepare(key) if mode == 1 else key)
                        if safe:
                            table[key] = answer
                        else:
                            possible -= 1
                        emit(answer)
                hits = possible - len(table)
                raw_hits, mid_hits = (hits, 0) if mode == 1 else (0, hits)
            else:
                for x in page:
                    if raw_type is None:
                        raw_type = _kind(x)
                    if type(x) is raw_type and x in raw:
                        emit(raw[x])
                        raw_hits += 1
                        continue
                    y = prepare(x)
                    if mid_type is None:
                        mid_type = _kind(y)
                    if type(y) is mid_type and y in middle:
                        answer = middle[y]
                        mid_hits += 1
                    else:
                        answer = finish(y)
                        if type(y) is mid_type:
                            middle[y] = answer
                    if type(x) is raw_type:
                        raw[x] = answer
                    emit(answer)

            if not mode:
                if not raw_hits and type(x) is not raw_type:
                    raw.clear()
                    raw_type = _kind(x)
                if not mid_hits and raw_hits < count and type(y) is not mid_type:
                    middle.clear()
                    mid_type = _kind(y)
                if not (raw_hits or mid_hits):
                    stop = min(n, end + gap)
                    out.extend(map(finish, map(prepare, items[end:stop])))
                    end = stop
                    gap = min(512, 2 * gap)
                else:
                    gap = 32
                    revisit = end + 1024
                mode = (1 if raw_hits else 0) | (2 if mid_hits else 0)
            elif end >= revisit:
                mode = 0
            else:
                # A raw hit saves both calls. A middle hit saves only finish.
                mode = 1 if 8 * raw_hits >= count else 0
                if mid_hits and 4 * mid_hits >= count - raw_hits:
                    mode |= 2
            if len(out) != end:
                raise RuntimeError("callback raised StopIteration")
            start = end
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(out)
