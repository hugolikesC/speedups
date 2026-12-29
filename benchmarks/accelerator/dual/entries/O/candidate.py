"""Typed memoization of the second stage, with direct spans after misses."""


def run(prepare, finish, items):
    total = len(items)
    prepared = map(prepare, items)
    if total < 8:
        result = tuple(map(finish, prepared))
        if len(result) != total:
            raise RuntimeError("callback raised StopIteration")
        return result

    answers = []
    append = answers.append
    integers, text, binary = {}, {}, {}
    active = table = None
    islice = None  # Loaded only when a direct span is needed.
    used = misses = boundary = 0
    gap = 32
    try:
        for key in prepared:
            kind = type(key)
            if kind is not active:
                active = kind
                if kind is int:
                    table = integers
                elif kind is str:
                    table = text
                elif kind is bytes:
                    table = binary
                else:
                    table = None

            if table is not None:
                try:
                    answer = table[key]
                except KeyError:
                    pass
                else:
                    append(answer)
                    continue

            # Both callbacks run outside the lookup exception handler.
            answer = finish(key)
            append(answer)
            if table is not None:
                if used == 4096:
                    integers.clear()
                    text.clear()
                    binary.clear()
                    used = 0
                table[key] = answer
                used += 1

            # Count misses only. A group of 16 misses in 16 positions
            # had no hits, so give the direct pipeline a bounded turn.
            misses += 1
            if misses == 16:
                end = len(answers)
                if end - boundary == misses and end < total:
                    if islice is None:
                        from itertools import islice

                    stop = min(total, end + gap)
                    answers.extend(map(finish, islice(prepared, stop - end)))
                    # Do not resume an iterator after a callback stopped it.
                    if len(answers) != stop:
                        raise RuntimeError("callback raised StopIteration")
                    gap = min(256, gap * 2)
                else:
                    gap = 32
                boundary = len(answers)
                misses = 0
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error

    if len(answers) != total:
        raise RuntimeError("prepare raised StopIteration")
    return tuple(answers)
