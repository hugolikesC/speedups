"""Reuse both stages selectively, leaving long low-reuse spans to nested map."""


def _raw_plan(items):
    first = items[0]
    kind = type(first)
    if kind is int or kind is str or kind is bytes:
        # An exact end match is enough to save the last result even on a
        # direct span. Look for more evidence before indexing raw values.
        echo = type(items[-1]) is kind and first == items[-1]
        for other in (items[1], items[len(items) // 2]):
            if type(other) is kind and first == other:
                return kind, echo
        return None, echo
    return None, False


def run(prepare, finish, items):
    n = len(items)
    if n < 12:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    raw_kind, echo = _raw_plan(items)
    if echo:
        n -= 1
    raw, groups = {}, {}
    mid_kind = mid = None
    entries = 0
    missing = object()
    out = []
    sample = max(8, min(128, int(n ** 0.5)))
    retry = n // 2 if n >= 12 * sample else n
    width = sample
    start = 0
    try:
        if echo and raw_kind is not None:
            first = items[0]
            for x in items:
                if type(x) is not raw_kind or x != first:
                    break
            else:
                return (finish(prepare(first)),) * len(items)
        while start < n:
            stop = min(n, start + width)
            calls = 0
            for x in items[start:stop]:
                remember = raw_kind is not None and type(x) is raw_kind
                if remember:
                    answer = raw.get(x, missing)
                    if answer is not missing:
                        out.append(answer)
                        continue

                key = prepare(x)
                kind = type(key)
                # Only built-in type objects may index groups. Keep the current
                # table handy for streams that stay with one intermediate type.
                if kind is not mid_kind and (kind is int or kind is str or kind is bytes):
                    mid_kind = kind
                    mid = groups.get(kind)
                    if mid is None:
                        mid = groups[kind] = {}
                answer = mid.get(key, missing) if kind is mid_kind else missing
                if answer is missing:
                    answer = finish(key)
                    calls += 1
                    if kind is mid_kind:
                        if entries == 4096:
                            for table in groups.values():
                                table.clear()
                            entries = 0
                        mid[key] = answer
                        entries += 1
                if remember:
                    if len(raw) == 4096:
                        raw.clear()
                    raw[x] = answer
                out.append(answer)

            if stop == n:
                break
            saved = stop - start - calls
            start = stop
            if saved >= 2 and (width == sample or 8 * saved >= width):
                width = min(512, 2 * width)
            else:
                # A later window can still match keys retained from the first.
                end = retry if start < retry else n
                while start < end:
                    stop = min(end, start + 4096)
                    out.extend(map(finish, map(prepare, items[start:stop])))
                    if len(out) != stop:
                        raise RuntimeError("callback raised StopIteration")
                    start = stop
                width = sample
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    if echo:
        out.append(out[0])
    return tuple(out)
