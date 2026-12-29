"""Bounded two-stage reuse with a recent entry in front of each table."""


def run(prepare, finish, items):
    try:
        n = len(items)
        if n < 4:
            return tuple([finish(prepare(x)) for x in items])

        width = 1 << min(12, (n - 1).bit_length())
        mask = width - 1
        # The input and output sequences already hold both sides of a hit.
        # Only the prepared stage needs to retain its own keys and answers.
        positions = [-1] * width
        previous_kind = previous_item = answer = None
        recent_value = (None, None, None)
        values = [recent_value] * width
        answers = []
        append = answers.append

        for item in items:
            kind = type(item)
            if kind is previous_kind and item == previous_item:
                append(answer)
                continue

            if kind is int:
                i = item & mask
            elif kind is str:
                i = hash(item) & mask
            elif kind is bytes:
                i = ~hash(item) & mask
            else:
                i = -1

            if i < 0:
                previous_kind = None
            else:
                previous_kind, previous_item = kind, item
                pos = positions[i]
                if pos >= 0 and kind is type(items[pos]) and item == items[pos]:
                    answer = answers[pos]
                    append(answer)
                    continue
                # This slot cannot be consulted again until the answer exists.
                positions[i] = len(answers)

            value = prepare(item)
            cls = type(value)
            if cls is recent_value[0] and value == recent_value[1]:
                answer = recent_value[2]
            else:
                if cls is int:
                    j = value & mask
                elif cls is str:
                    j = hash(value) & mask
                elif cls is bytes:
                    j = ~hash(value) & mask
                else:
                    j = -1

                if j < 0:
                    answer = finish(value)
                else:
                    recent_value = values[j]
                    if cls is recent_value[0] and value == recent_value[1]:
                        answer = recent_value[2]
                    else:
                        answer = finish(value)
                        recent_value = values[j] = (cls, value, answer)

            append(answer)
        return tuple(answers)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
