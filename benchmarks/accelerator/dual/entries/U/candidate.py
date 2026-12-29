"""Index recurring intermediate values and pass sparse stretches through map."""


def run(prepare, finish, items):
    n = len(items)
    prepared = map(prepare, items)
    if n < 32:
        direct = tuple(map(finish, prepared))
        if len(direct) != n:
            raise RuntimeError("callback raised StopIteration")
        return direct

    from itertools import islice

    # A window on the scale of sqrt(n) can reveal collisions without
    # indexing a linear share of a large, mostly distinct job.
    small = min(128, 1 << (n.bit_length() // 2))
    gap = max(15 * small, (n + 3) // 4 - small)
    width = small
    slots = {}
    find = slots.get
    kind = None
    output = []
    append = output.append
    done = 0

    while done < n:
        count = min(width, n - done)
        misses = 0
        try:
            for value in islice(prepared, count):
                t = type(value)
                if t is not kind:
                    if t is not int and t is not str and t is not bytes:
                        append(finish(value))
                        misses += 1
                        continue
                    # A table never compares keys from different types.
                    slots.clear()
                    kind = t
                index = find(value)
                if index is None:
                    if len(slots) == 4096:
                        slots.clear()
                    slots[value] = len(output)
                    append(finish(value))
                    misses += 1
                else:
                    append(output[index])
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc

        done += count
        if len(output) != done:
            raise RuntimeError("callback raised StopIteration")
        if done == n:
            break

        hits = count - misses
        if hits * 8 >= count or (width == small and hits >= 2):
            width = min(1024, width * 4)
        else:
            # Keep earlier positions available at the next indexed window.
            width = small
            take = min(gap, n - done)
            tail = prepared if done + take == n else islice(prepared, take)
            output.extend(map(finish, tail))
            done += take
            if len(output) != done:
                raise RuntimeError("callback raised StopIteration")
    return tuple(output)
