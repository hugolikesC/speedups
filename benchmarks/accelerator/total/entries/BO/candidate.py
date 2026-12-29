"""Reduce each stage to a verified period, ordered distinct keys, or its input."""


def _plan(keys):
    n = len(keys)
    if n < 2:
        return keys, 0

    # Leave most of the sequence after this anchor for distant matches.
    anchor = keys[n // 4]
    hits = keys.count(anchor)
    if hits == 1:
        # A one-off anchor may lie outside a long run at either end.
        if keys[-1] == keys[-2]:
            anchor = keys[-1]
        elif keys[0] == keys[1]:
            anchor = keys[0]
        else:
            return keys, 0
        hits = keys.count(anchor)
    if hits == n:
        return keys[:1], 1

    first = keys.index(anchor)
    second = keys.index(anchor, first + 1)
    gap = second - first
    if keys[-1] == keys[-1 - gap]:
        # The gap suggests a period. Only a complete shifted comparison proves it.
        if gap > 1 and keys[0] == keys[gap] and keys[gap:] == keys[:-gap]:
            return keys[:gap], gap
        if 0 < first <= n // 2 and second + gap <= n and keys[second:] == keys[first:-gap]:
            return keys[:second], gap

    # An isolated pair is weak evidence for building a full table.
    if hits == 2:
        other = keys[-1] if keys[-1] != anchor else keys[0]
        if keys.count(other) == 1:
            return keys, 0
    return dict.fromkeys(keys), 0


def _expand(keys, work, gap, answers):
    if gap:
        saved = tuple(answers)
        start = len(saved) - gap
        copies, extra = divmod(len(keys) - start, gap)
        return saved[:start] + saved[start:] * copies + saved[start:start + extra]
    if type(work) is dict:
        # Replace placeholder values without inserting or removing any keys.
        work.update(zip(work, answers))
        return map(work.__getitem__, keys)
    return answers


def run(prepare, finish, items):
    if len(items) < 4:
        return tuple(map(finish, map(prepare, items)))
    raw, raw_gap = _plan(items)
    prepared = tuple(map(prepare, raw))
    mid, mid_gap = _plan(prepared)
    values = _expand(prepared, mid, mid_gap, map(finish, mid))
    return tuple(_expand(items, raw, raw_gap, values))
