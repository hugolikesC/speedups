"""Reuse consecutive intermediate values, then index on a separated hit."""


def _indexed(source, prepare, finish, output, kind, table, gap):
    put = output.append
    # A long recurrence can require many new keys before another hit.
    window = max(16, 2 * gap)
    target = len(table) + window
    no_hit_length = len(output) + window
    for item in source:
        key = prepare(item)
        if type(key) is not kind:
            put(finish(key))
            return
        try:
            answer = table[key]
        except KeyError:
            pass
        else:
            put(answer)
            continue

        # Keep both callbacks outside the handler for a lookup miss.
        answer = finish(key)
        put(answer)
        if len(table) == 4096:
            return
        table[key] = answer
        if len(table) == target:
            if len(output) == no_hit_length:
                return
            target += window
            no_hit_length = len(output) + window


def run(prepare, finish, items):
    if not items:
        return ()
    try:
        if len(items) == 1:
            return (finish(prepare(items[0])),)
        output = []
        put = output.append
        source = iter(items)
        kind = None
        for item in source:
            key = prepare(item)
            actual = type(key)
            if actual is kind:
                if key == last:
                    put(recent)
                    continue
                if key == anchor:
                    # The last distinct value separates these two occurrences.
                    gap = len(output) - position
                    first = output[position]
                    put(first)
                    if len(output) < len(items):
                        _indexed(source, prepare, finish, output, kind,
                                 {anchor: first, last: recent}, gap)
                    kind = None
                    continue
            elif actual is int or actual is str or actual is bytes:
                kind = actual
                span = 4
                renew = 0
            else:
                put(finish(key))
                continue

            last = key
            recent = finish(key)
            if len(output) >= renew:
                # Increase the observation distance without keeping a history.
                anchor = key
                position = len(output)
                renew = position + span
                if span < 4096:
                    span *= 2
            put(recent)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
