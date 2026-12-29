"""Reuse completed second-stage results in an ordered, one-shot map."""


def run(prepare, finish, items):
    size = len(items)
    if not size:
        return ()
    recent = empty = (None,)
    front = back = None
    output = []
    start = skip = 0

    try:
        if size == 1:
            return (finish(prepare(items[0])),)
        while start < size:
            end = min(size, start + 64)
            misses = 0
            for item in items[start:end]:
                key = prepare(item)
                kind = type(key)
                if recent[0] is kind and recent[1] == key:
                    output.append(recent[2])
                    continue

                if kind is int:
                    address = key
                elif kind is str or kind is bytes:
                    address = hash(key)
                else:
                    misses += 1
                    output.append(finish(key))
                    continue

                # A single recurring key needs no arrays. Transfer its
                # completed answer when a second distinct key arrives.
                if front is None:
                    if recent[0] is None:
                        misses += 1
                        recent = (kind, key, finish(key), address)
                        output.append(recent[2])
                        continue
                    # The odd widths are coprime. Addresses one front width
                    # apart land in different slots in the back array.
                    width = min(size | 1, 2039)
                    alternate = width + 2
                    front = [empty] * width
                    front[recent[3] % width] = recent

                slot = address % width
                entry = front[slot]
                if entry[0] is kind and entry[1] == key:
                    recent = entry
                elif entry[0] is None:
                    # Only displaced entries reach the back. A vacant
                    # front slot therefore proves a miss in both arrays.
                    misses += 1
                    recent = front[slot] = (kind, key, finish(key), address)
                else:
                    if back is None:
                        back = [empty] * alternate
                    other = address % alternate
                    recent = back[other]
                    if recent[0] is kind and recent[1] == key:
                        back[other] = empty
                    else:
                        misses += 1
                        recent = (kind, key, finish(key), address)
                    back[entry[3] % alternate] = entry
                    front[slot] = recent
                output.append(recent[2])

            if end == size:
                break
            # After a low-yield block, compute a bounded stretch directly.
            # The index stays valid, including when a later block returns
            # to a previously seen set of keys.
            if misses * 8 > (end - start) * 7:
                skip = min(512, 2 * skip + 64)
                start = min(size, end + skip)
                output.extend(map(finish, map(prepare, items[end:start])))
                if len(output) != start:
                    raise RuntimeError("callback raised StopIteration")
            else:
                skip = 0
                start = end
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
