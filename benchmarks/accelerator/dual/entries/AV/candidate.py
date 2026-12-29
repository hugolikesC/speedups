"""Probe both stages in short groups, skipping indexing in sparse stretches."""


def run(prepare, finish, items):
    n = len(items)
    if n < 48:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    out = []
    append = out.append
    raw = {}
    prepared = {}
    raw_type = prepared_type = None
    use_raw = True
    width = 16
    start = gap = 0
    try:
        while start < n:
            end = min(start + width, n)
            if len(raw) + width > 4096:
                raw.clear()
            if len(prepared) + width > 4096:
                prepared.clear()
            raw_hits = prepared_hits = 0

            for i in range(start, end):
                item = items[i]
                if use_raw:
                    kind = type(item)
                    if kind is raw_type:
                        pos = raw.setdefault(item, i)
                        if pos < i:
                            append(out[pos])
                            raw_hits += 1
                            continue
                    elif kind is int or kind is str or kind is bytes:
                        raw_type = kind
                        raw = {item: i}

                key = prepare(item)
                kind = type(key)
                if kind is prepared_type:
                    pos = prepared.setdefault(key, i)
                    if pos < i:
                        append(out[pos])
                        prepared_hits += 1
                        continue
                elif kind is int or kind is str or kind is bytes:
                    prepared_type = kind
                    prepared = {key: i}
                append(finish(key))

            count = end - start
            if 8 * (raw_hits + prepared_hits) >= count:
                # When only the second stage repeats, stop indexing inputs.
                use_raw = 8 * raw_hits >= count
                start = end
                width = min(128, 2 * width)
                gap = 0
            else:
                # Keep the probe entries across gaps so longer cycles can hit.
                use_raw = True
                width = 16
                gap = min(256, max(32, 2 * gap))
                start = min(end + gap, n)
                out.extend(map(finish, map(prepare, items[end:start])))
                # Nested map treats a StopIteration from either stage as EOF.
                if len(out) != start:
                    raise RuntimeError("callback raised StopIteration")
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
