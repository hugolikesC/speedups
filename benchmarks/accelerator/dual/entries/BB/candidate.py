"""Two-stage mapping with short probes that also produce the requested answers."""


def run(prepare, finish, items):
    size = len(items)
    if size < 16:
        answer = tuple(map(finish, map(prepare, items)))
        if len(answer) != size:
            raise RuntimeError("callback raised StopIteration")
        return answer

    sources = {}
    stages = {}
    source_type = stage_type = None
    absent = object()
    output = []
    emit = output.append
    start, width = 0, 32
    try:
        while start < size:
            stop = min(start + width, size)
            split = min(start + 8, stop)
            # Reserve one group of space even if every lookup misses.
            if len(sources) + stop - start > 4096:
                sources.clear()
            if len(stages) + stop - start > 4096:
                stages.clear()
            source_hits = stage_hits = 0
            for i in range(start, split):
                x = items[i]
                t = type(x)
                if t is not source_type and (t is int or t is bytes or t is str):
                    sources.clear()
                    source_type = t
                    source_hits = 0
                if t is source_type:
                    value = sources.get(x, absent)
                    if value is not absent:
                        emit(value)
                        source_hits += 1
                        continue

                y = prepare(x)
                u = type(y)
                if u is not stage_type and (u is int or u is bytes or u is str):
                    stages.clear()
                    stage_type = u
                    stage_hits = 0
                if u is stage_type:
                    value = stages.get(y, absent)
                    if value is absent:
                        value = stages[y] = finish(y)
                    else:
                        stage_hits += 1
                else:
                    value = finish(y)
                if t is source_type:
                    sources[x] = value
                emit(value)

            # A source hit saves both calls. A stage hit saves just finish.
            use_source = source_hits >= 2 and 2 * source_hits >= stage_hits
            rest = items[split:stop]
            if not use_source and stage_hits < 2:
                output.extend(map(finish, map(prepare, rest)))
            else:
                if use_source:
                    keys, kind, table = rest, source_type, sources
                else:
                    keys, kind, table = map(prepare, rest), stage_type, stages
                get = table.get
                for key in keys:
                    eligible = type(key) is kind
                    value = get(key, absent) if eligible else absent
                    if value is absent:
                        value = finish(prepare(key)) if use_source else finish(key)
                        if eligible:
                            table[key] = value
                    emit(value)

            # map treats a callback's StopIteration as normal exhaustion.
            if len(output) != stop:
                raise RuntimeError("callback raised StopIteration")
            start = stop
            # Alternate 256 and 257 to move the probes through even periods.
            width = 257 if width == 256 else min(256, width * 2)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
