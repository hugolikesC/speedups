"""Bounded position indexes with direct stretches between cold probes."""


def _select(t, previous, index):
    # An index contains a single primitive type, even across type changes.
    if t is int or t is str or t is bytes:
        index.clear()
        return t
    return previous


def _access(index, width, probing):
    # Both methods return the supplied position for a miss. Near capacity,
    # keep serving old hits until a new probe needs space to learn.
    if len(index) + width > 4096:
        if not probing:
            return index.get
        index.clear()
    return index.setdefault


def run(prepare, finish, items):
    size = len(items)
    if size < 64:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != size:
            raise RuntimeError("callback raised StopIteration")
        return result

    sources, prepared = {}, {}
    source_kind = prepared_kind = None
    use_source = use_prepared = False
    out = []
    append = out.append
    start = gap = 0
    while start < size:
        probing = not (use_source or use_prepared)
        width = min(16 if probing else 128, size - start)
        end = start + width
        reselect_at = start if probing else -1
        before = _access(sources, width, probing) if probing or use_source else None
        after = _access(prepared, width, probing) if probing or use_prepared else None
        first_hits = second_hits = 0
        try:
            for pos in range(start, end):
                x = items[pos]
                if before is not None:
                    t = type(x)
                    if t is not source_kind and (source_kind is None or pos == reselect_at):
                        source_kind = _select(t, source_kind, sources)
                    if t is source_kind:
                        prior = before(x, pos)
                        if prior < pos:
                            first_hits += 1
                            append(out[prior])
                            continue

                key = prepare(x)
                if after is not None:
                    t = type(key)
                    if t is not prepared_kind and (prepared_kind is None or pos == reselect_at):
                        prepared_kind = _select(t, prepared_kind, prepared)
                    if t is prepared_kind:
                        prior = after(key, pos)
                        if prior < pos:
                            second_hits += 1
                            append(out[prior])
                            continue
                append(finish(key))
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc

        use_source = first_hits * 8 >= width
        use_prepared = second_hits * 8 >= width
        start = end
        if use_source or use_prepared:
            gap = 0
        elif start < size:
            gap = min(1024, 2 * gap) if gap else 64
            end = min(size, start + gap)
            out.extend(map(finish, map(prepare, items[start:end])))
            # Nested maps stop early if either callback raises StopIteration.
            if len(out) != end:
                raise RuntimeError("callback raised StopIteration")
            start = end
    return tuple(out)
