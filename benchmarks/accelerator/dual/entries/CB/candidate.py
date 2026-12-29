"""Share output positions at either step of a pure two-stage map."""


def _lookup(tables, kind):
    if kind is int or kind is str or kind is bytes:
        table = tables.get(kind)
        if table is None:
            table = tables[kind] = {}
        return table.setdefault
    return None


def _block(prepare, finish, items, start, end, out):
    group = 64
    interval = 8 * group
    raw_tables, mid_tables = {}, {}
    raw_kind = mid_kind = None
    raw = middle = None
    record_raw = True
    after_gap = False
    track_until = start
    append = out.append
    cursor = start
    while cursor < end:
        stop = min(cursor + group, end)
        raw_hit = mid_hit = False
        for i in range(cursor, stop):
            item = items[i]
            if record_raw:
                kind = type(item)
                if kind is not raw_kind:
                    raw_kind = kind
                    raw = _lookup(raw_tables, kind)
                if raw is not None:
                    # setdefault records the output slot on the first lookup.
                    first = raw(item, i)
                    if first != i:
                        append(out[first])
                        raw_hit = True
                        continue

            value = prepare(item)
            kind = type(value)
            if kind is not mid_kind:
                mid_kind = kind
                middle = _lookup(mid_tables, kind)
            if middle is not None:
                first = middle(value, i)
                if first != i:
                    append(out[first])
                    mid_hit = True
                    continue
            append(finish(value))

        cursor = stop
        if raw_hit or mid_hit:
            # A returning pattern may include keys from the skipped region.
            # Give it one full interval to repopulate both tables.
            if after_gap:
                track_until = cursor + interval
                after_gap = False
            # When only intermediates repeat, skip most input lookups.
            record_raw = raw_hit or cursor < track_until or (cursor - start) % interval == 0
        elif cursor < track_until:
            record_raw = True
        elif cursor < end:
            # Use a lazy direct pipeline for seven groups, then check again.
            stop = min(cursor + interval - group, end)
            out.extend(map(finish, map(prepare, items[cursor:stop])))
            if len(out) != stop:
                raise RuntimeError("callback raised StopIteration")
            cursor = stop
            record_raw = True
            after_gap = True


def run(prepare, finish, items):
    length = len(items)
    if length < 16:
        values = tuple(map(finish, map(prepare, items)))
        if len(values) != length:
            raise RuntimeError("callback raised StopIteration")
        return values

    out = []
    try:
        for start in range(0, length, 4096):
            _block(prepare, finish, items, start, min(start + 4096, length), out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
