"""Ordered two-stage map with bounded dictionaries of first positions."""


def _group(items):
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    prefix = items[:32]
    for item in prefix:
        if type(item) is not kind:
            return None
    keys = dict.fromkeys(prefix)
    if len(keys) == len(prefix):
        return None
    if len(items) == len(prefix):
        return keys
    for item in items:
        if type(item) is not kind:
            return None
    return dict.fromkeys(items)


def _block(prepare, finish, items):
    groups = _group(items)
    work = items if groups is None else groups
    integers, strings, binary = {}, {}, {}
    active = None
    values = []
    add = values.append

    for index, key in enumerate(map(prepare, work)):
        kind = type(key)
        if kind is not active:
            if kind is int:
                position = integers.setdefault
            elif kind is str:
                position = strings.setdefault
            elif kind is bytes:
                position = binary.setdefault
            else:
                add(finish(key))
                continue
            active = kind
        first = position(key, index)
        add(values[first] if first < index else finish(key))

    # map stops silently if prepare raises StopIteration.
    if len(values) != len(work):
        raise RuntimeError("prepare raised StopIteration")
    if groups is None:
        return values
    groups.update(zip(groups, values))
    return map(groups.__getitem__, items)


def run(prepare, finish, items):
    if not items:
        return ()
    try:
        if len(items) == 1:
            return (finish(prepare(items[0])),)
        if len(items) <= 4096:
            return tuple(_block(prepare, finish, items))
        result = []
        for start in range(0, len(items), 4096):
            result.extend(_block(prepare, finish, items[start:start + 4096]))
        return tuple(result)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
