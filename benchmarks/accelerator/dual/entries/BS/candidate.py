"""Two-stage mapping with independent, bounded reuse decisions."""


def _probe(cells, width, key):
    """Return a hit record, a slot for a miss, or None for an unsafe key."""
    kind = type(key)
    if kind is not int and kind is not str and kind is not bytes:
        return None
    slot = hash(key) % width
    front = cells[slot]
    if front is not None:
        if type(front[0]) is kind and front[0] == key:
            return front
        back_slot = slot + width
        back = cells[back_slot]
        cells[back_slot] = front
        if back is not None and type(back[0]) is kind and back[0] == key:
            cells[slot] = back
            return back
    return slot


def _direct(prepare, finish, items):
    result = tuple(map(finish, map(prepare, items)))
    # Either callback can signal exhaustion to map before all items are done.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return _direct(prepare, finish, items)
    # An odd width avoids collapsing power-of-two strides in integer keys.
    width = min(2047, n | 1)
    span = min(32, max(4, n // 8))
    pause = 3 * span
    sources = [None] * (2 * width)
    prepared = [None] * (2 * width)
    next_source = next_prepared = 0
    result = []
    start = 0
    try:
        while start < n:
            use_source = start >= next_source
            use_prepared = start >= next_prepared
            if not use_source and not use_prepared:
                stop = min(n, next_source, next_prepared)
                result.extend(_direct(prepare, finish, items[start:stop]))
                start = stop
                continue

            stop = min(n, start + span)
            source_hits = prepared_hits = 0
            for item in items[start:stop]:
                source = _probe(sources, width, item) if use_source else None
                if type(source) is tuple:
                    result.append(source[1])
                    source_hits += 1
                    continue

                key = prepare(item)
                entry = _probe(prepared, width, key) if use_prepared else None
                if type(entry) is tuple:
                    answer = entry[1]
                    prepared_hits += 1
                else:
                    answer = finish(key)
                    if entry is not None:
                        prepared[entry] = (key, answer)
                if source is not None:
                    sources[source] = (item, answer)
                result.append(answer)

            # A source hit bypasses the second table and gives it no evidence.
            count = stop - start
            if use_source and 8 * source_hits < count:
                next_source = stop + pause
            if use_prepared and 8 * prepared_hits < count - source_hits:
                next_prepared = stop + pause
            start = stop
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(result)
