"""Reuse final answers by input or intermediate key when a block shows repeats."""


def _eligible_type(value):
    kind = type(value)
    if kind is int or kind is str or kind is bytes:
        return kind
    return None


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("pipeline callback raised StopIteration")
        return result

    out = []
    emit = out.append
    try:
        for base in range(0, n, 4096):
            limit = min(base + 4096, n)
            # Each table admits one exact primitive type, at most once per
            # position. This also keeps bytes and str out of the same lookup.
            inputs = {}
            prepared = {}
            source_type = value_type = None

            for start in range(base, limit, 1024):
                stop = min(start + 1024, limit)
                split = min(stop, start + max(8, (stop - start) // 16))
                source_hits = value_hits = 0

                # Resolve a short prefix in order. Each index is the position
                # about to be filled, so every other index is already complete.
                for i in range(start, split):
                    item = items[i]
                    if source_type is None:
                        source_type = _eligible_type(item)
                    if type(item) is source_type:
                        prior = inputs.setdefault(item, i)
                        if prior != i:
                            emit(out[prior])
                            source_hits += 1
                            continue
                    value = prepare(item)
                    if value_type is None:
                        value_type = _eligible_type(value)
                    if type(value) is value_type:
                        prior = prepared.setdefault(value, i)
                        if prior != i:
                            emit(out[prior])
                            value_hits += 1
                            continue
                    emit(finish(value))

                size = split - start
                use_inputs = 16 * source_hits >= size
                # Source hits never reached prepare, so exclude them here.
                use_values = value_hits > 0 and 8 * value_hits >= size - source_hits
                if not use_inputs and not use_values:
                    out.extend(map(finish, map(prepare, items[split:stop])))
                    # A callback StopIteration can silently truncate a map.
                    if len(out) != stop:
                        raise RuntimeError("pipeline callback raised StopIteration")
                    continue

                for i in range(split, stop):
                    item = items[i]
                    if use_inputs and type(item) is source_type:
                        prior = inputs.setdefault(item, i)
                        if prior != i:
                            emit(out[prior])
                            continue
                    value = prepare(item)
                    if use_values and type(value) is value_type:
                        prior = prepared.setdefault(value, i)
                        if prior != i:
                            emit(out[prior])
                            continue
                    emit(finish(value))
    except StopIteration as exc:
        raise RuntimeError("pipeline callback raised StopIteration") from exc
    return tuple(out)
