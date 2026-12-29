"""Ordered two-stage mapping with bounded tables of previous output positions."""


def _lookup(kind, tables, frozen):
    if kind is int:
        table = tables[0]
    elif kind is str:
        table = tables[1]
    elif kind is bytes:
        table = tables[2]
    else:
        return None
    return table.get if frozen else table.setdefault


def _direct(prepare, finish, items):
    result = tuple(map(finish, map(prepare, items)))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _same_key(a, b):
    kind = type(a)
    return type(b) is kind and (kind is int or kind is str or kind is bytes) and a == b


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return _direct(prepare, finish, items)

    sources = ({}, {}, {})
    prepared = ({}, {}, {})
    out = []
    start = 0
    span = 128
    gap = 16
    watch_sources = False
    while start < n:
        end = min(n, start + span)
        width = end - start
        # Even a block of pure misses must fit before writes are allowed.
        fixed_in = sum(map(len, sources)) + width > 4096
        fixed_mid = sum(map(len, prepared)) + width > 4096
        source_kind = middle_kind = None
        source = middle = None
        in_hits = mid_hits = 0
        observe = end if watch_sources else start + 16
        try:
            for i in range(start, end):
                item = items[i]
                if i < observe:
                    kind = type(item)
                    if kind is not source_kind:
                        source_kind = kind
                        source = _lookup(kind, sources, fixed_in)
                    if source is not None:
                        # Only earlier positions can be hits, even for None results.
                        prior = source(item, i)
                        if prior < i:
                            out.append(out[prior])
                            in_hits += 1
                            observe = end
                            continue

                value = prepare(item)
                kind = type(value)
                if kind is not middle_kind:
                    middle_kind = kind
                    middle = _lookup(kind, prepared, fixed_mid)
                if middle is not None:
                    prior = middle(value, i)
                    if prior < i:
                        # A late repeat can reveal a longer period in the inputs.
                        if not mid_hits and i >= observe and _same_key(item, items[prior]):
                            observe = end
                        out.append(out[prior])
                        mid_hits += 1
                        continue
                out.append(finish(value))
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc

        if fixed_in and 4 * in_hits < width:
            for table in sources:
                table.clear()
        if fixed_mid and 4 * mid_hits < width - in_hits:
            for table in prepared:
                table.clear()
        watch_sources = 8 * in_hits >= width
        start = end
        if in_hits or mid_hits:
            span = 256
            gap = 16
        elif start < n:
            # Retain the tables while mapping a gap, then inspect a short group.
            start = min(n, end + gap)
            out.extend(_direct(prepare, finish, items[end:start]))
            gap = min(240, gap * 2)
            span = 16
    return tuple(out)
