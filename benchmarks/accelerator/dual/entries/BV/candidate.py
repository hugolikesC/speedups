"""Reuse completed positions for a bounded set of prepared values."""


def run(prepare, finish, items):
    total = len(items)
    if total < 12:
        direct = tuple(map(finish, map(prepare, items)))
        if len(direct) != total:
            raise RuntimeError("callback raised StopIteration")
        return direct

    numbers, text, binary = {}, {}, {}
    previous = None
    output = []
    append = output.append
    start = 0
    skip = 64
    try:
        while start < total:
            stop = min(start + 64, total)
            reused = False
            for i in range(start, stop):
                key = prepare(items[i])
                kind = type(key)
                if kind is not previous:
                    if kind is int:
                        positions = numbers.setdefault
                        width, limit = int.bit_length, 8192
                    elif kind is str:
                        positions = text.setdefault
                        width, limit = len, 256
                    elif kind is bytes:
                        positions = binary.setdefault
                        width, limit = len, 1024
                    else:
                        append(finish(key))
                        continue
                    previous = kind

                if width(key) > limit:
                    append(finish(key))
                    continue

                # An existing position is always earlier than the current one.
                first = positions(key, i)
                if first == i:
                    append(finish(key))
                else:
                    append(output[first])
                    reused = True

            if stop == total:
                break
            del key, kind
            budget = 1024 if reused else 128
            if len(numbers) + len(text) + len(binary) > budget:
                numbers.clear()
                text.clear()
                binary.clear()

            if reused:
                skip = 64
            else:
                # A cold window gets a short stretch of direct evaluation.
                end = min(stop + skip, total)
                output.extend(map(finish, map(prepare, items[stop:end])))
                # map consumes StopIteration from either callback.
                if len(output) != end:
                    raise RuntimeError("callback raised StopIteration")
                stop = end
                skip = min(512, skip * 2)
            start = stop
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
