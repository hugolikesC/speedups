"""Use sparse, independent observations of raw and prepared key recurrence."""


def _groups(n):
    # Starts in units of 15 are 0, 1, 3, 13, 32, 36, 43, 52 modulo 57.
    # Their differences cover all residues. Eight samples span offsets -7..7.
    start = 0
    while start < n:
        for gap in (1, 2, 10, 19, 4, 7, 9, 5):
            stop = min(start + 15 * gap, n)
            yield start, min(start + 8, stop), stop
            start = stop
            if start == n:
                return


def _operation(tables, width, active):
    """Reserve room for a whole group, or use a productive full table read-only."""
    if sum(map(len, tables.values())) + width > 4096:
        if active:
            return dict.get
        for table in tables.values():
            table.clear()
    return dict.setdefault


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    out = []
    append = out.append
    source = {int: {}, str: {}, bytes: {}}
    middle = {int: {}, str: {}, bytes: {}}
    raw_active = mid_active = False
    try:
        for start, cut, stop in _groups(n):
            width = stop - start
            raw_link = _operation(source, width, raw_active)
            mid_link = _operation(middle, width, mid_active)
            raw_hits = mid_hits = 0

            for lo, hi in ((start, cut), (cut, stop)):
                if lo == hi:
                    continue
                use_raw = lo == start or raw_active or raw_hits
                use_mid = lo == start or mid_active or mid_hits
                if not use_raw and not use_mid:
                    out.extend(map(finish, map(prepare, items[lo:hi])))
                    # A callback StopIteration silently ends a map early.
                    if len(out) != hi:
                        raise RuntimeError("callback raised StopIteration")
                    continue

                for pos in range(lo, hi):
                    item = items[pos]
                    if use_raw:
                        tag = type(item)
                        if tag is int or tag is str or tag is bytes:
                            prev = raw_link(source[tag], item, pos)
                            if prev != pos:
                                append(out[prev])
                                raw_hits += 1
                                continue

                    value = prepare(item)
                    if use_mid:
                        tag = type(value)
                        if tag is int or tag is str or tag is bytes:
                            prev = mid_link(middle[tag], value, pos)
                            if prev != pos:
                                append(out[prev])
                                mid_hits += 1
                                continue
                    append(finish(value))

            # Give a newly observed repeat one full group to show its value.
            raw_active = raw_hits > 0 and (not raw_active or 8 * raw_hits >= width)
            mid_active = mid_hits > 0 and (not mid_active or 8 * mid_hits >= width - raw_hits)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
