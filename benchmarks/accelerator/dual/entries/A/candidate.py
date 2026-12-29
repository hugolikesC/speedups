"""Reuse runs immediately and build an index only after a separated repeat."""


def _indexed(prepare, finish, stream, out, tables, active):
    # The two starting keys differ, since a run hit would have stayed inline.
    used = 2
    table = tables[active]
    lookup = table.get
    for item in stream:
        key = prepare(item)
        kind = type(key)
        if kind is not active:
            if kind is not int and kind is not str and kind is not bytes:
                out.append(finish(key))
                continue
            active = kind
            table = tables[kind]
            lookup = table.get

        position = lookup(key)
        if position is not None:
            out.append(out[position])
            continue

        result = finish(key)
        if used == 4096:
            # Complete this miss, then let the caller resume without a table.
            out.append(result)
            return
        table[key] = len(out)
        used += 1
        out.append(result)


def run(prepare, finish, items):
    try:
        if not items:
            return ()
        if len(items) == 1:
            return (finish(prepare(items[0])),)

        stream = iter(items)
        out = []
        last_kind = sample_kind = None
        remaining = 0
        span = 4
        for item in stream:
            key = prepare(item)
            kind = type(key)
            if kind is last_kind:
                if key == last:
                    out.append(out[last_at])
                    continue
            elif kind is not int and kind is not str and kind is not bytes:
                out.append(finish(key))
                continue

            if kind is sample_kind and key == sample:
                out.append(out[sample_at])
                if len(out) == len(items):
                    break
                tables = {int: {}, str: {}, bytes: {}}
                tables[kind][key] = sample_at
                tables[last_kind][last] = last_at
                del sample, last, key
                _indexed(prepare, finish, stream, out, tables, kind)
                del tables
                last_kind = sample_kind = None
                remaining = 0
                span = 4
                continue

            last = key
            last_kind = kind
            last_at = len(out)
            out.append(finish(key))
            if remaining:
                remaining -= 1
            else:
                # Give later samples a chance to catch longer repeat periods.
                sample = key
                sample_kind = kind
                sample_at = last_at
                remaining = span
                span = min(span * 2, 4096)
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
