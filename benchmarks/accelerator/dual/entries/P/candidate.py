"""First-use composition with type-separated position indexes."""


def run(prepare, finish, items):
    if len(items) < 16:
        # map treats a callback StopIteration as exhaustion of the iterator.
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != len(items):
            raise RuntimeError("callback raised StopIteration")
        return result

    sources = {int: {}, str: {}, bytes: {}}
    retain_sources = False
    source_room = 4096
    stages = {int: {}, str: {}, bytes: {}}
    stage_room = 4096
    active = None
    output = []
    append = output.append

    try:
        for i, item in enumerate(items):
            if sources is not None:
                kind = type(item)
                if kind is int or kind is str or kind is bytes:
                    index = sources[kind]
                    if source_room:
                        pos = index.setdefault(item, i)
                    else:
                        pos = index.get(item, i)
                    if pos != i:
                        retain_sources = True
                        append(output[pos])
                        continue
                    if source_room:
                        source_room -= 1
                # Stop indexing source records if the opening run was fresh.
                if i == 15 and not retain_sources:
                    sources = None

            value = prepare(item)
            kind = type(value)
            if kind is not active:
                if kind is not int and kind is not str and kind is not bytes:
                    append(finish(value))
                    continue
                # Select a typed lookup once per uninterrupted run.
                active = kind
                lane = stages[kind]
                locate = lane.setdefault if stage_room else lane.get

            # Positions are internal integers. No user output doubles as a miss.
            pos = locate(value, i)
            if pos != i:
                append(output[pos])
            else:
                if stage_room:
                    stage_room -= 1
                    if not stage_room:
                        locate = lane.get
                append(finish(value))
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
