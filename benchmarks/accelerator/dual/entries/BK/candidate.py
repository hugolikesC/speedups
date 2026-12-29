"""First-use mapping with bounded probes at the intermediate stage."""


def run(prepare, finish, items):
    size = len(items)
    if size < 8:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != size:
            raise RuntimeError("callback raised StopIteration")
        return result

    # Store output positions. No callback result needs a sentinel or hash.
    numbers = {}
    texts = {}
    blobs = {}
    active = None
    room = 4096
    result = []
    append = result.append
    width = 16
    gap = 0
    start = 0

    try:
        while start < size:
            stop = min(size, start + width)
            misses = 0
            for i in range(start, stop):
                value = prepare(items[i])
                kind = type(value)
                if kind is not active:
                    if kind is int:
                        table = numbers
                    elif kind is str:
                        table = texts
                    elif kind is bytes:
                        table = blobs
                    else:
                        append(finish(value))
                        misses += 1
                        continue
                    active = kind
                    remember = table.setdefault

                # A hit always has a smaller index. On a miss, setdefault
                # reserves the current index without a second dictionary call.
                if room:
                    slot = remember(value, i)
                else:
                    slot = table.get(value, i)
                    if slot == i:
                        numbers.clear()
                        texts.clear()
                        blobs.clear()
                        table[value] = i
                        room = 4096
                if slot != i:
                    append(result[slot])
                    continue

                append(finish(value))
                room -= 1
                misses += 1

            if stop == size:
                break
            if 8 * misses <= 7 * width:
                # Enough hits to keep looking on every item.
                width = min(256, width * 2)
                gap = 0
                start = stop
            else:
                # Keep earlier evidence while bypassing the lookup for a
                # bounded stretch. Later regions can restore full reuse.
                width = 16
                gap = min(256, max(32, gap * 2))
                start = min(size, stop + gap)
                result.extend(map(finish, map(prepare, items[stop:start])))
                if len(result) != start:
                    raise RuntimeError("callback raised StopIteration")
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error

    return tuple(result)
