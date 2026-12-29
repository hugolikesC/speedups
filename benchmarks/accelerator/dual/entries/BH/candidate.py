"""Reuse output positions, admitting an input table on a witnessed repeat."""


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n == 1:
            return (finish(prepare(items[0])),)
        if n <= 8:
            answer = tuple(map(finish, map(prepare, items)))
            # Either map could swallow a callback's StopIteration.
            if len(answer) != n:
                raise RuntimeError("callback raised StopIteration")
            return answer

        out = []
        append = out.append
        value_kind = None
        before = None
        input_kind = None

        for item in items:
            if before and type(item) is input_kind:
                pos = before.get(item)
                if pos is not None:
                    append(out[pos])
                    continue
                if len(before) == 4096:
                    before.clear()
                before[item] = len(out)

            value = prepare(item)
            kind = type(value)
            if kind is not value_kind:
                if value_kind is None and (kind is int or kind is str or kind is bytes):
                    value_kind = kind
                    after = {value: len(out)}
                    find = after.get
                append(finish(value))
                continue

            pos = find(value)
            if pos is None:
                if len(after) == 4096:
                    after.clear()
                after[value] = len(out)
                append(finish(value))
                continue

            if before is None:
                # A different source of the same value suggests sharing
                # finish alone. False keeps the input table disabled.
                before = False
                t = type(item)
                if t is int or t is str or t is bytes:
                    if type(items[pos]) is t and item == items[pos]:
                        input_kind = t
                        before = {item: pos}
            append(out[pos])
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
