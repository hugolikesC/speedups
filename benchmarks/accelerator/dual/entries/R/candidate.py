"""Ordered two-stage mapping with typed indexes into the output."""


def _writer(kind, tables):
    if kind is int:
        return tables[0].setdefault
    if kind is str:
        return tables[1].setdefault
    if kind is bytes:
        return tables[2].setdefault
    return None


def _reserve(tables, count):
    # Clearing in place keeps a bound setdefault valid across a reset.
    if len(tables[0]) + len(tables[1]) + len(tables[2]) + count > 4096:
        for table in tables:
            table.clear()


def run(prepare, finish, items):
    """Resolve each result before starting the next item."""
    n = len(items)
    out = []
    try:
        if n <= 4:
            for item in items:
                out.append(finish(prepare(item)))
            return tuple(out)

        raw = ({}, {}, {})
        middle = ({}, {}, {})
        raw_kind = middle_kind = None
        raw_put = middle_put = None
        step = gap = 64
        max_gap = 8 * step
        start = raw_due = 0
        while start < n:
            stop = min(start + step, n)
            probe_raw = start >= raw_due
            if probe_raw:
                _reserve(raw, stop - start)
            _reserve(middle, stop - start)
            raw_hit = middle_hit = False

            for i in range(start, stop):
                item = items[i]
                if probe_raw:
                    kind = type(item)
                    if kind is not raw_kind:
                        raw_kind = kind
                        raw_put = _writer(kind, raw)
                    if raw_put is not None:
                        # A hit points strictly back into the completed prefix.
                        prior = raw_put(item, i)
                        if prior != i:
                            out.append(out[prior])
                            raw_hit = True
                            continue

                value = prepare(item)
                kind = type(value)
                if kind is not middle_kind:
                    middle_kind = kind
                    middle_put = _writer(kind, middle)
                if middle_put is not None:
                    prior = middle_put(value, i)
                    if prior != i:
                        out.append(out[prior])
                        middle_hit = True
                        continue
                out.append(finish(value))

            start = stop
            if raw_hit or middle_hit:
                gap = step
                if probe_raw and not raw_hit:
                    raw_due = start + max_gap
            else:
                raw_due = start
                # Keep the tail available for one last reuse check.
                end = min(start + gap, n - step)
                if end > start:
                    # map treats callback StopIteration as early exhaustion.
                    out.extend(map(finish, map(prepare, items[start:end])))
                    if len(out) != end:
                        raise RuntimeError("callback raised StopIteration")
                    start = end
                    gap = min(2 * gap, max_gap)
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
