"""Two-stage reuse by verified repetition distances and direct-mapped hints."""


def _periodic(items, start, gap, kind):
    # Verify both sides before tuple equality, including across block edges.
    for low in range(start - gap, len(items), 1024):
        high = min(low + 1024, len(items))
        for x in items[low:high]:
            if type(x) is not kind:
                return False
        pos = max(low, start)
        if pos < high and items[pos:high] != items[pos - gap:high - gap]:
            return False
    return True


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n == 1:
            return (finish(prepare(items[0])),)

        size = 1 << min(12, (n - 1).bit_length())
        mask = size - 1
        raw_hint = [-1] * size
        raw_gap = 1
        try_tail = True
        key_hint = [-1] * size
        keys = [None] * size
        values = [None] * size
        cursor, key_gap = 0, 1
        answers = []
        append = answers.append

        for i, item in enumerate(items):
            kind = type(item)
            if kind is int or kind is str or kind is bytes:
                # Prior inputs and completed outputs already store both sides.
                guess = i - raw_gap
                if guess >= 0 and type(items[guess]) is kind and items[guess] == item:
                    if try_tail and n - i >= 2 * raw_gap:
                        try_tail = False
                        if _periodic(items, i, raw_gap, kind):
                            period = tuple(answers[guess:])
                            copies, extra = divmod(n - guess, raw_gap)
                            return tuple(answers[:guess]) + period * copies + period[:extra]
                    append(answers[guess])
                    continue

                bucket = hash(item) & mask
                other = raw_hint[bucket]
                if other < 0 or other != guess:
                    raw_hint[bucket] = i
                    if other >= 0 and type(items[other]) is kind and items[other] == item:
                        raw_gap = i - other
                        append(answers[other])
                        continue
                raw_gap = 1

            key = prepare(item)
            kind = type(key)
            if kind is int or kind is str or kind is bytes:
                # Only eligible prepared keys enter this separate history.
                guess = (cursor - key_gap) & mask
                if type(keys[guess]) is kind and keys[guess] == key:
                    value = values[guess]
                    if key_gap == 1:
                        append(value)
                        continue
                else:
                    bucket = hash(key) & mask
                    other = key_hint[bucket]
                    # Keep a colliding anchor if the first probe already ruled it out.
                    if other == guess:
                        other = -1
                    else:
                        key_hint[bucket] = cursor
                    if other >= 0 and type(keys[other]) is kind and keys[other] == key:
                        key_gap = (cursor - other) & mask
                        value = values[other]
                    else:
                        key_gap = 1
                        value = finish(key)

                keys[cursor] = key
                values[cursor] = value
                cursor = (cursor + 1) & mask
            else:
                value = finish(key)
            append(value)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(answers)
