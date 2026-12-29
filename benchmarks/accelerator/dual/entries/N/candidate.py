"""Ordered two-stage mapping with separate, periodically renewed reuse decisions."""


def _direct(prepare, finish, items):
    answers = tuple(map(finish, map(prepare, items)))
    if len(answers) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return answers


def _bucket(kind, tables):
    if kind is int:
        return tables[0]
    if kind is str:
        return tables[1]
    if kind is bytes:
        return tables[2]
    return None


def _room(tables, count):
    if sum(map(len, tables)) + count > 4096:
        for table in tables:
            table.clear()


def _adaptive(prepare, finish, items):
    source = ({}, {}, {})
    middle = ({}, {}, {})
    source_kind = middle_kind = None
    x_table = y_table = None
    out = []
    # Only our own output indices are tested for absence. Results are opaque.
    append = out.append
    start, span = 0, 24
    while start < len(items):
        stop = min(start + span, len(items))
        # Give a long tail one more chance to reveal a change in traffic.
        if stop == len(items) and stop - start >= 48:
            stop -= 24
        _room(source, stop - start)
        _room(middle, stop - start)
        # Give each stage eight actual visits to show a hit. A hit keeps
        # that stage active for the rest of this block.
        x_left = y_left = 8
        for i in range(start, stop):
            if not (x_left or y_left):
                out.extend(_direct(prepare, finish, items[i:stop]))
                break

            x = items[i]
            if x_left:
                kind = type(x)
                if kind is not source_kind:
                    source_kind = kind
                    x_table = _bucket(kind, source)
                index = x_table.get(x) if x_table is not None else None
                if index is not None:
                    append(out[index])
                    x_left = span
                    continue

            y = prepare(x)
            if y_left:
                kind = type(y)
                if kind is not middle_kind:
                    middle_kind = kind
                    y_table = _bucket(kind, middle)
                index = y_table.get(y) if y_table is not None else None
                if index is not None:
                    answer = out[index]
                    y_left = span
                else:
                    answer = finish(y)
                    if y_table is not None:
                        y_table[y] = i
                    y_left -= 1
            else:
                answer = finish(y)

            if x_left:
                if x_table is not None:
                    x_table[x] = i
                x_left -= 1
            append(answer)

        start = stop
        span = min(97, 2 * span)
    return tuple(out)


def run(prepare, finish, items):
    if len(items) < 16:
        return _direct(prepare, finish, items)
    try:
        return _adaptive(prepare, finish, items)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
