"""Choose one reuse point and keep the two callbacks in request order."""


def _early_repeat(items):
    first = items[0]
    kind = type(first)
    if kind is int or kind is str or kind is bytes:
        for i in range(1, 8):
            other = items[i]
            if type(other) is kind and other == first:
                return True
    return False


def _reuse(prepare, finish, items):
    raw = _early_repeat(items)
    stream = iter(items) if raw else map(prepare, items)

    # A raw repeat is already known. Only prepared keys need a trial.
    cutoff = 0 if raw else max(8, 1 << ((len(items).bit_length() + 1) // 2))
    remaining = 4096
    missing = object()
    answers = []
    active = current = tables = None
    for key in stream:
        kind = type(key)
        if kind is active:
            table = current
        elif kind is int or kind is str or kind is bytes:
            if active is None:
                current = {}
            else:
                # Allocate the type index only on the first switch.
                if tables is None:
                    tables = {active: current}
                current = tables.get(kind)
                if current is None:
                    current = tables[kind] = {}
            table = current
            active = kind
        else:
            table = None

        if table is not None:
            answer = table.get(key, missing)
            if answer is not missing:
                answers.append(answer)
                cutoff = 0
                continue

        answer = finish(prepare(key)) if raw else finish(key)
        answers.append(answer)
        if table is not None and remaining:
            table[key] = answer
            remaining -= 1
        if len(answers) == cutoff:
            # Release the unrepeated intermediate keys before the direct tail.
            del table, current, tables, key
            answers.extend(map(finish, stream))
            break
    return tuple(answers)


def run(prepare, finish, items):
    size = len(items)
    if not size:
        return ()
    try:
        if size == 1:
            return (finish(prepare(items[0])),)
        if size <= 8:
            answers = tuple(map(finish, map(prepare, items)))
        else:
            answers = _reuse(prepare, finish, items)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    # A map can consume StopIteration as normal exhaustion.
    if len(answers) != size:
        raise RuntimeError("callback raised StopIteration")
    return answers
