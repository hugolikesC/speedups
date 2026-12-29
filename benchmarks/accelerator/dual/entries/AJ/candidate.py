"""Probe for reuse at two successive stages and back off on distinct data."""


def _inserter(stage, kind):
    # Never use a foreign class itself as a key.
    if kind is int or kind is str or kind is bytes:
        return stage[kind].setdefault
    return None


def _scan(prepare, finish, items, output, stop, raw, middle, window):
    raw_kind = middle_kind = put_raw = put_middle = None
    raw_hits = middle_hits = 0
    last = len(output) - 1
    for pos in range(len(output), stop):
        item = items[pos]
        if raw is not None:
            kind = type(item)
            if kind is not raw_kind:
                raw_kind = kind
                put_raw = _inserter(raw, kind)
            if put_raw is not None:
                first = put_raw(item, pos)
                if first < pos:
                    output.append(output[first])
                    raw_hits += 1
                    last = pos
                    continue

        value = prepare(item)
        if middle is not None:
            kind = type(value)
            if kind is not middle_kind:
                middle_kind = kind
                put_middle = _inserter(middle, kind)
            if put_middle is not None:
                first = put_middle(value, pos)
                if first < pos:
                    output.append(output[first])
                    middle_hits += 1
                    last = pos
                    continue

        output.append(finish(value))
        if pos - last >= window:
            break
    return raw_hits, middle_hits


def run(prepare, finish, items):
    size = len(items)
    window = 24
    if size < window:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != size:
            raise RuntimeError("callback raised StopIteration")
        return result

    raw = {int: {}, str: {}, bytes: {}}
    middle = {int: {}, str: {}, bytes: {}}
    output = []
    previous = None
    span = 63
    phase = 0
    try:
        while len(output) < size:
            start = len(output)
            # A stage can insert at most one new key per position.
            for stage in (raw, middle):
                if sum(map(len, stage.values())) + span > 4096:
                    for table in stage.values():
                        table.clear()

            end = min(start + window, size)
            raw_hits, mid_hits = _scan(prepare, finish, items, output, end, raw, middle, window)
            if end == size:
                break

            # Middle reuse is conditional on the input lookup missing.
            use_raw = 4 * raw_hits >= window
            use_middle = mid_hits > 0 and 4 * mid_hits >= window - raw_hits
            mode = use_raw, use_middle
            if mode != previous:
                span = 63
            stop = min(start + span, size)
            if use_raw or use_middle:
                _scan(prepare, finish, items, output, stop,
                      raw if use_raw else None, middle if use_middle else None, window)
            else:
                output.extend(map(finish, map(prepare, items[end:stop])))
                # Either map can interpret callback StopIteration as exhaustion.
                if len(output) != stop:
                    raise RuntimeError("callback raised StopIteration")

            # A run of misses ends a scan early and reopens both choices.
            previous = mode
            span = min(511, 2 * span + 1) if len(output) == stop else 63
            if span == 511:  # Shift sample positions on periodic streams.
                span -= phase
                phase = (phase + 1) % window
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
