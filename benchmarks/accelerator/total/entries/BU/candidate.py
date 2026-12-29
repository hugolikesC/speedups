"""Decide separately which input work and which final work to share."""


def _sample(keys, block):
    stride = (len(keys) + 63) // 64
    return keys[:32] + keys[32 + block % stride::stride]


def _finish(keys, finish, saved, recent, block):
    if recent and keys == recent[1]:
        return recent[2]
    first = keys[0]
    if first == keys[-1] and keys.count(first) == len(keys):
        if first not in saved:
            saved[first] = finish(first)
        return (saved[first],) * len(keys)
    if saved and first in saved:
        try:
            return tuple(map(saved.__getitem__, keys))
        except KeyError:
            pass

    sample = _sample(keys, block)
    distinct = set(sample)
    if recent and not distinct.isdisjoint(recent[0]):
        saved.update(zip(recent[1], recent[2]))
        recent.clear()
    elif len(distinct) == len(sample) and not (
            saved and any(map(saved.__contains__, sample))):
        answers = tuple(map(finish, keys))
        recent[:] = distinct, keys, answers
        return answers

    for key in dict.fromkeys(keys):
        if key not in saved:
            saved[key] = finish(key)
    return tuple(map(saved.__getitem__, keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        return tuple(map(finish, map(prepare, items)))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    raw, saved, recent, out = {}, {}, [], []
    for block, start in enumerate(range(0, n, 2048)):
        part = items[start:start + 2048]
        if raw and part[0] in raw:
            try:
                out.extend(map(raw.__getitem__, part))
                continue
            except KeyError:
                part = part[len(out) - start:]

        sample = _sample(part, block)
        if 8 * len(set(sample)) <= 7 * len(sample) or (
                raw and any(map(raw.__contains__, sample))):
            new = tuple(x for x in dict.fromkeys(part) if x not in raw)
            if len(new) * 2 <= len(part):
                if new:
                    keys = tuple(map(prepare, new))
                    raw.update(zip(new, _finish(keys, finish, saved, recent, block)))
                out.extend(map(raw.__getitem__, part))
                continue

        answers = _finish(tuple(map(prepare, part)), finish, saved, recent, block)
        if len(part) == n:
            return answers
        out.extend(answers)
    return tuple(out)
