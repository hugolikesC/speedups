"""Share a finish step by exact intermediate value within one ordered job."""


def _check_count(output, expected):
    # A map consuming a callback's StopIteration can end early.
    if len(output) != expected:
        raise RuntimeError("pipeline callback raised StopIteration")


def run(prepare, finish, items):
    size = len(items)
    stream = map(prepare, items)
    if size < 16:
        result = tuple(map(finish, stream))
        _check_count(result, size)
        return result

    integers, strings, binary = {}, {}, {}
    previous_type = None
    table = None
    room = 4096
    budget = min(256, 2 * int(size ** 0.5))
    midpoint = size // 2
    misses = 0
    output = []
    append = output.append

    try:
        for value in stream:
            kind = type(value)
            if kind is not previous_type:
                previous_type = kind
                if kind is int:
                    table = integers
                elif kind is str:
                    table = strings
                elif kind is bytes:
                    table = binary
                else:
                    table = None

            if table is not None:
                position = table.get(value)
                if position is not None:
                    append(output[position])
                    misses = 0
                    continue

            answer = finish(value)
            if table is not None and room:
                # Only our own indices participate in the miss test.
                table[value] = len(output)
                room -= 1
            append(answer)

            misses += 1
            if misses == budget:
                # A long cold prefix gets one more chance halfway through.
                gap = midpoint - len(output)
                if gap >= 4 * budget:
                    from itertools import islice
                    output.extend(map(finish, islice(stream, gap)))
                    _check_count(output, midpoint)
                    misses = 0
                else:
                    output.extend(map(finish, stream))
                    break
    except StopIteration as error:
        raise RuntimeError("pipeline callback raised StopIteration") from error

    _check_count(output, size)
    return tuple(output)
