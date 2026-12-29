"""Probe both stages briefly, then bypass lookups or keep only productive ones."""


def _reserve(tables, count):
    # Even if every position is new, the three partitions together must fit.
    if tables is None or sum(map(len, tables.values())) + count > 4096:
        return {int: {}, str: {}, bytes: {}}
    return tables


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    out = []
    append = out.append
    sources = prepared = None
    use_source = use_prepared = True
    start, width, period = 0, 16, 128
    try:
        while start < n:
            end = min(start + width, n)
            if use_source:
                sources = _reserve(sources, end - start)
            if use_prepared:
                prepared = _reserve(prepared, end - start)

            source_hits = prepared_hits = 0
            for i in range(start, end):
                x = items[i]
                if use_source:
                    t = type(x)
                    if t is int or t is str or t is bytes:
                        old = sources[t].setdefault(x, i)
                        if old < i:
                            append(out[old])
                            source_hits += 1
                            continue

                y = prepare(x)
                if use_prepared:
                    t = type(y)
                    if t is int or t is str or t is bytes:
                        old = prepared[t].setdefault(y, i)
                        if old < i:
                            append(out[old])
                            prepared_hits += 1
                            continue
                append(finish(y))

            start = end
            if start == n:
                break
            threshold = 2 if width == 16 else width // 4
            use_source = source_hits >= threshold
            use_prepared = prepared_hits >= threshold
            if use_source or use_prepared:
                if width > 16:
                    period = 128
                width = min(512, width * 4)
                continue

            # A sustained run ending warrants an immediate look at both stages.
            # A failed first expansion keeps the earlier backoff instead.
            use_source = use_prepared = True
            if width > 64:
                width = 16
                continue

            remaining = n - start
            skip = remaining if remaining < 256 else min(period - width, remaining // 2)
            end = start + skip
            out.extend(map(finish, map(prepare, items[start:end])))
            # map consumes callback StopIteration as exhaustion. Check before
            # touching any later position.
            if len(out) != end:
                raise RuntimeError("callback raised StopIteration")
            start = end
            width = 16
            period = min(2048, period * 2)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(out)
