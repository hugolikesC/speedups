"""Two local result tables with short, recurring opportunities to admit new keys."""


def _bucket(kind, tables):
    if kind is int:
        return tables[0]
    if kind is str:
        return tables[1]
    if kind is bytes:
        return tables[2]
    return None


def _evict(tables):
    # Release a large batch of slots without discarding the smaller types.
    largest = max(tables, key=len)
    room = len(largest)
    largest.clear()
    return room


def run(prepare, finish, items):
    try:
        size = len(items)
        if size == 0:
            return ()
        if size == 1:
            return (finish(prepare(items[0])),)

        inputs = ({}, {}, {})
        values = ({}, {}, {})
        input_room = value_room = 4096
        missing = object()
        out = []
        put = out.append
        value_kind = target = None
        probe, direct_gap, input_gap = 16, 31, 63
        last_probe = size - probe
        both = True
        start = 0

        while start < size:
            # After prepared hits alone, keep that lookup and pause input probes.
            if both:
                stop = min(start + probe, size)
            else:
                stop = min(start + input_gap, last_probe)
            input_kind = source = None
            input_hit = value_hit = False
            for item in items[start:stop]:
                if both:
                    kind = type(item)
                    if kind is not input_kind:
                        input_kind = kind
                        source = _bucket(kind, inputs)
                    if source is not None:
                        answer = source.get(item, missing)
                        if answer is not missing:
                            input_hit = True
                            put(answer)
                            continue

                value = prepare(item)
                kind = type(value)
                if kind is not value_kind:
                    value_kind = kind
                    target = _bucket(kind, values)
                if target is None:
                    answer = finish(value)
                else:
                    answer = target.get(value, missing)
                    if answer is missing:
                        answer = finish(value)
                        if not value_room:
                            value_room = _evict(values)
                        target[value] = answer
                        value_room -= 1
                    else:
                        value_hit = True
                if source is not None:
                    if not input_room:
                        input_room = _evict(inputs)
                    source[item] = answer
                    input_room -= 1
                put(answer)

            start = stop
            if not both or input_hit:
                both = True
            elif value_hit:
                both = start >= last_probe
            else:
                # Leave a final probe for repetition arriving near the end.
                stop = min(start + direct_gap, last_probe)
                if stop > start:
                    out.extend(map(finish, map(prepare, items[start:stop])))
                    if len(out) != stop:
                        raise RuntimeError("callback raised StopIteration")
                    start = stop

        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
