"""Ordered two-stage evaluation with a last value and typed position maps."""


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n == 1:
            return (finish(prepare(items[0])),)

        out = []
        raw_type = active = None
        indexed = False
        stored = 0
        reset_at = -1
        for item in items:
            # Only adjacent repeats can bypass the first stage.
            source = type(item)
            if source is raw_type:
                if item == previous:
                    out.append(out[-1])
                    continue
            elif source is str or source is bytes or source is int:
                raw_type = source
            else:
                raw_type = None
            previous = item

            key = prepare(item)
            kind = type(key)
            if kind is active:
                if indexed:
                    pos = table.get(key)
                    if pos is not None:
                        out.append(out[pos])
                        continue
                elif key == last:
                    out.append(answer)
                    continue
            elif kind is not str and kind is not bytes and kind is not int:
                out.append(finish(key))
                continue

            here = len(out)
            if not stored:
                # The first run needs no dictionary.
                first = pos = here
            else:
                if stored == 1:
                    if here + 1 == n:
                        out.append(finish(key))
                        break
                    table = {last: first}
                    tables = None
                if kind is not active:
                    if tables is None:
                        tables = {active: table}
                    table = tables.get(kind)
                    if table is None:
                        table = tables[kind] = {}

                if stored < 4096:
                    pos = table.setdefault(key, here)
                else:
                    # One isolated miss should not discard a full working set.
                    pos = table.get(key)
                    if pos is None:
                        if here != reset_at:
                            out.append(finish(key))
                            reset_at = here + 1
                            active = kind
                            indexed = True
                            continue
                        tables = table = None
                        stored = 0
                        first = pos = here

            # A nonconsecutive hit switches to indexed lookups.
            indexed = pos != here
            if indexed:
                answer = out[pos]
            else:
                answer = finish(key)
                stored += 1
            active = kind
            last = key
            out.append(answer)
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
