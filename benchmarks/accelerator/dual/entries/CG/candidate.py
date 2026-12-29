"""Ordered two-stage mapping with direct stretches and periodic replay."""


def _kind(value):
    t = type(value)
    if t is int or t is str or t is bytes:
        return t


def _periodic(items, kind, gap):
    if gap > 4096 or 2 * gap > len(items):
        return False
    for i, x in enumerate(items):
        if type(x) is not kind or (i >= gap and x != items[i - gap]):
            return False
    return True


def _map(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    source, middle, out = {}, {}, []
    source_kind = middle_kind = None
    source_end = middle_end = 32
    check_period = True
    for start in range(0, n, 32):
        end = min(start + 32, n)
        if start >= source_end and start >= middle_end:
            # Leave adjacent observations to catch runs after a unique region.
            split = max(start, end - 2)
            out.extend(map(finish, map(prepare, items[start:split])))
            if len(out) != split:
                break
            start = split

        # Keep checking pairs of inputs even if only the middle repeats.
        check_until = end if start < source_end else start + 2
        source_hit = middle_hit = None
        for i in range(start, end):
            x = items[i]
            if i < check_until:
                if source_kind is None:
                    source_kind = _kind(x)
                if type(x) is source_kind:
                    pos = source.get(x)
                    if pos is not None:
                        if check_period:
                            check_period = False
                            gap = i - pos
                            if _periodic(items, source_kind, gap):
                                q, r = divmod(n, gap)
                                cycle = tuple(out[:gap])
                                return cycle * q + cycle[:r]
                        if source_hit is None:
                            source_hit = pos
                            source[x] = i
                        out.append(out[pos])
                        continue
                    if len(source) == 4096:
                        source.clear()
                    source[x] = i

            raw = prepare(x)
            if middle_kind is None:
                middle_kind = _kind(raw)
            if type(raw) is middle_kind:
                pos = middle.get(raw)
                if pos is not None:
                    if middle_hit is None:
                        middle_hit = pos
                        middle[raw] = i
                    out.append(out[pos])
                    continue
                if len(middle) == 4096:
                    middle.clear()
                middle[raw] = i
            out.append(finish(raw))

        # The first hit refreshes one position per stage and block, so a
        # long run of one key does not imply a long recurrence interval.
        if source_hit is not None:
            source_end = end + min(4096, end - source_hit)
        if middle_hit is not None:
            middle_end = end + min(4096, end - middle_hit)
    return tuple(out)


def run(prepare, finish, items):
    try:
        result = _map(prepare, finish, items)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result
