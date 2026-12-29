"""Remember result positions by prepared value, backing off on fresh keys."""


def run(prepare, finish, items):
    n = len(items)
    if n < 4:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    output = []
    append = output.append
    numbers, text, binary = {}, {}, {}
    number_slot = numbers.setdefault
    text_slot = text.setdefault
    binary_slot = binary.setdefault
    active = None
    start = gap = 0
    try:
        while start < n:
            stop = min(start + 64, n)
            # Reserve room for an entire block even if every key is new.
            if len(numbers) + len(text) + len(binary) + stop - start > 4096:
                numbers.clear()
                text.clear()
                binary.clear()

            hit = False
            for i in range(start, stop):
                key = prepare(items[i])
                kind = type(key)
                if kind is not active:
                    if kind is int:
                        remember = number_slot
                    elif kind is str:
                        remember = text_slot
                    elif kind is bytes:
                        remember = binary_slot
                    else:
                        append(finish(key))
                        continue
                    active = kind

                # The new position is greater than every stored position.
                first = remember(key, i)
                if first == i:
                    append(finish(key))
                else:
                    append(output[first])
                    hit = True

            start = stop
            if hit:
                gap = 0
            elif start < n:
                # Keep the index for later use but bypass it for this span.
                gap = min(1024, 2 * gap if gap else 64)
                stop = min(n, start + gap)
                output.extend(map(finish, map(prepare, items[start:stop])))
                # Either map can swallow a callback's StopIteration.
                if len(output) != stop:
                    raise RuntimeError("callback raised StopIteration")
                start = stop
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
